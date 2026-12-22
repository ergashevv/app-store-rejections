import contextlib
import datetime
import io
import json
import os
import plistlib
import struct
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "app-store-rejections", "scripts"))
import preflight  # noqa: E402

ALL_ORIENTATIONS = sorted(preflight.IPAD_ORIENTATIONS)
GOOD = "Used when you tap Take photo, for example to photograph a receipt."


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = temp.name

    def write(self, rel, content):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(content if isinstance(content, bytes) else content.encode("utf-8"))
        return path

    def make_app(self, base="Demo.app", manifest=True, **overrides):
        info = {"CFBundleShortVersionString": "1.2.0", "CFBundleVersion": "42", "UIDeviceFamily": [1],
                "ITSAppUsesNonExemptEncryption": False, "NSCameraUsageDescription": GOOD,
                "DTSDKName": "iphoneos27.2", "MinimumOSVersion": "17.0", "UILaunchScreen": {},
                "UIApplicationSceneManifest": {"UISceneConfigurations": {"Main": []}}}
        info.update(overrides)
        self.write(base + "/Info.plist", plistlib.dumps({k: v for k, v in info.items() if v is not None}))
        if manifest:
            self.write(base + "/PrivacyInfo.xcprivacy", plistlib.dumps({}))
        return os.path.join(self.root, base)

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = preflight.main(list(args) + ["--json"])
        return code, (json.loads(out.getvalue()) if out.getvalue() else []), err.getvalue()

    def found(self, findings, check, level=None):
        return [f for f in findings if f["check"] == check and level in (None, f["level"])]


