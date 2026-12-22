#!/usr/bin/env python3
"""Read-only App Store preflight for an iOS app.

    preflight.py                        check the project in this folder and its newest build
    preflight.py path/to/project        the same for another folder
    preflight.py MyApp.ipa              check one build (.xcarchive, .ipa or .app)
    preflight.py --online               also ask the App Store which version is on sale
    preflight.py --screenshots shots/   check screenshot files

Standard library only; Python 3.9+. It never uploads, submits or modifies anything,
and it uses the network only with --online.

Exit codes: 0 no errors, 1 at least one error (or a warning with --strict),
2 the check could not run.
"""
import argparse
import datetime
import json
import os
import plistlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import zipfile

ERROR, WARNING, INFO = "error", "warning", "info"
ORDER = {ERROR: 0, WARNING: 1, INFO: 2}
SKIP_DIRS = {
    ".git", ".build", ".swiftpm", ".spm-cache", "Pods", "Carthage", "DerivedData",
    "build", "dist", "node_modules", "vendor", "SourcePackages", "checkouts", "backups",
}
NATIVE_EXT = (".swift", ".m", ".mm")
CROSS_EXT = (".dart", ".ts", ".tsx", ".js", ".jsx")          # Flutter, React Native, Expo, Capacitor
IPAD_ORIENTATIONS = {
    "UIInterfaceOrientationPortrait", "UIInterfaceOrientationPortraitUpsideDown",
    "UIInterfaceOrientationLandscapeLeft", "UIInterfaceOrientationLandscapeRight",
}
# Frameworks a reviewer will ask about when no visible feature uses them.
SENSITIVE_FRAMEWORKS = (
    "FamilyControls", "ManagedSettings", "DeviceActivity", "HealthKit", "HomeKit",
    "CallKit", "NetworkExtension", "AdSupport", "AppTrackingTransparency",
)
PLACEHOLDER = re.compile(r"\b(lorem ipsum|todo|tbd|fixme|placeholder|your (reason|description))\b", re.I)
PLATFORM_HOST = re.compile(
    r"https://[\w.-]+\.(?:vercel\.app|up\.railway\.app|web\.app|herokuapp\.com|onrender\.com|netlify\.app|github\.io|pages\.dev)",
    re.I)


# Apple's dated rules. Sources: references/requirements.md. Last compared with Apple on CHECKED.
CHECKED = datetime.date(2026, 12, 23)
MIN_SDK, MIN_IOS = 26, 13               # in force
NEXT_SDK, NEXT_IOS = 27, 15             # Apple says "Starting April 2027", without a day
NEXT_DATE = datetime.date(2027, 4, 30)  # certain from the end of that month
LAUNCH_KEYS = ("UILaunchStoryboardName", "UILaunchStoryboards", "UILaunchScreen", "UILaunchScreens")
API_REASONS = {
    "NSPrivacyAccessedAPICategoryFileTimestamp": {"DDA9.1", "C617.1", "3B52.1", "0A2A.1"},
    "NSPrivacyAccessedAPICategorySystemBootTime": {"35F9.1", "8FFB.1", "3D61.1"},
    "NSPrivacyAccessedAPICategoryDiskSpace": {"85F4.1", "E174.1", "7D9E.1", "B728.1"},
    "NSPrivacyAccessedAPICategoryActiveKeyboards": {"3EC4.1", "54BD.1"},
    "NSPrivacyAccessedAPICategoryUserDefaults": {"CA92.1", "1C8F.1", "C56D.1", "AC6B.1"},
}
API_SYMBOLS = {
    "NSPrivacyAccessedAPICategoryFileTimestamp":
        r"_(f|l)?stat|_fstatat|_getattrlistbulk|_NSFile(Creation|Modification)Date|_NSURL(ContentModification|Creation)DateKey",
    "NSPrivacyAccessedAPICategorySystemBootTime": r"_mach_absolute_time",
    "NSPrivacyAccessedAPICategoryDiskSpace": r"_f?stat(v)?fs|_NSFileSystem(Free)?Size|_NSURLVolume\w*Capacity\w*Key",
    "NSPrivacyAccessedAPICategoryUserDefaults": r"_OBJC_CLASS_\$_NSUserDefaults",
}
# Apple's list of SDKs that must bring their own privacy manifest.
LISTED_SDKS = set("""Abseil AFNetworking Alamofire AppAuth BoringSSL openssl_grpc Capacitor Charts connectivity_plus
Cordova device_info_plus DKImagePickerController DKPhotoGallery FBAEMKit FBLPromises FBSDKCoreKit
FBSDKCoreKit_Basics FBSDKLoginKit FBSDKShareKit file_picker FirebaseABTesting FirebaseAuth FirebaseCore
FirebaseCoreDiagnostics FirebaseCoreExtension FirebaseCoreInternal FirebaseCrashlytics FirebaseDynamicLinks
FirebaseFirestore FirebaseInstallations FirebaseMessaging FirebaseRemoteConfig Flutter flutter_inappwebview
flutter_local_notifications fluttertoast FMDB geolocator_apple GoogleDataTransport GoogleSignIn
GoogleToolboxForMac GoogleUtilities grpcpp GTMAppAuth GTMSessionFetcher hermes image_picker_ios
IQKeyboardManager IQKeyboardManagerSwift Kingfisher leveldb Lottie MBProgressHUD nanopb OneSignal OneSignalCore
OneSignalExtension OneSignalOutcomes OpenSSL OrderedSet package_info package_info_plus path_provider
path_provider_ios Promises Protobuf Reachability RealmSwift RxCocoa RxRelay RxSwift SDWebImage share_plus
shared_preferences_ios SnapKit sqflite Starscream SVProgressHUD SwiftyGif SwiftyJSON Toast UnityFramework
url_launcher url_launcher_ios video_player_avfoundation wakelock webview_flutter_wkwebview""".split())
IPHONE_SHOTS = {(1398, 2034), (2007, 2853), (1260, 2736), (1290, 2796), (1320, 2868), (1284, 2778), (1242, 2688),
                (1179, 2556), (1206, 2622), (1170, 2532), (1125, 2436), (1080, 2340), (1242, 2208), (750, 1334),
                (640, 1096), (640, 1136), (640, 920), (640, 960)}
