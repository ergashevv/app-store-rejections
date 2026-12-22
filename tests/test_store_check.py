import base64
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "app-store-rejections", "scripts"))
import store_check  # noqa: E402


def item(name, **attributes):
    return {"id": name, "type": name, "attributes": attributes}


def ready():
    """The replies for an app that is ready to submit."""
    return {
        "/v1/apps": {"data": [item("beta", bundleId="com.example.demo.beta"),
                              item("app", bundleId="com.example.demo", contentRightsDeclaration="NO")]},
        "/v1/apps/app/appStoreVersions": {"data": [item("v2", versionString="1.1", appVersionState="PREPARE_FOR_SUBMISSION"),
                                                   item("v1", versionString="1.0", appVersionState="READY_FOR_DISTRIBUTION")]},
        "/v1/apps/app/subscriptionGroups": {"data": [], "included": [
            {"id": "s", "type": "subscriptions", "attributes": {"productId": "pro", "state": "APPROVED"}}]},
        "/v1/appStoreVersions/v2/build": {"data": item("b2", version="2", processingState="VALID", expired=False,
                                                       usesNonExemptEncryption=False)},
        "/v1/builds": {"data": [item("b2", version="2")]},
        "/v1/appStoreVersions/v2/appStoreVersionLocalizations": {"data": [item(
            "l", locale="ko", description="Terms: https://example.com/terms", keywords="\uac00" * 100, whatsNew="New",
            supportUrl="https://example.com/help")]},
        "/v1/appStoreVersionLocalizations/l/appScreenshotSets": {
            "data": [item("set", screenshotDisplayType="APP_IPHONE_67")],
            "included": [{"id": "x", "type": "appScreenshots",
                          "attributes": {"fileName": "a.png", "assetDeliveryState": {"state": "COMPLETE"}}}]},
        "/v1/appStoreVersions/v2/appStoreReviewDetail": {"data": item(
            "r", contactFirstName="A", contactLastName="B", contactPhone="1", contactEmail="e", notes="New: search",
            demoAccountRequired=True, demoAccountName="demo", demoAccountPassword="S3CRET")},
        "/v1/apps/app/appInfos": {"data": [item("i", state="PREPARE_FOR_SUBMISSION")]},
        "/v1/appInfos/i/appInfoLocalizations": {"data": [item("il", locale="ko", privacyPolicyUrl="https://example.com/p")]},
        "/v1/appInfos/i/ageRatingDeclaration": {"data": item("a", sharedLocation=False, kidsAgeBand=None)},
        "/v1/appPriceSchedules/app/manualPrices": {"data": [item("p")]},
        "/v1/apps/app/appAvailabilityV2": {"data": item("av")},
    }


class FakeClient:
    def __init__(self, replies):
        self.replies = replies

    def get(self, path, **params):
        reply = self.replies.get(path)
        if isinstance(reply, Exception):
            raise reply
        return reply


class StoreTests(unittest.TestCase):
    def findings(self, replies):
        report = store_check.Report()
        store_check.check_store(FakeClient(replies), "com.example.demo", report, open_pages=False)
        return report.findings

    def problems(self, replies):
        return {f["check"] for f in self.findings(replies) if f["level"] != "info"}

    def test_ready_app_has_no_problems(self):
        self.assertEqual(self.problems(ready()), set())

    def test_each_problem_is_found(self):
        def attributes(path, **changes):
            def change(replies):
                data = replies[path]["data"]
                (data[0] if isinstance(data, list) else data)["attributes"].update(changes)
            return change

        def drop(path):
            return lambda replies: replies.pop(path)

        listing = "/v1/appStoreVersions/v2/appStoreVersionLocalizations"
        review = "/v1/appStoreVersions/v2/appStoreReviewDetail"
        cases = [
            ("BUILD", drop("/v1/appStoreVersions/v2/build")),
            ("BUILD", lambda r: r.update({"/v1/builds": {"data": [item("b3", version="3")]}})),
            ("EXPORT-COMPLIANCE", attributes("/v1/appStoreVersions/v2/build", usesNonExemptEncryption=None)),
            ("LISTING", attributes(listing, keywords="a" * 101)),
            ("LISTING", attributes(listing, whatsNew="")),
            ("TERMS-LINK", attributes(listing, description="A good app")),
            ("SCREENSHOTS", drop("/v1/appStoreVersionLocalizations/l/appScreenshotSets")),
            ("REVIEW-CONTACT", attributes(review, contactPhone=None)),
            ("REVIEW-NOTES", attributes(review, notes="\uac00" * 1333)),
            ("DEMO-ACCOUNT", attributes(review, demoAccountPassword="")),
            ("PRIVACY-URL", attributes("/v1/appInfos/i/appInfoLocalizations", privacyPolicyUrl=None)),
            ("AGE-RATING", attributes("/v1/appInfos/i/ageRatingDeclaration", sharedLocation=None)),
            ("PRICE", drop("/v1/appPriceSchedules/app/manualPrices")),
            ("AVAILABILITY", drop("/v1/apps/app/appAvailabilityV2")),
            ("PRODUCT", lambda r: r.update({"/v1/apps/app/inAppPurchasesV2": {
                "data": [item("x", productId="coins", state="MISSING_METADATA")]}})),
            ("OPEN-SUBMISSION", lambda r: r.update({"/v1/reviewSubmissions": {
                "data": [item("o", state="UNRESOLVED_ISSUES")]}})),
        ]
        for check, change in cases:
            with self.subTest(check=check):
                replies = ready()
                change(replies)
                self.assertEqual(self.problems(replies), {check})

    def test_a_refused_request_does_not_stop_the_other_checks(self):
        replies = ready()
        replies["/v1/apps/app/appInfos"] = store_check.CannotRun("403")
        replies.pop("/v1/appPriceSchedules/app/manualPrices")
        self.assertEqual(self.problems(replies), {"NOT-CHECKED", "PRICE"})

    def test_the_demo_password_is_never_shown(self):
        self.assertNotIn("S3CRET", str(self.findings(ready())))

    def test_unknown_app(self):
        with self.assertRaises(store_check.CannotRun):
            self.findings({})

    def test_pages(self):
        pages = {"https://example.com/": b"home", "https://example.com/help": b"home", "https://example.com/p": b"policy"}
        report = store_check.Report()
        with mock.patch.object(store_check, "fetch_page", side_effect=pages.__getitem__):
            store_check.check_pages({("support", "https://example.com/help"), ("privacy", "https://example.com/p")}, report)
        self.assertEqual([f["where"] for f in report.findings], ["https://example.com/help"])

    def test_token(self):
        with tempfile.TemporaryDirectory() as folder:
            key = os.path.join(folder, "key.p8")
            subprocess.run(["openssl", "ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", key], check=True,
                           stderr=subprocess.DEVNULL)
            env = {"ASC_KEY_ID": "K", "ASC_ISSUER_ID": "I", "ASC_KEY_PATH": key}
            with mock.patch.dict(os.environ, env):
                for _ in range(5):
                    signature = store_check.make_token().split(".")[2]
                    self.assertEqual(len(base64.urlsafe_b64decode(signature + "==")), 64)

    def test_short_numbers_in_a_signature_are_padded(self):
        self.assertEqual(store_check.raw_signature(bytes([0x30, 7, 2, 1, 5, 2, 2, 0, 0x81])),
                         b"\0" * 31 + b"\x05" + b"\0" * 31 + b"\x81")


if __name__ == "__main__":
    unittest.main()