class AppTests(Base):
    def test_good_app_has_no_errors(self):
        code, findings, _ = self.run_cli("--app", self.make_app())
        self.assertEqual(code, 0)
        self.assertFalse([f for f in findings if f["level"] == "error"])

    def test_key_name_in_compiled_strings_is_an_error(self):
        app = self.make_app()
        self.write("Demo.app/en.lproj/InfoPlist.strings",
                   plistlib.dumps({"NSCameraUsageDescription": "NSCameraUsageDescription"}, fmt=plistlib.FMT_BINARY))
        code, findings, _ = self.run_cli("--app", app)
        self.assertEqual(code, 1)
        self.assertEqual(self.found(findings, "PURPOSE-STRING", "error")[0]["where"], "en.lproj/InfoPlist.strings")

    def test_text_strings_file_is_read(self):
        app = self.make_app()
        self.write("Demo.app/en.lproj/InfoPlist.strings", '"NSCameraUsageDescription" = "TODO";')
        self.assertTrue(self.found(self.run_cli("--app", app)[1], "PURPOSE-STRING", "error"))

    def test_short_cjk_purpose_string_is_accepted(self):
        app = self.make_app()
        self.write("Demo.app/ja.lproj/InfoPlist.strings",
                   plistlib.dumps({"NSCameraUsageDescription": "領収書の撮影に使います"}))
        self.assertFalse(self.found(self.run_cli("--app", app)[1], "PURPOSE-STRING"))

    def test_empty_purpose_string_is_an_error(self):
        app = self.make_app(NSCameraUsageDescription="")
        self.assertTrue(self.found(self.run_cli("--app", app)[1], "PURPOSE-STRING", "error"))

    def test_ipad_needs_every_orientation(self):
        for value, bad in ((None, True), (["UIInterfaceOrientationPortrait"], True), (ALL_ORIENTATIONS, False)):
            with self.subTest(value=value):
                app = self.make_app(UIDeviceFamily=[1, 2], UISupportedInterfaceOrientations=value)
                self.assertEqual(bool(self.found(self.run_cli("--app", app)[1], "ORIENTATIONS", "error")), bad)

    def test_iphone_only_app_may_omit_orientations(self):
        self.assertFalse(self.found(self.run_cli("--app", self.make_app())[1], "ORIENTATIONS"))

    def test_version_must_be_newer(self):
        app = self.make_app()
        for live, bad in (("1.2.0", True), ("1.2", True), ("1.10", True), ("1.1.9", False)):
            with self.subTest(live=live):
                findings = self.run_cli("--app", app, "--live-version", live)[1]
                self.assertEqual(bool(self.found(findings, "VERSION-NOT-NEWER", "error")), bad)

    def test_build_must_be_newer(self):
        app = self.make_app()
        for last, bad in (("42", True), ("100", True), ("9", False)):
            with self.subTest(last=last):
                findings = self.run_cli("--app", app, "--last-build", last)[1]
                self.assertEqual(bool(self.found(findings, "BUILD-NOT-NEWER", "error")), bad)

    def test_extension_versions_are_compared(self):
        app = self.make_app()
        self.make_app("Demo.app/PlugIns/Good.appex")
        self.assertFalse(self.found(self.run_cli("--app", app)[1], "EXTENSION-VERSION"))
        self.make_app("Demo.app/PlugIns/Old.appex", CFBundleVersion="1")
        self.assertEqual(len(self.found(self.run_cli("--app", app)[1], "EXTENSION-VERSION", "error")), 1)

    def test_missing_manifest_and_encryption_key(self):
        findings = self.run_cli("--app", self.make_app(manifest=False, ITSAppUsesNonExemptEncryption=None))[1]
        self.assertTrue(self.found(findings, "PRIVACY-MANIFEST", "warning"))
        self.assertTrue(self.found(findings, "EXPORT-COMPLIANCE", "info"))

    def test_xcarchive_and_ipa_are_opened(self):
        self.make_app("Demo.xcarchive/Products/Applications/Demo.app", UIDeviceFamily=[2])
        app = self.make_app("src/Payload/Demo.app", UIDeviceFamily=[2])
        ipa = os.path.join(self.root, "Demo.ipa")
        with zipfile.ZipFile(ipa, "w") as archive:
            for name in ("Info.plist", "PrivacyInfo.xcprivacy"):
                archive.write(os.path.join(app, name), "Payload/Demo.app/" + name)
        for path in (os.path.join(self.root, "Demo.xcarchive"), ipa):
            with self.subTest(path=path):
                self.assertTrue(self.found(self.run_cli("--app", path)[1], "ORIENTATIONS", "error"))

    def test_unusable_input_returns_2(self):
        bad_ipa = self.write("bad.ipa", "not a zip")
        broken = self.make_app("Broken.app")
        self.write("Broken.app/Info.plist", "not a plist")
        for path in (os.path.join(self.root, "missing.ipa"), bad_ipa, self.write("a.txt", "x"), broken):
            with self.subTest(path=path):
                code, findings, err = self.run_cli("--app", path)
                self.assertEqual((code, findings), (2, []))
                self.assertIn("preflight:", err)

    def test_strict_fails_on_warnings(self):
        app = self.make_app(manifest=False)
        self.assertEqual(self.run_cli("--app", app)[0], 0)
        self.assertEqual(self.run_cli("--app", app, "--strict")[0], 1)