DUO_SHOTS = {(1398, 2034), (2007, 2853)}
IPAD_13_SHOTS = {(2064, 2752), (2048, 2732)}
IPAD_SHOTS = IPAD_13_SHOTS | {(1488, 2266), (1512, 2316), (1668, 2420), (1668, 2388), (1640, 2360), (1668, 2224),
                              (1536, 2008), (1536, 2048), (768, 1004), (768, 1024)}
WATCH_SHOTS = {(422, 514), (410, 502), (416, 496), (396, 484), (368, 448), (312, 390)}


class CannotRun(Exception):
    """The input cannot be checked."""


class Report:
    def __init__(self):
        self.findings = []

    def add(self, check, level, message, where="", see=""):
        self.findings.append({"check": check, "level": level, "message": message, "where": where, "see": see})

    def sorted(self):
        return sorted(self.findings, key=lambda f: (ORDER[f["level"]], f["check"], f["where"]))


def is_purpose_key(key):
    return key.startswith("NS") and key.endswith("UsageDescription")


def purpose_problem(key, value):
    """Return (level, reason) when a purpose string would not satisfy App Review."""
    text = value.strip() if isinstance(value, str) else ""
    if not text:
        return ERROR, "is empty"
    if text == key:
        return ERROR, "shows its own key name instead of a sentence"
    if PLACEHOLDER.search(text):
        return ERROR, "contains placeholder text"
    # CJK sentences are legitimately short, so length is only judged for other scripts.
    if len(text) < 20 and not re.search(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", text):
        return WARNING, "is very short; name the feature and give an example"
    return None


# --------------------------------------------------------------------------- built app

def load_plist(path):
    with open(path, "rb") as handle:
        return plistlib.load(handle)


def load_strings(path):
    """Read a compiled (plist) or plain-text .strings file."""
    try:
        data = load_plist(path)
        return data if isinstance(data, dict) else {}
    except Exception:  # plistlib raises several unrelated types on text input
        pass
    with open(path, "rb") as handle:
        raw = handle.read()
    text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "replace")
    pairs = re.findall(r'"?([\w.-]+)"?\s*=\s*"((?:[^"\\]|\\.)*)"\s*;', text)
    return dict(pairs)


def locate_app(path, workdir):
    """Return the .app directory inside an .app, .xcarchive or .ipa."""
    path = os.path.abspath(path.rstrip("/"))
    if not os.path.exists(path):
        raise CannotRun("not found: %s" % path)
    if path.endswith(".app"):
        return path
    if path.endswith(".xcarchive"):
        parent = os.path.join(path, "Products", "Applications")
    elif path.endswith(".ipa"):
        try:
            with zipfile.ZipFile(path) as archive:
                archive.extractall(workdir)
        except zipfile.BadZipFile:
            raise CannotRun("not a readable .ipa: %s" % path)
        parent = os.path.join(workdir, "Payload")
    else:
        raise CannotRun("expected .app, .xcarchive or .ipa: %s" % path)
    apps = sorted(n for n in os.listdir(parent) if n.endswith(".app")) if os.path.isdir(parent) else []
    if not apps:
        raise CannotRun("no .app found inside %s" % path)
    return os.path.join(parent, apps[0])


def embedded_bundles(app):
    """Yield (relative path, absolute path) of extensions and embedded watch apps."""
    for folder in ("PlugIns", "Extensions", "Watch"):
        base = os.path.join(app, folder)
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            if name.endswith((".appex", ".app")):
                full = os.path.join(base, name)
                yield os.path.join(folder, name), full
                if name.endswith(".app"):
                    for rel, nested in embedded_bundles(full):
                        yield os.path.join(folder, name, rel), nested


def version_tuple(text):
    if not re.match(r"^\d+(\.\d+){0,2}$", text or ""):
        return None
    parts = [int(p) for p in text.split(".")]
    return tuple(parts + [0] * (3 - len(parts)))


def check_versions(info, app, report, live_version, last_build):
    version = str(info.get("CFBundleShortVersionString", ""))
    build = str(info.get("CFBundleVersion", ""))
    report.add("APP-VERSION", INFO, "built version %s (%s)" % (version or "?", build or "?"), "Info.plist")
    if live_version:
        ours, live = version_tuple(version), version_tuple(live_version)
        if ours is None or live is None:
            report.add("VERSION-NOT-NEWER", WARNING, "could not compare %r with live version %r"
                       % (version, live_version), "Info.plist", "itms-90062")
        elif ours <= live:
            report.add("VERSION-NOT-NEWER", ERROR,
                       "version %s is not greater than the live version %s; it cannot be fixed after upload"
                       % (version, live_version), "Info.plist", "itms-90062")
    if last_build:
        ours, last = version_tuple(build), version_tuple(last_build)
        if ours is None or last is None:
            report.add("BUILD-NOT-NEWER", WARNING, "could not compare build %r with %r"
                       % (build, last_build), "Info.plist", "build-number-taken")
        elif ours <= last:
            report.add("BUILD-NOT-NEWER", ERROR, "build %s is not greater than %s, already in App Store Connect"
                       % (build, last_build), "Info.plist", "build-number-taken")
    for rel, bundle in embedded_bundles(app):
        path = os.path.join(bundle, "Info.plist")
        if not os.path.isfile(path):
            continue
        sub = load_plist(path)
        pair = (str(sub.get("CFBundleShortVersionString", "")), str(sub.get("CFBundleVersion", "")))
        if pair != (version, build):
            report.add("EXTENSION-VERSION", ERROR, "embedded bundle is %s (%s) but the app is %s (%s)"
                       % (pair + (version, build)), rel, "extension-version-frozen")


