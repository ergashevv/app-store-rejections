#!/usr/bin/env python3
"""Read-only check of an app's App Store Connect record before you submit it.

    store_check.py com.example.myapp
    store_check.py com.example.myapp --json

Needs an App Store Connect API team key in the environment:

    ASC_KEY_ID      the key ID
    ASC_ISSUER_ID   the issuer ID
    ASC_KEY_PATH    the .p8 file; default ~/.appstoreconnect/private_keys/AuthKey_<key ID>.p8

It sends only GET requests: to Apple, and to the support and privacy pages in your own
listing (skip those with --no-pages). It changes nothing and never prints the key or the
demo password. Standard library plus the openssl command; Python 3.9+.

Exit codes: 0 no errors, 1 at least one error (or a warning with --strict),
2 the check could not run.
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from preflight import ERROR, INFO, WARNING, CannotRun, Report, render

API = "https://api.appstoreconnect.apple.com"
EDITABLE = {"PREPARE_FOR_SUBMISSION", "READY_FOR_REVIEW", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED",
            "INVALID_BINARY"}
IN_REVIEW = {"WAITING_FOR_REVIEW", "IN_REVIEW", "ACCEPTED", "PENDING_DEVELOPER_RELEASE", "PENDING_APPLE_RELEASE",
             "PROCESSING_FOR_DISTRIBUTION"}
OPTIONAL_AGE_FIELDS = {"kidsAgeBand", "ageRatingOverride", "ageRatingOverrideV2", "koreaAgeRatingOverride",
                       "gracRatingClassificationNumber", "developerAgeRatingInfoUrl", "socialMediaAgeRestricted"}
TERMS = re.compile(r"https?://\S*(terms|eula|stdeula|legal|tos)\S*", re.I)


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def raw_signature(der):
    """Convert openssl's DER signature to the 64-byte form that a JWT needs."""
    def integer(position):
        length = der[position + 1]
        value = der[position + 2:position + 2 + length].lstrip(b"\0")
        return value.rjust(32, b"\0"), position + 2 + length

    first, position = integer(2)
    second, _ = integer(position)
    return first + second