class RequirementTests(Base):
    BEFORE, AFTER = datetime.date(2027, 1, 1), datetime.date(2027, 5, 1)

    def check(self, today=BEFORE, **overrides):
        report = preflight.Report()
        preflight.check_app(self.make_app(**overrides), report, today=today)
        return report.findings

    def test_sdk(self):
        for sdk, today, level in (("iphoneos18.5", self.BEFORE, "error"), ("iphoneos26.2", self.BEFORE, "warning"),
                                  ("iphoneos26.2", self.AFTER, "error"), ("iphoneos27.0", self.AFTER, None)):
            with self.subTest(sdk=sdk, today=today):
                found = self.found(self.check(today, DTSDKName=sdk), "SDK")
                self.assertEqual([f["level"] for f in found], [level] if level else [])

    def test_minimum_ios(self):
        for version, today, level in (("12.0", self.BEFORE, "error"), ("14.0", self.BEFORE, "warning"),
                                      ("14.0", self.AFTER, "error"), ("15.0", self.AFTER, None)):
            with self.subTest(version=version, today=today):
                found = self.found(self.check(today, MinimumOSVersion=version), "MINIMUM-IOS")
                self.assertEqual([f["level"] for f in found], [level] if level else [])

    def test_launch_screen_depends_on_the_sdk(self):
        self.assertTrue(self.found(self.check(UILaunchScreen=None), "LAUNCH-SCREEN", "error"))
        self.assertFalse(self.found(self.check(UILaunchScreen=None, DTSDKName="iphoneos26.2"), "LAUNCH-SCREEN"))
        self.assertFalse(self.found(self.check(), "LAUNCH-SCREEN"))

    def test_scene_lifecycle(self):
        protocol = b"          -[UIApplicationDelegate application:configurationForConnectingSceneSession:options:]"
        method = b"          0x100001D68  -[App application:configurationForConnectingSceneSession:options:]"
        for used, classes, level in ((set(), protocol, "error"), (set(), method, None), (set(), None, "info"),
                                     ({"_$s7SwiftUI3AppPAAE4mainyyFZ"}, protocol, None)):
            with self.subTest(used=used, classes=classes), mock.patch.object(preflight, "symbols", return_value=used), \
                    mock.patch.object(preflight, "read_binary", return_value=classes):
                found = self.found(self.check(UIApplicationSceneManifest=None), "SCENE-LIFECYCLE")
                self.assertEqual([f["level"] for f in found], [level] if level else [])
        self.assertFalse(self.found(self.check(), "SCENE-LIFECYCLE"))

    def test_ignored_keys(self):
        findings = self.check(UIRequiresFullScreen=True, UIDesignRequiresCompatibility=True)
        self.assertTrue(self.found(findings, "FULL-SCREEN-KEY") and self.found(findings, "OLD-DESIGN-KEY"))
        findings = self.check(UIRequiresFullScreen=True, UIDesignRequiresCompatibility=True, DTSDKName="iphoneos26.2")
        self.assertFalse(self.found(findings, "FULL-SCREEN-KEY") or self.found(findings, "OLD-DESIGN-KEY"))

    def test_plain_info_plist_problems(self):
        for check, bad in (("SIMULATOR-BUILD", {"CFBundleSupportedPlatforms": ["iPhoneSimulator"]}),
                           ("VERSION-FORMAT", {"CFBundleShortVersionString": "1.2-beta"}),
                           ("BETA-XCODE", {"DTXcodeBuild": "27C5031a"}),
                           ("INSECURE-HTTP", {"NSAppTransportSecurity": {"NSAllowsArbitraryLoads": True}}),
                           ("BACKGROUND-MODES", {"UIBackgroundModes": ["audio"]})):
            with self.subTest(check=check):
                self.assertTrue(self.found(self.check(**bad), check))
                self.assertFalse(self.found(self.check(DTXcodeBuild="27C47"), check))

    def manifest_errors(self, data):
        app = self.make_app()
        self.write("Demo.app/PrivacyInfo.xcprivacy", data if isinstance(data, bytes) else plistlib.dumps(data))
        return self.found(self.run_cli("--app", app)[1], "MANIFEST-INVALID", "error")

    def test_manifest_rules(self):
        def api(category, *reasons):
            return {"NSPrivacyAccessedAPITypes": [{"NSPrivacyAccessedAPIType": "NSPrivacyAccessedAPICategory" + category,
                                                   "NSPrivacyAccessedAPITypeReasons": list(reasons)}]}
        good = [api("UserDefaults", "CA92.1", "1C8F.1"), {"NSPrivacyTracking": False, "NSPrivacyTrackingDomains": []},
                {"NSPrivacyTracking": True, "NSPrivacyTrackingDomains": ["ads.example.com"]}]
        bad = [b"not a plist", [], api("UserDefaults", "C617.1"), api("Contacts", "CA92.1"), api("DiskSpace"),
               {"NSPrivacyTracking": "YES"}, {"NSPrivacyTracking": True, "NSPrivacyTrackingDomains": []},
               {"NSPrivacyTracking": False, "NSPrivacyTrackingDomains": ["ads.example.com"]},
               {"NSPrivacyTracking": True, "NSPrivacyTrackingDomains": ["https://ads.example.com/"]}]
        for data in good:
            with self.subTest(data=data):
                self.assertFalse(self.manifest_errors(data))
        for data in bad:
            with self.subTest(data=data):
                self.assertTrue(self.manifest_errors(data))

    def test_required_reason(self):
        app = self.make_app()
        with mock.patch.object(preflight, "symbols", return_value={"_OBJC_CLASS_$_NSUserDefaults"}):
            self.assertTrue(self.found(self.run_cli("--app", app)[1], "REQUIRED-REASON", "warning"))
            # A static library keeps its manifest in a resource bundle.
            self.write("Demo.app/Lib.bundle/PrivacyInfo.xcprivacy", plistlib.dumps({"NSPrivacyAccessedAPITypes": [
                {"NSPrivacyAccessedAPIType": "NSPrivacyAccessedAPICategoryUserDefaults",
                 "NSPrivacyAccessedAPITypeReasons": ["CA92.1"]}]}))
            self.assertFalse(self.found(self.run_cli("--app", app)[1], "REQUIRED-REASON"))

    def test_listed_sdk_needs_a_manifest(self):
        app = self.make_app()
        self.write("Demo.app/Frameworks/Lottie.framework/Info.plist", plistlib.dumps({}))
        self.write("Demo.app/Frameworks/Ours.framework/Info.plist", plistlib.dumps({}))
        found = self.found(self.run_cli("--app", app)[1], "SDK-MANIFEST")
        self.assertEqual([f["where"] for f in found], ["Frameworks/Lottie.framework"])
        self.write("Demo.app/Frameworks/Lottie.framework/PrivacyInfo.xcprivacy", plistlib.dumps({}))
        self.assertFalse(self.found(self.run_cli("--app", app)[1], "SDK-MANIFEST"))

    def test_purpose_strings_in_every_language(self):
        app = self.make_app()
        self.write("Demo.app/de.lproj/Localizable.strings", '"a" = "b";')
        self.assertTrue(self.found(self.run_cli("--app", app)[1], "PURPOSE-LANGUAGES"))
        self.write("Demo.app/de.lproj/InfoPlist.strings", '"NSCameraUsageDescription" = "%s";' % GOOD)
        self.assertFalse(self.found(self.run_cli("--app", app)[1], "PURPOSE-LANGUAGES"))

    def test_ipa_signature(self):
        for entitlements, bad in (({"get-task-allow": True}, True), ({"aps-environment": "development"}, True),
                                  ({"get-task-allow": False, "aps-environment": "production"}, False)):
            with self.subTest(entitlements=entitlements), \
                    mock.patch.object(preflight, "read_binary", return_value=plistlib.dumps(entitlements)):
                report = preflight.Report()
                preflight.check_signature("Demo.ipa", "Demo.app", report)
                self.assertEqual(bool(report.findings), bad)


