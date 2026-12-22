# After approval

Approved does not mean visible or working. Apple sends no message for most of these.

### `no-availability-record` The approved app was not on sale anywhere

**Outcome:** After release · **When:** 2026-09

- **Seen:** The version was approved, but App Store Connect showed "Removed from App Store".
- **Cause:** The availability record had never been created, so the app was on sale in no territory.
- **Fix:** Choose the territories in App Store Connect or create the record through the API.
- **Check:** `GET /v2/appAvailabilities/{appId}` must return data, not `404`.

### `eu-trader-status` The app was missing from all 27 EU countries

**Outcome:** After release · **When:** 2026-08

- **Seen:** App Store Connect listed the EU as available, but the app could not be found there.
- **Cause:** The account's trader status under the EU Digital Services Act was not verified.
- **Fix:** The account holder completes the verification in App Store Connect. It takes time.
- **Check:** Open the store page for an EU country. In the API, read `contentStatuses`; the `available` field does not show this.

### `push-entitlement-missing` Push notifications never worked

**Outcome:** After release · **When:** 2026-07

- **Seen:** No released build could receive push notifications.
- **Cause:** `aps-environment` had been removed to get a clean archive.
- **Fix:** Restore the entitlement and release an update.
- **Check:** Print the entitlements of the exported app and expect `production`. Then send a real push to a TestFlight build.

### `minimum-ios-too-new` Almost nobody could install the app

**Outcome:** After release · **When:** 2026-08

- **Seen:** The app went live requiring the newest iOS version.
- **Cause:** The deployment target kept the default from a new Xcode project.
- **Fix:** Lower the target and release an update.
- **Check:** Read `MinimumOSVersion` in the built `Info.plist` and compare it with your audience.

### `backend-removed` The released app called a server that was gone

**Outcome:** After release · **When:** 2026-10

- **Seen:** Sign-in, account deletion, reporting and the privacy page all failed in a live app.
- **Cause:** The hosting project had been deleted. The address was built into the app.
- **Fix:** Restore the server, or release an update before switching the old one off.
- **Check:** Once a week, request the health address and privacy page of every live app.

### `platform-subdomain` The app's server was blocked in some countries

**Outcome:** After release · **When:** 2026-09

- **Seen:** Sign-in and updates failed silently for users in mainland China.
- **Cause:** The app used the free subdomain of a hosting platform, which could not be reached there.
- **Fix:** Use your own domain for every address in the app.
- **Check:** Search the code for hosting-platform domains. Your own domain also lets you move servers without an app update.

### `live-description-locked` A false sentence could not be removed

**Outcome:** After release · **When:** 2026-08

- **Seen:** The description of the live version could not be edited.
- **Cause:** On a live version, only the promotional text can change.
- **Fix:** Create the next version, correct the text there and release it.
- **Check:** Read every sentence of the description before submitting, not after.

### `internal-group-external` The "internal" test group was public

**Outcome:** After release · **When:** 2026-09

- **Seen:** A TestFlight group named "Internal Testers" was an external group with a public link.
- **Cause:** The name did not match the group type.
- **Recommended fix:** Switch the public link off, or create a real internal group.
- **Check:** Look at the group's type and public link, not its name.