def check_orientations(info, report):
    families = {int(f) for f in info.get("UIDeviceFamily", []) if str(f).isdigit()}
    phone = info.get("UISupportedInterfaceOrientations") or []
    pad = info.get("UISupportedInterfaceOrientations~ipad") or phone
    # iPhone-only apps are accepted without the key; iPad multitasking is what makes it mandatory.
    if 2 in families and not pad:
        report.add("ORIENTATIONS", ERROR, "the app declares iPad but no supported orientations", "Info.plist",
                   "itms-90474")
    elif 2 in families and not IPAD_ORIENTATIONS <= set(pad):
        if info.get("UIRequiresFullScreen"):
            report.add("ORIENTATIONS", WARNING, "iPad relies on UIRequiresFullScreen instead of all four orientations",
                       "Info.plist", "full-screen-key")
        else:
            missing = ", ".join(sorted(o.replace("UIInterfaceOrientation", "") for o in IPAD_ORIENTATIONS - set(pad)))
            report.add("ORIENTATIONS", ERROR, "the app declares iPad but not every orientation (missing: %s)" % missing,
                       "Info.plist", "itms-90474")


def sdk_major(info):
    match = re.match(r"\D*(\d+)", str(info.get("DTSDKName", "")))
    return int(match.group(1)) if match else None