def make_token():
    key_id, issuer = os.environ.get("ASC_KEY_ID"), os.environ.get("ASC_ISSUER_ID")
    if not key_id or not issuer:
        raise CannotRun("set ASC_KEY_ID and ASC_ISSUER_ID (App Store Connect > Users and Access > Integrations)")
    path = os.path.expanduser(os.environ.get("ASC_KEY_PATH")
                              or "~/.appstoreconnect/private_keys/AuthKey_%s.p8" % key_id)
    if not os.path.isfile(path):
        raise CannotRun("key file not found; set ASC_KEY_PATH")
    now = int(time.time())
    parts = [{"alg": "ES256", "kid": key_id, "typ": "JWT"},
             {"iss": issuer, "iat": now - 60, "exp": now + 900, "aud": "appstoreconnect-v1"}]
    body = ".".join(b64url(json.dumps(part).encode()) for part in parts)
    try:
        result = subprocess.run(["openssl", "dgst", "-sha256", "-sign", path], input=body.encode(),
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
    except OSError:
        raise CannotRun("the openssl command is needed to sign the request")
    if result.returncode:
        raise CannotRun("openssl could not read the key file")
    return body + "." + b64url(raw_signature(result.stdout))


class Client:
    def __init__(self, token):
        self.token = token

    def get(self, path, **params):
        """Return the decoded reply, or None for 404."""
        query = "?" + urllib.parse.urlencode(params) if params else ""
        request = urllib.request.Request(API + path + query, headers={"Authorization": "Bearer " + self.token})
        try:
            with urllib.request.urlopen(request, timeout=30) as reply:
                return json.load(reply)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return None
            hint = {401: "the key was refused; check the key, the issuer ID and this computer's clock",
                    403: "the key's role may not read this"}.get(error.code, "unexpected reply")
            raise CannotRun("App Store Connect answered %d for %s: %s" % (error.code, path, hint))
        except urllib.error.URLError as error:
            raise CannotRun("App Store Connect could not be reached: %s" % error.reason)


def rows(reply):
    return (reply or {}).get("data") or []


def attributes(item):
    return (item or {}).get("attributes") or {}


def guarded(report, name, function, *args):
    """Run one check. A failure is reported as not checked and does not stop the others."""
    try:
        return function(*args)
    except CannotRun as error:
        report.add("NOT-CHECKED", WARNING, "%s: %s" % (name, error))
        return None


def check_build(client, version, report):
    build = (client.get("/v1/appStoreVersions/%s/build" % version["id"]) or {}).get("data")
    if not build:
        report.add("BUILD", ERROR, "no build is attached to this version", "", "wrong-build-attached")
        return
    data = attributes(build)
    report.add("BUILD", INFO, "build %s is attached, uploaded %s; confirm that it is the one you tested"
               % (data.get("version"), str(data.get("uploadedDate"))[:10]), "", "wrong-build-attached")
    if data.get("processingState") != "VALID":
        report.add("BUILD", ERROR, "the attached build's state is %s" % data.get("processingState"))
    if data.get("expired"):
        report.add("BUILD", ERROR, "the attached build has expired")
    if data.get("usesNonExemptEncryption") is None:
        report.add("EXPORT-COMPLIANCE", ERROR, "the encryption question is not answered for this build", "",
                   "export-compliance")


def check_newest_build(client, app, version, report):
    newest = rows(client.get("/v1/builds", **{"filter[app]": app["id"], "sort": "-uploadedDate", "limit": 1}))
    attached = (client.get("/v1/appStoreVersions/%s/build" % version["id"]) or {}).get("data")
    if newest and attached and newest[0]["id"] != attached["id"]:
        report.add("BUILD", WARNING, "a newer build exists: %s" % attributes(newest[0]).get("version"), "",
                   "wrong-build-attached")


def check_listing(client, version, first_version, sells_subscriptions, report):
    pages = set()
    listings = rows(client.get("/v1/appStoreVersions/%s/appStoreVersionLocalizations" % version["id"], limit=200))
    if not listings:
        report.add("LISTING", ERROR, "the version has no localization")
    for item in listings:
        data = attributes(item)
        where = data.get("locale", "?")
        required = ["description", "keywords", "supportUrl"] + ([] if first_version else ["whatsNew"])
        for field in required:
            if not (data.get(field) or "").strip():
                report.add("LISTING", ERROR, "%s is empty" % field, where, "metadata-limits")
        # Apple's help says 100 bytes, but approved listings hold 100 characters of 2 or 3 bytes each.
        if len(data.get("keywords") or "") > 100:
            report.add("LISTING", ERROR, "keywords are longer than 100 characters", where, "metadata-limits")
        if sells_subscriptions and not TERMS.search(data.get("description") or ""):
            report.add("TERMS-LINK", WARNING, "the description has no Terms of Use link; needed unless a custom "
                       "licence agreement is set", where, "missing-eula-link")
        if data.get("supportUrl"):
            pages.add(("support", data["supportUrl"]))
        check_screenshots(client, item, where, report)
    return pages


def check_screenshots(client, listing, where, report):
    reply = client.get("/v1/appStoreVersionLocalizations/%s/appScreenshotSets" % listing["id"],
                       include="appScreenshots", limit=50)
    names = {attributes(s).get("screenshotDisplayType", ""): s for s in rows(reply)}
    if not any(name.startswith("APP_IPHONE") for name in names):
        report.add("SCREENSHOTS", WARNING, "no iPhone screenshots; the primary language's set may be used instead",
                   where, "screenshot-sizes")
    for shot in (reply or {}).get("included") or []:
        state = (attributes(shot).get("assetDeliveryState") or {}).get("state")
        if shot.get("type") == "appScreenshots" and state != "COMPLETE":
            report.add("SCREENSHOTS", ERROR, "%s is in state %s" % (attributes(shot).get("fileName"), state), where,
                       "screenshots-asset-failed")


def check_review_details(client, version, report):
    data = attributes((client.get("/v1/appStoreVersions/%s/appStoreReviewDetail" % version["id"]) or {}).get("data"))
    if not all(data.get(k) for k in ("contactFirstName", "contactLastName", "contactPhone", "contactEmail")):
        report.add("REVIEW-CONTACT", ERROR, "the contact for App Review is incomplete", "", "review-information")
    notes = data.get("notes") or ""
    if not notes.strip():
        report.add("REVIEW-NOTES", WARNING, "the review notes are empty; describe what is new", "", "review-information")
    elif len(notes.encode()) >= 3990:
        report.add("REVIEW-NOTES", WARNING, "the notes use %d of 4000 bytes; check that the last line is still there"
                   % len(notes.encode()), "", "notes-truncated")
    if data.get("demoAccountRequired"):
        if not data.get("demoAccountName") or not data.get("demoAccountPassword"):
            report.add("DEMO-ACCOUNT", ERROR, "sign-in is required, but the user name or password is missing", "",
                       "demo-password-drift")
        else:
            report.add("DEMO-ACCOUNT", INFO, "a demo account is stored; sign in with exactly these details", "",
                       "demo-password-drift")
    else:
        report.add("DEMO-ACCOUNT", INFO, "no demo account is given; correct only if nothing needs a login", "",
                   "review-information")


def check_app_info(client, app, report):
    pages, infos = set(), rows(client.get("/v1/apps/%s/appInfos" % app["id"]))
    info = next((i for i in infos if attributes(i).get("state") != "READY_FOR_DISTRIBUTION"), infos[0] if infos else None)
    if not info:
        report.add("APP-INFO", WARNING, "no app information was returned")
        return pages
    for item in rows(client.get("/v1/appInfos/%s/appInfoLocalizations" % info["id"], limit=200)):
        data = attributes(item)
        if data.get("privacyPolicyUrl"):
            pages.add(("privacy", data["privacyPolicyUrl"]))
        else:
            report.add("PRIVACY-URL", ERROR, "the privacy policy URL is empty", data.get("locale", "?"),
                       "empty-privacy-url")
    rating = attributes((client.get("/v1/appInfos/%s/ageRatingDeclaration" % info["id"]) or {}).get("data"))
    empty = sorted(k for k, value in rating.items() if value is None and k not in OPTIONAL_AGE_FIELDS)
    if empty:
        report.add("AGE-RATING", ERROR, "unanswered age rating questions: %s" % ", ".join(empty), "", "age-rating")
    return pages


def check_price_and_countries(client, app, report):
    if not rows(client.get("/v1/appPriceSchedules/%s/manualPrices" % app["id"], limit=1)):
        report.add("PRICE", ERROR, "no price is set; free is also a price", "", "price-schedule-empty")
    if not (client.get("/v1/apps/%s/appAvailabilityV2" % app["id"]) or {}).get("data"):
        report.add("AVAILABILITY", ERROR, "no countries are chosen, so an approved app would not be on sale", "",
                   "no-availability-record")
    if not attributes(app).get("contentRightsDeclaration"):
        report.add("CONTENT-RIGHTS", ERROR, "the content rights question is not answered")


def check_open_submissions(client, app, rejected, report):
    for item in rows(client.get("/v1/reviewSubmissions", **{"filter[app]": app["id"], "limit": 50})):
        if attributes(item).get("state") != "UNRESOLVED_ISSUES":
            continue
        if rejected:
            report.add("OPEN-SUBMISSION", WARNING, "this version was rejected and its submission is open; decide "
                       "first whether a reply is enough", "", "stale-submission")
        else:
            report.add("OPEN-SUBMISSION", ERROR, "a rejected submission is still open and can block a new one", "",
                       "stale-submission")


def load_products(client, app):
    groups = client.get("/v1/apps/%s/subscriptionGroups" % app["id"], include="subscriptions", limit=50)
    subscriptions = [i for i in (groups or {}).get("included") or [] if i.get("type") == "subscriptions"]
    return subscriptions, rows(client.get("/v1/apps/%s/inAppPurchasesV2" % app["id"], limit=200))


def check_products(products, report):
    for item in products:
        data = attributes(item)
        state, name = data.get("state"), data.get("productId", "?")
        if state == "MISSING_METADATA":
            report.add("PRODUCT", ERROR, "has missing metadata; check the group's name and the review screenshot too",
                       name, "group-localization-missing")
        elif state in ("REJECTED", "DEVELOPER_ACTION_NEEDED"):
            report.add("PRODUCT", ERROR, "is in state %s" % state, name, "product-left-out")
        elif state == "READY_TO_SUBMIT":
            report.add("PRODUCT", WARNING, "is ready but not submitted; add it, or make sure that the paywall does "
                       "not need it", name, "product-left-out")


def fetch_page(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (store-check)"})
    with urllib.request.urlopen(request, timeout=20) as reply:
        return reply.read(2000000)


def check_pages(pages, report):
    for kind, url in sorted(pages):
        see = "support-url-fallback" if kind == "support" else "privacy-url-missing"
        parts = urllib.parse.urlsplit(url)
        if parts.scheme not in ("http", "https"):
            report.add("PAGE", ERROR, "the %s URL is not a web address" % kind, url, see)
            continue
        try:
            body = fetch_page(url)
        except urllib.error.HTTPError as error:
            level = ERROR if error.code in (404, 410) else WARNING
            report.add("PAGE", level, "the %s page answers %d" % (kind, error.code), url, see)
            continue
        except (OSError, ValueError) as error:
            report.add("PAGE", WARNING, "the %s page could not be opened: %s" % (kind, error), url, see)
            continue
        if parts.path.strip("/") or parts.query:
            try:
                home = fetch_page("%s://%s/" % parts[:2])
            except (OSError, ValueError):
                continue
            if body == home:
                report.add("PAGE", WARNING, "the %s page is identical to the home page; open it in a browser" % kind,
                           url, see)


def check_store(client, bundle_id, report, open_pages=True):
    # The filter also matches longer IDs that start the same way.
    apps = [a for a in rows(client.get("/v1/apps", **{"filter[bundleId]": bundle_id, "limit": 200}))
            if attributes(a).get("bundleId") == bundle_id]
    if not apps:
        raise CannotRun("no app with bundle ID %s is visible to this key" % bundle_id)
    app = apps[0]
    versions = rows(client.get("/v1/apps/%s/appStoreVersions" % app["id"], **{"filter[platform]": "IOS", "limit": 50}))
    if not versions:
        raise CannotRun("this app has no iOS version")

    def state(item):
        return attributes(item).get("appVersionState") or attributes(item).get("appStoreState")

    version = next((v for v in versions if state(v) in EDITABLE), None) or next(
        (v for v in versions if state(v) in IN_REVIEW), versions[0])
    report.add("VERSION", INFO, "checked version %s, state %s" % (attributes(version).get("versionString"),
                                                                  state(version)))
    if state(version) not in EDITABLE:
        report.add("VERSION", WARNING, "there is no version that you can edit now; create the next one first")
    products = guarded(report, "products", load_products, client, app) or ([], [])
    check_products(products[0] + products[1], report)
    pages = guarded(report, "listing", check_listing, client, version, len(versions) == 1, bool(products[0]),
                    report) or set()
    pages |= guarded(report, "app information", check_app_info, client, app, report) or set()
    guarded(report, "attached build", check_build, client, version, report)
    if state(version) in EDITABLE:
        guarded(report, "newest build", check_newest_build, client, app, version, report)
    guarded(report, "review details", check_review_details, client, version, report)
    guarded(report, "price and countries", check_price_and_countries, client, app, report)
    guarded(report, "open submissions", check_open_submissions, client, app,
            state(version) in ("REJECTED", "METADATA_REJECTED"), report)
    if open_pages:
        check_pages(pages, report)
    report.add("BY-HAND", INFO, "the API does not show App Privacy answers, agreements, trader status or the medical "
               "device declaration; check them on the website", "", "privacy-questionnaire")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only check of an App Store Connect record.")
    parser.add_argument("bundle_id", help="for example com.example.myapp")
    parser.add_argument("--no-pages", action="store_true", help="do not open the support and privacy pages")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--strict", action="store_true", help="exit 1 on warnings too")
    args = parser.parse_args(argv)
    report = Report()
    try:
        check_store(Client(make_token()), args.bundle_id, report, not args.no_pages)
    except CannotRun as error:
        print("store_check: %s" % error, file=sys.stderr)
        return 2
    print(json.dumps(report.sorted(), indent=2, ensure_ascii=False) if args.json else render(report))
    levels = {f["level"] for f in report.findings}
    return 1 if ERROR in levels or (args.strict and WARNING in levels) else 0


if __name__ == "__main__":
    sys.exit(main())
