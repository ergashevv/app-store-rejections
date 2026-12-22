# Privacy and accounts (Guidelines 5.1.1 to 5.1.4)

### `purpose-string-key-name` A permission prompt showed its own key name

**Outcome:** Rejected · **Guideline:** 5.1.1 · **When:** 2026-11

- **Seen:** An automated check rejected the build because the text of `NSCameraUsageDescription` was "NSCameraUsageDescription".
- **Cause:** `Info.plist` had proper sentences. `InfoPlist.xcstrings` had 12 translations but no entry for English, the source language. Xcode therefore wrote the key as its own value, and that file overrides `Info.plist`.
- **Fix:** Add the source language. Name the button or screen and give one example.
- **Check:** Inspect the archive, not the source:

  ```bash
  for f in MyApp.app/*.lproj/InfoPlist.strings; do echo "$f"; plutil -p "$f"; done
  ```

  `scripts/preflight.py` reports this on the build that Apple rejected and passes the corrected one.

### `custom-tracking-prompt` An honest consent card was read as a tracking prompt

**Outcome:** Rejected · **Guideline:** 5.1.2(i) · **When:** 2026-11

- **Seen:** Apple said that the app used its own prompt instead of App Tracking Transparency.
- **Cause:** An onboarding card asked users to share anonymous usage statistics. The app did no tracking, but the card looked like a tracking request.
- **Fix:** Remove the card. Keep statistics off by default, with a switch in Settings. The corrected build had not been reviewed at the time of writing.
- **Check:** Look for any card, page or sheet that asks about analytics, tracking or data sharing. Use Apple's prompt if you track, and a Settings switch if you do not.

### `no-account-deletion` The submitted build could not delete an account

**Outcome:** Rejected · **Guideline:** 5.1.1(v) · **When:** 2026-07

- **Seen:** The app was rejected although deletion already existed in the code.
- **Cause:** Deletion was added after the build had been made. It was also behind a sign-in that the reviewer had no account for.
- **Fix:** Submit a build that contains it, with a demo account that can reach it.
- **Check:** Find the button in the attached build. After deleting a test account, confirm that its data is gone from every server and linked service.

### `apple-token-not-revoked` Deleting an account left Sign in with Apple connected

**Outcome:** Caught early · **Guideline:** 5.1.1(v) · **When:** 2026-10

- **Seen:** An audit found several apps that deleted the user's record but never revoked the Apple token.
- **Cause:** The authorization code was not saved at sign-in, so there was nothing to revoke later.
- **Recommended fix:** Exchange the code for a refresh token on your server. When the account is deleted, call `https://appleid.apple.com/auth/revoke`.
- **Check:** Delete a test account, then confirm that the app is gone from the list of apps using Sign in with Apple in the device settings.

### `login-wall` The whole app was behind a sign-in screen

**Outcome:** Caught early · **Guideline:** 5.1.1(v) · **When:** 2026-08 and 2026-09

- **Seen:** Several apps required an account before showing content that did not need one.
- **Cause:** An account was useful for sync, so it was made mandatory for everything. In one app, a "guest mode" change locked the app again.
- **Fix:** Let people use the core without an account, and ask for one only for features that need it.
- **Check:** Install fresh and do not sign in. Look for empty screens too: "no content here" reads as an unfinished app when the real reason is "sign in to see this".

### `privacy-story-drift` The privacy texts no longer matched the code

**Outcome:** After release · **Guideline:** 5.1.1(i), 2.3 · **When:** 2026-09 and 2026-10

- **Seen:** Live apps claimed "no analytics" or "nothing leaves this phone" while sending data to a server.
- **Cause:** The policy, the App Privacy answers, the manifest and the in-app text were each written once. The code kept changing.
- **Fix:** Correct all four together. The description of a live version cannot be edited, so fixing it there needs a new version.
- **Check:** List every server address in the code and compare it with all four texts in one sitting.

### `privacy-url-missing` The privacy policy link led nowhere

**Outcome:** Caught early · **Guideline:** 5.1.1(i) · **When:** 2026-08 and 2026-09

- **Seen:** One paywall linked to a page that had never been published. Another app had no link at all, although its checklist said it did.
- **Cause:** The item was ticked without being tested.
- **Fix:** Publish the page and link it in the app and in App Store Connect.
- **Check:** Open the link from inside the installed build.

### `health-data-off-device` Health data was copied to iCloud and a server

**Outcome:** Caught early · **Guideline:** 5.1.3 · **When:** 2026-08

- **Seen:** Sleep data from HealthKit was included in the app's sync file.
- **Cause:** The app synced its whole state, including fields that came from HealthKit.
- **Fix:** Remove HealthKit data before anything leaves the device.
- **Check:** Save one real sync payload and look for health fields. Apple does not allow personal health information in iCloud.

### `birth-year-of-children` The app collected data from children without need

**Outcome:** Caught early · **Guideline:** 5.1.4, 2.3 · **When:** 2026-09

- **Seen:** A learning app rated 4+ sent seven personal fields to its server and accepted birth years of 12-year-olds. None of it was declared.
- **Cause:** Profile fields were added for display only.
- **Recommended fix:** Stop collecting what the app does not need, and declare the rest.
- **Check:** For each profile field, name the feature that needs it. If there is none, remove the field.