class CommandTests(Base):
    def test_one_path_finds_the_newest_build(self):
        for name, build, age in (("Old", "41", 1000), ("New", "42", 0)):
            self.make_app("build/%s.xcarchive/Products/Applications/Demo.app" % name, CFBundleVersion=build)
            path = os.path.join(self.root, "build", name + ".xcarchive")
            os.utime(path, (os.stat(path).st_mtime - age,) * 2)
        self.write("App/A.swift", "x.onTapGesture(count: 7) {}")
        findings = self.run_cli(self.root)[1]
        self.assertIn("(42)", self.found(findings, "APP-VERSION")[0]["message"])
        self.assertTrue(self.found(findings, "HIDDEN-GESTURE"))

    def test_path_without_a_build(self):
        self.write("App/A.swift", "let a = 1")
        with mock.patch.object(preflight.os.path, "expanduser", return_value=os.path.join(self.root, "none")):
            self.assertTrue(self.found(self.run_cli(self.root)[1], "BUILD", "warning"))

    def test_network_is_used_only_when_asked(self):
        app = self.make_app(CFBundleIdentifier="com.example.demo")
        reply = io.BytesIO(b'{"results": [{"version": "1.2.0"}]}')
        with mock.patch.object(preflight.urllib.request, "urlopen", return_value=reply) as call:
            self.run_cli(app)
            call.assert_not_called()
            self.assertTrue(self.found(self.run_cli(app, "--online")[1], "VERSION-NOT-NEWER", "error"))
            call.assert_called_once()

    def png(self, name, width, height, colour=2):
        self.write("shots/" + name, b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sIIBB", 13, b"IHDR", width, height, 8, colour)
                   + b"\0" * 7 + b"\0\0\0\0IDAT")

    def shots(self, *args):
        return self.run_cli("--screenshots", os.path.join(self.root, "shots"), *args)[1]

    def test_screenshots(self):
        self.png("a.png", 1320, 2868)
        self.assertFalse(self.found(self.shots(), "SCREENSHOT"))
        self.assertTrue(self.found(self.shots(), "SCREENSHOT-DUO"))
        self.assertTrue(self.found(self.shots("--app", self.make_app(UIDeviceFamily=[1, 2])), "SCREENSHOT", "error"))
        self.png("b.png", 2064, 2752)
        self.png("duo.png", 2853, 2007)
        self.assertFalse(self.found(self.shots("--app", self.make_app(UIDeviceFamily=[1, 2])), "SCREENSHOT"))
        self.assertFalse(self.found(self.shots(), "SCREENSHOT-DUO"))
        self.png("alpha.png", 1320, 2868, 6)
        self.png("odd.png", 1000, 2000)
        self.write("shots/broken.jpg", "x")
        self.assertEqual({f["where"] for f in self.found(self.shots(), "SCREENSHOT", "error")},
                         {"odd.png", "broken.jpg"})
        self.assertEqual(len(self.found(self.shots(), "SCREENSHOT-ALPHA", "warning")), 1)

    def test_output_names_the_reference_file(self):
        self.assertEqual(preflight.reference_file("launch-screen"), os.path.join("references", "requirements.md"))
        self.assertIsNone(preflight.reference_file("no-such-id"))

    def test_jpeg_size(self):
        path = self.write("a.jpg", b"\xff\xd8\xff\xe0\0\x04ab\xff\xc0\0\x11\x08" + struct.pack(">HH", 2868, 1320) + b"\0" * 9)
        self.assertEqual(preflight.image_info(path), (1320, 2868, False))


