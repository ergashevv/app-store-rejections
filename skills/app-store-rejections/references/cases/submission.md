# Submission errors in App Store Connect

The build is uploaded, but the version cannot be sent, or the wrong thing is sent.
When the API answers `409`, read `errors[].meta.associatedErrors`. The top-level
message often names the wrong object.

### `wrong-build-attached` The version still pointed at an older build

**Outcome:** After release · **Error:** none · **When:** 2026-07 and 2026-09

- **Seen:** One app was approved and released three builds behind the intended one. Another was about to resubmit the exact build that Apple had rejected.
- **Cause:** Uploading a newer build does not attach it to the version.
- **Fix:** Attach the right build, then read it back.
- **Check:** `GET /v1/appStoreVersions/{id}/build` just before submitting.

### `stale-submission` An old rejected submission blocked the new one

**Outcome:** Submission blocked · **Error:** `UNRESOLVED_ISSUES` · **When:** 2026-09

- **Seen:** The new version could not be added to a submission.
- **Cause:** The rejected submission was still open.
- **Fix:** Cancel it and wait until its state is `COMPLETE`. Cancelling is not instant. In-app purchases and events may need to be added again.
- **Check:** List the app's review submissions after every rejection.

### `price-schedule-empty` The app had no price

**Outcome:** Submission blocked · **Error:** `STATE_ERROR.APP_PRICING_REQUIRED` · **When:** 2026-09

- **Seen:** Submission failed because pricing was missing. In another app a price schedule existed, but it contained no price.
- **Cause:** Uploading a build does not create a price, not even for a free app.
- **Fix:** Set the price. Free is also a price.
- **Check:** Read the schedule's `manualPrices` and expect at least one.

### `privacy-questionnaire` App Privacy had not been answered

**Outcome:** Submission blocked · **Error:** `STATE_ERROR.APP_DATA_USAGES_REQUIRED` · **When:** 2026-08

- **Seen:** A fully scripted submission failed at the last step.
- **Cause:** The API key could not read or write the privacy answers.
- **Fix:** Fill them in on the App Store Connect website.
- **Check:** Do this early, and review the answers whenever the app's data use changes.

### `empty-privacy-url` New languages had no privacy policy URL

**Outcome:** Submission blocked · **Error:** `STATE_ERROR.ENTITY_STATE_INVALID` · **When:** 2026-08

- **Seen:** The version could not enter review, and the main error blamed the version itself.
- **Cause:** Languages added through the API do not copy the URL from existing ones. The real reason was in `associatedErrors`.
- **Fix:** Fill in the URL for every language.
- **Check:** Read every localization back and look for empty fields.

### `required-asset-missing` The copyright and watch screenshot were missing

**Outcome:** Submission blocked · **Error:** validation message · **When:** 2026-07

- **Seen:** The first submission was refused for two unrelated missing items.
- **Cause:** The copyright field was empty. The app also contained a watch app, which requires its own screenshot.
- **Fix:** Add both.
- **Check:** Derive the screenshot list from the binary: iPhone, iPad and watch. Validate days before the planned release.

### `group-localization-missing` Subscriptions stayed in "Missing Metadata"

**Outcome:** Submission blocked · **Error:** `MISSING_METADATA` · **When:** 2026-07 and 2026-08

- **Seen:** Two subscriptions could not be submitted for three weeks, although each looked complete.
- **Cause:** The subscription group had no localized name, and the review screenshots were missing.
- **Fix:** Fill in the group's localizations and add the screenshots.
- **Check:** Inspect the group as well as each subscription.

### `first-subscription` The first purchase was refused by the API

**Outcome:** Submission blocked · **Error:** `FIRST_SUBSCRIPTION_MUST_BE_SUBMITTED_ON_VERSION` · **When:** 2026-10

- **Seen:** The old submission endpoint refused an app's first subscription.
- **Cause:** An app's first products must go to review together with an app version.
- **Fix:** Use "Add for Review" on the product page, so that it joins the same draft as the version, then submit once. A route that uses only the API is in [`asc-api.md`](../asc-api.md).
- **Check:** Before submitting, read the draft and count its items.

### `update-review-data` "Update Review" did not resubmit the app

**Outcome:** Submission blocked · **Error:** none · **When:** 2026-07

- **Seen:** After a metadata rejection, the changes were saved, but nothing was sent.
- **Cause:** Updating the review data and resubmitting are two separate steps.
- **Fix:** Resubmit explicitly.
- **Check:** Confirm that the state changed to Waiting for Review.

### `screenshots-asset-failed` Uploaded screenshots never finished processing

**Outcome:** Submission blocked · **Error:** `ASSET_FAILED` · **When:** 2026-10

- **Seen:** Seven of eight PNG files failed, and uploading the same files again did not help.
- **Cause:** Not found.
- **Fix:** Save the failed files again as high-quality JPEG, delete the failed entries and upload the new files.
- **Check:** Wait until every screenshot reports `COMPLETE`. A finished upload is not enough.

### `api-401-clock` Every API call suddenly returned 401

**Outcome:** Submission blocked · **Error:** `401 NOT_AUTHORIZED` · **When:** 2026-10

- **Seen:** A valid key stopped working, while Apple's command-line tools still accepted it.
- **Cause:** The computer's clock ran slightly ahead, so the token was issued "in the future".
- **Fix:** Set `iat` 60 seconds in the past and keep the lifetime below 20 minutes.
- **Check:** If `notarytool history` accepts the key, look at the clock before you replace the key.