def read_binary(tool, *args):
    """Return a developer tool's output, or None when it is missing or fails."""
    if not shutil.which(tool):
        return None
    result = subprocess.run([tool] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    return result.stdout if result.returncode == 0 else None


def symbols(executable):
    output = read_binary("nm", "-u", executable) if os.path.isfile(executable) else None
    return None if output is None else set(output.decode("utf-8", "replace").split())


def check_platform(info, app, report, today):
    """Rules that depend on the SDK and the minimum system version."""
    if "iPhoneSimulator" in info.get("CFBundleSupportedPlatforms", []):
        report.add("SIMULATOR-BUILD", ERROR, "this is a simulator build; archive for a device", "Info.plist")
    if not version_tuple(str(info.get("CFBundleShortVersionString", ""))):
        report.add("VERSION-FORMAT", ERROR, "the version must be one to three whole numbers separated by periods",
                   "Info.plist", "itms-90062")
    next_level = ERROR if today >= NEXT_DATE else WARNING
    sdk = sdk_major(info)
    if sdk is None:
        report.add("SDK", WARNING, "DTSDKName is missing, so the SDK was not checked", "Info.plist", "sdk-minimum")
    elif sdk < MIN_SDK:
        report.add("SDK", ERROR, "built with the iOS %d SDK; uploads need iOS %d or later" % (sdk, MIN_SDK),
                   "Info.plist", "sdk-minimum")
    elif sdk < NEXT_SDK:
        report.add("SDK", next_level, "built with the iOS %d SDK; from April 2027 uploads need iOS %d"
                   % (sdk, NEXT_SDK), "Info.plist", "sdk-april-2027")
    match = re.match(r"\d+", str(info.get("MinimumOSVersion", "")))
    if match and int(match.group()) < MIN_IOS:
        report.add("MINIMUM-IOS", ERROR, "the app targets iOS %s; uploads must target iOS %d or later"
                   % (info["MinimumOSVersion"], MIN_IOS), "Info.plist", "ios-minimum")
    elif match and int(match.group()) < NEXT_IOS:
        report.add("MINIMUM-IOS", next_level, "the app targets iOS %s; from April 2027 it must target iOS %d or later"
                   % (info["MinimumOSVersion"], NEXT_IOS), "Info.plist", "sdk-april-2027")
    if re.search(r"\d{4}[a-z]$", str(info.get("DTXcodeBuild", ""))):
        report.add("BETA-XCODE", WARNING, "Xcode build %s looks like a beta; beta builds are for TestFlight only"
                   % info["DTXcodeBuild"], "Info.plist", "beta-xcode")
    if sdk is None or sdk < 27:
        return
    if not any(key in info for key in LAUNCH_KEYS):
        report.add("LAUNCH-SCREEN", ERROR, "no launch screen; App Store Connect refuses it with ITMS-90870",
                   "Info.plist", "launch-screen")
    if info.get("UIRequiresFullScreen"):
        report.add("FULL-SCREEN-KEY", WARNING, "UIRequiresFullScreen no longer stops resizing with the iOS 27 SDK",
                   "Info.plist", "full-screen-key")
    if info.get("UIDesignRequiresCompatibility"):
        report.add("OLD-DESIGN-KEY", WARNING, "UIDesignRequiresCompatibility is ignored with the iOS 27 SDK; "
                   "the app will show the new design", "Info.plist", "design-compatibility-key")
    if not (info.get("UIApplicationSceneManifest") or {}).get("UISceneConfigurations"):
        executable = os.path.join(app, str(info.get("CFBundleExecutable", "")))
        used = symbols(executable)
        if used is None:
            report.add("SCENE-LIFECYCLE", INFO, "could not read the executable; scene support was not checked")
            return
        if any(name.startswith("_$s7SwiftUI3AppP") for name in used):
            return      # the SwiftUI life cycle always uses scenes
        classes = read_binary("xcrun", "dyld_info", "-objc", executable)
        if classes is None:
            report.add("SCENE-LIFECYCLE", INFO, "no scene manifest, and the app delegate could not be read",
                       "Info.plist", "scene-lifecycle")
        # Every UIKit app names this method in protocol data; only a real method has an address in front.
        elif not re.search(rb"0x[0-9A-Fa-f]+\s+-\[\S+ application:configurationForConnectingSceneSession:", classes):
            report.add("SCENE-LIFECYCLE", ERROR, "the app does not use the scene life cycle, so it will not "
                       "launch when built with this SDK", "Info.plist", "scene-lifecycle")


def check_info_keys(info, app, report):
    if (info.get("NSAppTransportSecurity") or {}).get("NSAllowsArbitraryLoads"):
        report.add("INSECURE-HTTP", WARNING, "NSAllowsArbitraryLoads is on; App Review asks for a justification",
                   "Info.plist", "insecure-http")
    modes = info.get("UIBackgroundModes") or []
    if modes:
        report.add("BACKGROUND-MODES", INFO, "declares %s; each one needs a visible feature (2.5.4)" % ", ".join(modes),
                   "Info.plist", "background-modes")
    if os.path.isfile(os.path.join(app, "OnDemandResources.plist")):
        report.add("ON-DEMAND-RESOURCES", WARNING, "uses On-Demand Resources, which Apple is retiring", "",
                   "on-demand-resources")


def check_manifest(path, rel, report):
    """Apply the rules in Apple's TN3181 and return the declared API categories."""
    def bad(message):
        report.add("MANIFEST-INVALID", ERROR, message, rel, "privacy-manifest-invalid")

    try:
        data = load_plist(path)
    except Exception:
        bad("is not a readable property list")
        return set()
    if not isinstance(data, dict):
        bad("is not a dictionary")
        return set()
    tracking, domains = data.get("NSPrivacyTracking", False), data.get("NSPrivacyTrackingDomains", [])
    if not isinstance(tracking, bool):
        bad("NSPrivacyTracking must be a Boolean")
    if not isinstance(domains, list) or not all(isinstance(d, str) for d in domains):
        bad("NSPrivacyTrackingDomains must be an array of strings")
    else:
        if tracking is True and "NSPrivacyTrackingDomains" in data and not domains:
            bad("NSPrivacyTracking is true, but NSPrivacyTrackingDomains is empty")
        if tracking is False and domains:
            bad("lists tracking domains although NSPrivacyTracking is false")
        for domain in domains:
            if "/" in domain or "?" in domain:
                bad("tracking domain %r must not contain a scheme, path or slash" % domain)
    declared, entries = set(), data.get("NSPrivacyAccessedAPITypes", [])
    if not isinstance(entries, list):
        bad("NSPrivacyAccessedAPITypes must be an array")
        entries = []
    for entry in entries:
        entry = entry if isinstance(entry, dict) else {}
        category, reasons = entry.get("NSPrivacyAccessedAPIType"), entry.get("NSPrivacyAccessedAPITypeReasons")
        if not isinstance(category, str) or category not in API_REASONS:
            bad("unknown API category %r" % (category,))
            continue
        declared.add(category)
        if not isinstance(reasons, list) or not reasons:
            bad("%s has no reasons" % category)
            continue
        for reason in reasons:
            if reason not in API_REASONS[category]:
                bad("reason %r does not belong to %s" % (reason, category))
    return declared


def check_privacy(app, info, report):
    declared, has_own = set(), os.path.isfile(os.path.join(app, "PrivacyInfo.xcprivacy"))
    for folder, dirs, files in os.walk(app):
        rel = os.path.relpath(folder, app)
        if "PrivacyInfo.xcprivacy" in files:
            path = os.path.join(folder, "PrivacyInfo.xcprivacy")
            found = check_manifest(path, os.path.relpath(path, app), report)
            # Static libraries keep their manifest in a resource bundle, but their code is in the app.
            if rel.split(os.sep)[0] not in ("Frameworks", "PlugIns", "Extensions", "Watch"):
                declared |= found
    if not has_own:
        report.add("PRIVACY-MANIFEST", WARNING, "the app bundle has no PrivacyInfo.xcprivacy", "", "itms-91053")
    used = symbols(os.path.join(app, str(info.get("CFBundleExecutable", ""))))
    for category, pattern in sorted(API_SYMBOLS.items()):
        if used and category not in declared and any(re.fullmatch(pattern, name) for name in used):
            report.add("REQUIRED-REASON", WARNING, "the executable uses %s APIs, but no manifest gives a reason"
                       % category.replace("NSPrivacyAccessedAPICategory", ""), "PrivacyInfo.xcprivacy",
                       "required-reason-api")
    frameworks = os.path.join(app, "Frameworks")
    for name in sorted(os.listdir(frameworks)) if os.path.isdir(frameworks) else []:
        bundle = os.path.join(frameworks, name)
        if name.endswith(".framework") and name[:-10] in LISTED_SDKS and not any(
                "PrivacyInfo.xcprivacy" in files for _, _, files in os.walk(bundle)):
            report.add("SDK-MANIFEST", WARNING, "%s is on Apple's list, but has no privacy manifest; update it" % name,
                       "Frameworks/" + name, "sdk-manifest")


def check_localized_purposes(info, app, report):
    keys = {k for k in info if is_purpose_key(k)}
    home = str(info.get("CFBundleDevelopmentRegion", "en")).lower()
    missing = []
    for name in sorted(os.listdir(app)):
        language = name[:-6]
        if not name.endswith(".lproj") or language == "Base" or language.lower() in (home, home.split("-")[0]):
            continue
        if not os.path.isfile(os.path.join(app, name, "Localizable.strings")):
            continue        # not a language of the interface itself
        path = os.path.join(app, name, "InfoPlist.strings")
        if keys - set(load_strings(path) if os.path.isfile(path) else {}):
            missing.append(language)
    if missing:
        report.add("PURPOSE-LANGUAGES", WARNING, "permission texts are not translated for: %s" % ", ".join(missing),
                   "Info.plist", "purpose-string-languages")


def check_signature(path, app, report):
    """An exported .ipa must carry distribution entitlements; an archive may still have development ones."""
    if not path.rstrip("/").endswith(".ipa"):
        return
    output = read_binary("codesign", "-d", "--entitlements", "-", "--xml", app)
    try:
        entitlements = plistlib.loads(output) if output else None
    except Exception:
        entitlements = None
    if entitlements is None:
        report.add("SIGNATURE", INFO, "entitlements could not be read (needs macOS and a signed app)")
        return
    if entitlements.get("get-task-allow"):
        report.add("SIGNATURE", ERROR, "the .ipa is signed for development (get-task-allow); export it for App Store "
                   "Connect", "entitlements")
    if entitlements.get("aps-environment") == "development":
        report.add("SIGNATURE", ERROR, "push notifications use the development environment", "entitlements",
                   "push-entitlement-missing")


def check_size(app, report):
    total = sum(os.lstat(os.path.join(folder, name)).st_size for folder, _, files in os.walk(app) for name in files)
    if total > 4 * 10 ** 9:
        report.add("APP-SIZE", ERROR, "the app is %.1f GB uncompressed; the limit is 4 GB" % (total / 1e9), "",
                   "build-size")


def check_live_version(info, report):
    """Ask Apple's public lookup service which version is on sale. Sends only the bundle ID."""
    query = urllib.parse.urlencode({"bundleId": info.get("CFBundleIdentifier", "")})
    try:
        with urllib.request.urlopen("https://itunes.apple.com/lookup?" + query, timeout=15) as reply:
            results = json.load(reply).get("results", [])
    except (OSError, ValueError) as error:
        report.add("LIVE-VERSION", WARNING, "could not ask the App Store: %s" % error)
        return None
    if not results:
        report.add("LIVE-VERSION", INFO, "not found in the US App Store; use --live-version if it is on sale elsewhere")
        return None
    report.add("LIVE-VERSION", INFO, "version %s is on sale" % results[0].get("version"))
    return results[0].get("version")


def check_purpose_strings(info, bundle, prefix, report):
    for key in sorted(k for k in info if is_purpose_key(k)):
        problem = purpose_problem(key, info[key])
        if problem:
            report.add("PURPOSE-STRING", problem[0], "%s %s" % (key, problem[1]), prefix + "Info.plist",
                       "purpose-string-key-name")
    for name in sorted(os.listdir(bundle)):
        path = os.path.join(bundle, name, "InfoPlist.strings")
        if not name.endswith(".lproj") or not os.path.isfile(path):
            continue
        for key, value in sorted(load_strings(path).items()):
            problem = purpose_problem(key, value) if is_purpose_key(key) else None
            if problem:
                report.add("PURPOSE-STRING", problem[0],
                           "%s %s (this file overrides Info.plist for that language)" % (key, problem[1]),
                           "%s%s/InfoPlist.strings" % (prefix, name), "purpose-string-key-name")


def check_binary(app, info, report):
    executable = os.path.join(app, str(info.get("CFBundleExecutable", "")))
    if not os.path.isfile(executable):
        report.add("LINKED-FRAMEWORKS", WARNING, "main executable not found; linked frameworks were not checked")
        return
    if not shutil.which("otool"):
        report.add("LINKED-FRAMEWORKS", INFO, "otool is unavailable (needs macOS); linked frameworks were not checked")
        return
    result = subprocess.run(["otool", "-L", executable], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            universal_newlines=True, timeout=60)
    if result.returncode != 0:
        report.add("LINKED-FRAMEWORKS", WARNING, "otool could not read the executable; frameworks were not checked")
        return
    if "/AppTrackingTransparency.framework/" in result.stdout and "NSUserTrackingUsageDescription" not in info:
        report.add("TRACKING-TEXT", WARNING, "App Tracking Transparency is linked, but NSUserTrackingUsageDescription "
                   "is missing; asking for permission would crash", "Info.plist", "tracking-permission")
    for name in SENSITIVE_FRAMEWORKS:
        if "/%s.framework/" % name in result.stdout:
            report.add("LINKED-FRAMEWORKS", WARNING,
                       "%s is linked; confirm that a feature the reviewer can reach uses it" % name,
                       os.path.basename(executable), "held-out-framework")


def check_app(path, report, live_version=None, last_build=None, online=False, today=None):
    """Check a build and return its Info.plist."""
    with tempfile.TemporaryDirectory(prefix="preflight-") as workdir:
        app = locate_app(path, workdir)
        plist = os.path.join(app, "Info.plist")
        if not os.path.isfile(plist):
            raise CannotRun("no Info.plist in %s" % app)
        info = load_plist(plist)
        if online and not live_version:
            live_version = check_live_version(info, report)
        check_versions(info, app, report, live_version, last_build)
        check_platform(info, app, report, today or datetime.date.today())
        check_orientations(info, report)
        check_info_keys(info, app, report)
        check_purpose_strings(info, app, "", report)
        check_localized_purposes(info, app, report)
        for rel, bundle in embedded_bundles(app):
            sub = os.path.join(bundle, "Info.plist")
            if os.path.isfile(sub):
                check_purpose_strings(load_plist(sub), bundle, rel + "/", report)
        check_privacy(app, info, report)
        if "ITSAppUsesNonExemptEncryption" not in info:
            report.add("EXPORT-COMPLIANCE", INFO,
                       "ITSAppUsesNonExemptEncryption is not set; every upload will wait for an answer", "Info.plist",
                       "export-compliance")
        check_binary(app, info, report)
        check_signature(path, app, report)
        check_size(app, report)
        return info


def find_build(root):
    """Return the newest build in the project, or in Xcode's archives for the same bundle ID."""
    found, bundle_ids = [], set()
    for folder, dirs, files in os.walk(root):
        if folder[len(root):].count(os.sep) >= 6:
            dirs[:] = []
        found += [os.path.join(folder, d) for d in dirs if d.endswith(".xcarchive")]
        found += [os.path.join(folder, f) for f in files if f.endswith(".ipa")]
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "Pods", "DerivedData", "SourcePackages")
                   and not d.endswith((".xcarchive", ".app", ".framework"))]
        for name in files:
            if name in ("project.pbxproj", "project.yml", "app.json"):
                with open(os.path.join(folder, name), encoding="utf-8", errors="replace") as handle:
                    bundle_ids |= set(re.findall(
                        r'(?:PRODUCT_BUNDLE_IDENTIFIER|"?bundleIdentifier"?)\s*[=:]\s*"?([\w.-]+)', handle.read()))
    if not found:
        archives = os.path.expanduser("~/Library/Developer/Xcode/Archives")
        for folder, dirs, _ in os.walk(archives):
            for name in [d for d in dirs if d.endswith(".xcarchive")]:
                dirs.remove(name)
                path = os.path.join(folder, name)
                try:
                    properties = load_plist(os.path.join(path, "Info.plist")).get("ApplicationProperties", {})
                except Exception:
                    continue
                if properties.get("CFBundleIdentifier") in bundle_ids:
                    found.append(path)
    return max(found, key=os.path.getmtime) if found else None