class SourceTests(Base):
    def scan(self, code, name="App/View.swift"):
        self.write(name, code)
        return self.run_cli("--source", self.root)[1]

    def test_hidden_gesture(self):
        self.assertTrue(self.found(self.scan("Text(v).onTapGesture(count: 7) { unlock() }"), "HIDDEN-GESTURE"))

    def test_double_tap_is_fine(self):
        self.assertFalse(self.found(self.scan("Image(x).onTapGesture(count: 2) { zoom() }"), "HIDDEN-GESTURE"))

    def test_debug_code_and_comments_are_ignored(self):
        for code in ("#if DEBUG\nx.onTapGesture(count: 7) {}\n#endif",
                     "#if !DEBUG\nlet a = 1\n#else\nx.onTapGesture(count: 7) {}\n#endif",
                     "#if DEBUG\n#if os(iOS)\nx.onTapGesture(count: 7) {}\n#endif\n#endif",
                     "// x.onTapGesture(count: 7)", "/* start\nx.onTapGesture(count: 7)\n*/"):
            with self.subTest(code=code):
                self.assertFalse(self.found(self.scan(code), "HIDDEN-GESTURE"))

    def test_release_branches_are_checked(self):
        for code in ("#if DEBUG\nlet a = 1\n#else\nx.onTapGesture(count: 7) {}\n#endif",
                     "#if !DEBUG\nx.onTapGesture(count: 7) {}\n#endif",
                     "#if DEBUG || BETA\nx.onTapGesture(count: 7) {}\n#endif",
                     "#if DEBUG\n#endif\nx.onTapGesture(count: 7) {}"):
            with self.subTest(code=code):
                self.assertTrue(self.found(self.scan(code), "HIDDEN-GESTURE"))

    def test_url_is_not_mistaken_for_a_comment(self):
        code = 'UIApplication.shared.open(URL(string: "https://example.com")!)'
        self.assertTrue(self.found(self.scan(code), "EXTERNAL-BROWSER"))

    def test_manifest_needed_for_user_defaults(self):
        self.assertTrue(self.found(self.scan("UserDefaults.standard.bool(forKey: k)"), "PRIVACY-MANIFEST", "error"))
        self.write("App/PrivacyInfo.xcprivacy", plistlib.dumps({}))
        self.assertFalse(self.found(self.run_cli("--source", self.root)[1], "PRIVACY-MANIFEST"))

    def test_login_checks(self):
        findings = self.scan("GIDSignIn.sharedInstance.signIn()")
        self.assertTrue(self.found(findings, "LOGIN-SERVICES"))
        self.assertTrue(self.found(findings, "ACCOUNT-DELETION"))
        findings = self.scan("GIDSignIn.x(); SignInWithAppleButton(); c.authorizationCode; func deleteAccount() {}")
        for check in ("LOGIN-SERVICES", "ACCOUNT-DELETION", "APPLE-TOKEN-REVOKE"):
            self.assertFalse(self.found(findings, check))

    def test_telegram_support_link_is_not_a_login(self):
        self.assertFalse(self.found(self.scan('let help = "https://t.me/example_support"'), "LOGIN-SERVICES"))
        self.assertTrue(self.found(self.scan('let login = "https://t.me/example_bot?start=x"'), "LOGIN-SERVICES"))

    def test_restore_purchases(self):
        self.assertTrue(self.found(self.scan("try await product.purchase()"), "RESTORE-PURCHASES"))
        self.assertFalse(self.found(self.scan("product.purchase(); AppStore.sync()"), "RESTORE-PURCHASES"))

    def test_catalog_without_source_language(self):
        def catalog(languages):
            units = {lang: {"stringUnit": {"state": "translated", "value": GOOD}} for lang in languages}
            return json.dumps({"sourceLanguage": "en",
                               "strings": {"NSCameraUsageDescription": {"localizations": units}}})
        name = "App/InfoPlist.xcstrings"
        self.assertTrue(self.found(self.scan(catalog(["de"]), name), "PURPOSE-CATALOG", "error"))
        self.assertFalse(self.found(self.scan(catalog(["en", "de"]), name), "PURPOSE-CATALOG"))

    def test_new_line_checks(self):
        for check, bad, good in (
                ("RELAY-DOMAIN", 'e.hasSuffix("privaterelay.appleid.com")', 'e.hasSuffix("private.icloud.com")'),
                ("THIRD-PARTY-AI", 'let u = "https://api.openai.com/v1"', 'let u = "https://api.example.com/v1"'),
                ("EXTERNAL-PAYMENT", 'let u = "https://buy.stripe.com/x"', 'let u = "https://example.com/x"')):
            with self.subTest(check=check):
                self.assertTrue(self.found(self.scan(bad), check))
                self.assertFalse(self.found(self.scan(good), check))

    def test_flutter_and_react_native(self):
        findings = self.scan("await GoogleSignIn().signIn(); await Purchases.purchasePackage(p);", "lib/a.dart")
        for check in ("LOGIN-SERVICES", "ACCOUNT-DELETION", "RESTORE-PURCHASES"):
            self.assertTrue(self.found(findings, check))
        self.assertFalse(self.found(findings, "PRIVACY-MANIFEST"))
        findings = self.scan("GoogleSignIn(); SignInWithApple.x(); deleteAccount(); purchasePackage(p); restorePurchases();",
                             "lib/a.dart")
        for check in ("LOGIN-SERVICES", "ACCOUNT-DELETION", "RESTORE-PURCHASES"):
            self.assertFalse(self.found(findings, check))

    def test_dependencies_are_skipped(self):
        self.assertFalse(self.found(self.scan("x.onTapGesture(count: 7) {}", "Pods/Lib/A.swift"), "HIDDEN-GESTURE"))


if __name__ == "__main__":
    unittest.main()