# --------------------------------------------------------------------------- screenshots

def image_info(path):
    """Return (width, height, has_alpha) of a PNG or JPEG, or None."""
    with open(path, "rb") as handle:
        data = handle.read()
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 26:
        width, height = struct.unpack(">II", data[16:24])
        return width, height, data[25] in (4, 6) or b"tRNS" in data[:data.find(b"IDAT")]
    position = 2
    while data[:2] == b"\xff\xd8" and position + 9 < len(data):
        if data[position] != 0xFF:
            return None
        marker = data[position + 1]
        if marker == 0xFF:
            position += 1
        elif 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[position + 5:position + 9])
            return width, height, False
        else:
            position += 2 + struct.unpack(">H", data[position + 2:position + 4])[0]
    return None


def check_screenshots(root, report, info=None, today=None):
    if not os.path.isdir(root):
        raise CannotRun("screenshot folder not found: %s" % root)
    sizes, per_folder, with_alpha = set(), {}, []
    for folder, _, files in os.walk(root):
        for name in sorted(files):
            if not name.lower().endswith((".png", ".jpg", ".jpeg")):
                continue
            path = os.path.join(folder, name)
            rel, image = os.path.relpath(path, root), image_info(path)
            if image is None:
                report.add("SCREENSHOT", ERROR, "is not a readable PNG or JPEG", rel, "screenshot-sizes")
                continue
            size = tuple(sorted(image[:2]))
            sizes.add(size)
            per_folder.setdefault((os.path.relpath(folder, root), size), []).append(name)
            if size not in IPHONE_SHOTS | IPAD_SHOTS | WATCH_SHOTS:
                report.add("SCREENSHOT", ERROR, "%d x %d is not an accepted iPhone, iPad or Apple Watch size"
                           % image[:2], rel, "screenshot-sizes")
            if image[2]:
                with_alpha.append(rel)
    if with_alpha:
        report.add("SCREENSHOT-ALPHA", WARNING, "%d files have an alpha channel; Apple asks for images without one"
                   % len(with_alpha), with_alpha[0], "screenshot-sizes")
    if not sizes:
        raise CannotRun("no PNG or JPEG files in %s" % root)
    for (folder, size), names in sorted(per_folder.items()):
        if len(names) > 10:
            report.add("SCREENSHOT", ERROR, "%d files of %d x %d; the limit is 10 per device size"
                       % ((len(names),) + size), folder, "screenshot-sizes")
    families = (info or {}).get("UIDeviceFamily", [])
    if not sizes & IPHONE_SHOTS and (not families or 1 in families):
        report.add("SCREENSHOT", ERROR, "there is no iPhone screenshot", "", "screenshot-sizes")
    if 2 in families and not sizes & IPAD_13_SHOTS:
        report.add("SCREENSHOT", ERROR, "the app runs on iPad, but there is no 13-inch iPad screenshot", "",
                   "screenshot-sizes")
    if not sizes & DUO_SHOTS:
        late = (today or datetime.date.today()) >= NEXT_DATE
        report.add("SCREENSHOT-DUO", WARNING if late else INFO,
                   "there is no iPhone Duo screenshot; Apple will require them from April 2027", "", "duo-screenshots")


# --------------------------------------------------------------------------- source

def source_files(root):
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")
                         and not d.endswith((".xcarchive", ".app", "Tests", "UITests")))
        for name in sorted(files):
            yield os.path.join(folder, name)


def release_lines(text):
    """Yield (number, line) for code compiled into Release; comments and #if DEBUG are dropped."""
    stack = []          # one entry per #if: "debug", "release" or "other"
    in_comment = False
    for number, line in enumerate(text.splitlines(), 1):
        if in_comment:
            if "*/" not in line:
                continue
            line, in_comment = line.split("*/", 1)[1], False
        line = re.sub(r"/\*.*?\*/", "", line)
        if "/*" in line:
            line, in_comment = line.split("/*", 1)[0], True
        line = re.sub(r"(?<!:)//.*$", "", line)
        directive = re.match(r"\s*#\s*(ifdef|ifndef|if|elseif|elif|else|endif)\b\s*(.*)", line)
        if directive:
            word, condition = directive.group(1), directive.group(2).strip()
            if word in ("if", "ifdef", "ifndef"):
                negated = word == "ifndef" or condition.startswith("!")
                is_debug = re.fullmatch(r"!?\s*\(?\s*(defined\()?\s*DEBUG\s*\)?\s*\)?", condition)
                stack.append(("release" if negated else "debug") if is_debug else "other")
            elif word == "endif":
                if stack:
                    stack.pop()
            elif stack:
                stack[-1] = {"debug": "release", "release": "debug"}.get(stack[-1], "other")
            continue
        if "debug" not in stack and line.strip():
            yield number, line


LINE_CHECKS = (
    ("HIDDEN-GESTURE", WARNING,
     re.compile(r"onTapGesture\(\s*count:\s*([3-9]|\d\d)|TapGesture\(\s*count:\s*([3-9]|\d\d)|numberOfTapsRequired\s*=\s*([3-9]|\d\d)"),
     "multi-tap gesture compiled into Release; hidden features fall under 2.5.19", "receipt-gated-unlock"),
    ("RUNTIME-TEST-GATE", WARNING, re.compile(r"sandboxReceipt"),
     "receipt check compiled into Release; it must not change what the app does", "receipt-gated-unlock"),
    ("EXTERNAL-BROWSER", WARNING,
     re.compile(r"UIApplication\.shared\.open\(.*\"https?://|LaunchMode\.externalApplication"),
     "web URL leaves the app; never do this in a sign-in flow", "sign-in-opens-browser"),
    ("RELAY-DOMAIN", WARNING, re.compile(r"privaterelay\.appleid\.com"),
     "checks for the old private relay domain; new addresses use private.icloud.com", "relay-domain"),
    ("THIRD-PARTY-AI", WARNING,
     re.compile(r"api\.openai\.com|api\.anthropic\.com|generativelanguage\.googleapis\.com|api\.mistral\.ai|"
                r"api\.deepseek\.com|openrouter\.ai/api|api\.groq\.com|api\.x\.ai"),
     "sends data to a third-party AI service; 5.1.2(i) needs disclosure and permission first, and an API key "
     "inside the app can be extracted", "third-party-ai"),
    ("EXTERNAL-PAYMENT", WARNING, re.compile(r"(buy|checkout)\.stripe\.com|paypal\.com/|paddle\.com/|gumroad\.com/"),
     "external payment link; digital goods need In-App Purchase except where 3.1.1(a) allows a link",
     "external-purchase"),
    ("PLATFORM-HOST", INFO, PLATFORM_HOST,
     "hosting-platform subdomain; some countries block these, and you cannot move it without an update",
     "platform-subdomain"),
)


def check_catalog(path, rel, report):
    try:
        with open(path, encoding="utf-8") as handle:
            catalog = json.load(handle)
        source, strings = catalog.get("sourceLanguage", "en"), catalog.get("strings", {})
    except (ValueError, AttributeError, OSError) as error:
        report.add("PURPOSE-CATALOG", WARNING, "could not read the string catalog: %s" % error, rel)
        return
    for key in sorted(k for k in strings if is_purpose_key(k)):
        unit = strings[key].get("localizations", {}).get(source, {}).get("stringUnit", {})
        problem = purpose_problem(key, unit.get("value", "")) if unit else (
            ERROR, "has no %r (source language) entry, so Xcode ships the key name as the text" % source)
        if problem:
            report.add("PURPOSE-CATALOG", problem[0], "%s %s" % (key, problem[1]), rel, "purpose-string-key-name")


def check_source(root, report):
    if not os.path.isdir(root):
        raise CannotRun("source folder not found: %s" % root)
    seen, code_files, has_manifest, native = [], 0, False, False
    for path in source_files(root):
        name, rel = os.path.basename(path), os.path.relpath(path, root)
        has_manifest = has_manifest or name == "PrivacyInfo.xcprivacy"
        if name == "InfoPlist.xcstrings":
            check_catalog(path, rel, report)
        if not name.endswith(NATIVE_EXT + CROSS_EXT) or re.search(r"\.(test|spec|config|min)\.\w+$|_test\.dart$", name):
            continue
        code_files += 1
        native = native or name.endswith(NATIVE_EXT)
        with open(path, encoding="utf-8", errors="replace") as handle:
            lines = list(release_lines(handle.read()))
        for number, line in lines:
            for check, level, pattern, message, case in LINE_CHECKS:
                if pattern.search(line):
                    report.add(check, level, message, "%s:%d" % (rel, number), case)
        seen.append("\n".join(line for _, line in lines))
    if not code_files:
        report.add("SOURCE", INFO, "no app source files found; only the built app can be checked")
        return
    code = "\n".join(seen)

    def has(pattern):
        return re.search(pattern, code) is not None

    if native and not has_manifest and has(r"UserDefaults|NSUserDefaults|@AppStorage|systemUptime|volumeAvailableCapacity"):
        report.add("PRIVACY-MANIFEST", ERROR, "required-reason APIs are used but no PrivacyInfo.xcprivacy exists", "",
                   "itms-91053")
    apple = has(r"ASAuthorizationAppleIDProvider|SignInWithApple|AppleAuthentication|appleAuth\b")
    social = has(r"GIDSignIn|GoogleSignIn|GoogleSignin|FacebookAuth|FBSDKLoginKit|FacebookLogin|LoginManager\(\)\.logIn|"
                 r"(tg://resolve|t\.me/)[^\"\'\\s]*[?&]start=|oauth\.telegram\.org")
    if social and not apple:
        report.add("LOGIN-SERVICES", WARNING, "third-party login without Sign in with Apple; "
                   "4.8 needs an equivalent privacy-preserving option", "", "only-third-party-login")
    if (apple or social) and not has(r"(?i)delete\w*account|account\w*delet"):
        report.add("ACCOUNT-DELETION", WARNING, "sign-in found, but nothing that looks like in-app account deletion", "",
                   "no-account-deletion")
    if apple and native and not has(r"authorizationCode"):
        report.add("APPLE-TOKEN-REVOKE", WARNING, "Sign in with Apple never reads authorizationCode, so its token "
                   "probably cannot be revoked on deletion", "", "apple-token-not-revoked")
    sells = has(r"\.purchase\(|purchasePackage|purchaseStoreProduct|buyNonConsumable|requestPurchase\(|SKPaymentQueue|"
                r"SubscriptionStoreView|ProductView\(")
    if sells and not has(r"AppStore\.sync|restorePurchases|restoreCompletedTransactions|storeButton\(.*restore"):
        report.add("RESTORE-PURCHASES", WARNING, "purchases found, but no restore action", "", "restore-purchases")
    fixed = len(re.findall(r"UIScreen\.main\.bounds|UIDevice\.current\.orientation|userInterfaceIdiom\s*==|"
                           r"\.statusBarOrientation", code))
    if fixed:
        report.add("FIXED-LAYOUT", INFO, "%d places read the screen size, orientation or device type; check them on "
                   "iPhone Duo and in a resized window" % fixed, "", "resizable-layout")


# --------------------------------------------------------------------------- output

def reference_file(name):
    """Return the reference file that explains an ID, relative to the skill folder."""
    skill = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for folder, _, files in os.walk(os.path.join(skill, "references")):
        for file in files:
            path = os.path.join(folder, file)
            with open(path, encoding="utf-8") as handle:
                if "### `%s` " % name in handle.read():
                    return os.path.relpath(path, skill)
    return None


def render(report):
    findings = report.sorted()
    lines = []
    for level, title in ((ERROR, "ERRORS"), (WARNING, "WARNINGS"), (INFO, "INFO")):
        group = [f for f in findings if f["level"] == level]
        if group:
            lines.append("%s (%d)" % (title, len(group)))
            for f in group:
                lines.append("  [%s] %s" % (f["check"], f["message"]))
                if f["where"]:
                    lines.append("      at   %s" % f["where"])
                if f["see"]:
                    lines.append("      see  %s" % " in ".join(filter(None, (f["see"], reference_file(f["see"])))))
            lines.append("")
    count = {level: sum(f["level"] == level for f in findings) for level in ORDER}
    lines.append("%d error(s), %d warning(s). A clean result is not an approval: the demo account, screenshots, "
                 "privacy answers and App Store Connect state still need checking." % (count[ERROR], count[WARNING]))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only App Store preflight. Never uploads or submits.")
    parser.add_argument("path", nargs="?", help="project folder or build; default: the current folder")
    parser.add_argument("--app", help="built .xcarchive, .ipa or .app")
    parser.add_argument("--source", help="project folder")
    parser.add_argument("--screenshots", help="folder with screenshot files")
    parser.add_argument("--online", action="store_true", help="ask the App Store which version is on sale")
    parser.add_argument("--live-version", help="version on sale now, e.g. 1.2.0")
    parser.add_argument("--last-build", help="highest build number in App Store Connect")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    args = parser.parse_args(argv)
    if args.path and (args.app or args.source):
        parser.error("give a path or --app/--source, not both")
    app, source, report, info = args.app, args.source, Report(), None
    if not app and not source and (args.path or not args.screenshots):
        path = os.path.abspath(args.path or ".")
        if path.endswith((".app", ".xcarchive", ".ipa")) or not os.path.isdir(path):
            app = path
        else:
            source, app = path, find_build(path)
            if app:
                report.add("BUILD", INFO, "checked the newest build found", app)
            else:
                report.add("BUILD", WARNING, "no .xcarchive or .ipa found; most problems can only be seen in a build")
    if (args.live_version or args.last_build or args.online) and not app:
        parser.error("--online, --live-version and --last-build need a build")
    try:
        if app:
            info = check_app(app, report, args.live_version, args.last_build, args.online)
        if source:
            check_source(source, report)
        if args.screenshots:
            check_screenshots(args.screenshots, report, info)
    except (CannotRun, OSError, plistlib.InvalidFileException, subprocess.TimeoutExpired) as error:
        print("preflight: %s" % error, file=sys.stderr)
        return 2
    if (datetime.date.today() - CHECKED).days > 90:
        report.add("RULES-AGE", INFO, "these rules were last compared with Apple on %s; update the skill" % CHECKED)
    print(json.dumps(report.sorted(), indent=2, ensure_ascii=False) if args.json else render(report))
    levels = {f["level"] for f in report.findings}
    return 1 if ERROR in levels or (args.strict and WARNING in levels) else 0


if __name__ == "__main__":
    sys.exit(main())
