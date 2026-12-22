# Completeness and metadata (Guidelines 1.2, 2.1, 2.3, 2.5)

### `demo-password-drift` The reviewer could not sign in with the demo account

**Outcome:** Rejected · **Guideline:** 2.1(a) · **When:** 2026-07

- **Seen:** App Review reported that it could not access the app.
- **Cause:** The password in App Store Connect no longer matched the one on the server. The two are stored separately, and nothing compared them.
- **Fix:** Reset the server password, clear any lockout and prove a real sign-in. Resubmitted without a new build and approved the next day.
- **Check:** Before every submission, copy the user name and password out of App Store Connect and sign in with exactly those.

### `demo-account-empty` The demo account had nothing in it

**Outcome:** Rejected · **Guideline:** 2.1(a) · **When:** 2026-07

- **Seen:** Same rejection as `demo-password-drift`. Apple also could not verify the moderation tools, because the account showed no comments to report.
- **Cause:** The feature existed, but the demo account had no data to use it on.
- **Fix:** Add real sample content that exercises the feature.
- **Check:** On a clean install, follow your own review notes and confirm that each feature has something to act on. Deleting an app does not clear the Keychain, so on a simulator also run `xcrun simctl keychain <device> reset`.

### `demo-account-deleted` The review notes led the reviewer to delete the demo account

**Outcome:** Caught early · **Guideline:** 2.1(a) · **When:** 2026-10

- **Seen:** The demo login was still in App Store Connect, but the account no longer existed on the server.
- **Cause:** Not proven. The likely cause is that earlier notes told the reviewer to test "Delete account" while signed in to that account.
- **Fix:** Recreate the account. Ask the reviewer to test deletion with a new account.
- **Check:** Look the demo account up on the production server before each submission: it exists, it is enabled and it has data.

### `beta-review-info` External TestFlight review had no way to sign in

**Outcome:** Rejected · **Guideline:** 2.1(a) · **When:** 2026-09

- **Seen:** A beta build was rejected. Its red mark appeared next to an App Store submission that was still waiting, so it looked as if the release had failed.
- **Cause:** Beta App Review Information is separate from the App Store review information, and it was empty.
- **Fix:** Fill in the beta review information, or offer a demo mode.
- **Check:** Before external testing, fill in TestFlight › Test Information. When you see a red mark, open the submission and read which item it belongs to.

### `paywall-unreachable` Subscriptions were registered but could not be found in the app

**Outcome:** Rejected · **Guideline:** 2.1 · **When:** 2026-07

- **Seen:** The reviewer saw subscription products and asked where to buy them.
- **Cause:** The paywall was switched off with a feature flag, but the products were still ready for review.
- **Fix:** Remove the paywall and its products from that release. The other option is to make the paywall reachable.
- **Check:** List the app's products in App Store Connect. Each one needs a short tap path in the review notes, or it must not be part of the submission.

### `stale-review-notes` The review notes described an older build

**Outcome:** Caught early · **Guideline:** 2.1(a) · **When:** 2026-09

- **Seen:** The live notes had a wrong access code, a button name that no longer existed and a false claim about offline use.
- **Cause:** The notes were copied forward from version to version.
- **Fix:** Rewrite the notes from the build being submitted.
- **Check:** Give the notes to someone who has not seen the app and watch them follow each step.

### `notes-truncated` The last line of the review notes disappeared

**Outcome:** Caught early · **Guideline:** 2.3.1(a) · **When:** 2026-10

- **Seen:** Notes saved through the API were cut at 4,000 characters, with no error. Apple gives the limit as 4,000 bytes, so accented or non-Latin text may reach it sooner.
- **Cause:** Each release added a "new in this build" section and removed nothing.
- **Fix:** Replace that section each time.
- **Check:** Read the stored notes back after saving and compare the last line.

### `stale-screenshots` Screenshots showed a design the build no longer had

**Outcome:** Caught early · **Guideline:** 2.3 · **When:** 2026-08

- **Seen:** A new tab bar landed while the version was waiting for review, so its screenshots were wrong. The developer withdrew the version and captured 49 screenshots again.
- **Cause:** Screenshots and builds were produced at different times.
- **Fix:** Delete the old set and capture from the build being submitted.
- **Check:** Compare each screenshot with the archive. In translated sets, check the language of the app itself as well as the caption: another app showed its English interface under Chinese and Portuguese captions for weeks.

### `listing-oversells` The store page promised things the app did not do

**Outcome:** Caught early · **Guideline:** 2.3.1 · **When:** 2026-09

- **Seen:** One listing sold a subscription after all purchase code had been removed. Two promised "no account needed" in front of a sign-in wall. One promised offline use that did not work.
- **Cause:** The app changed. The description, website, privacy policy and help text did not.
- **Fix:** Rewrite every public text from the build.
- **Check:** List each factual claim on the store page, website and help screens, then test it. Avoid exact content counts, which go out of date.

### `support-url-fallback` The support link opened the home page

**Outcome:** Caught early · **Guideline:** 2.1 · **When:** 2026-08

- **Seen:** The support URL answered with status 200 but showed the landing page.
- **Cause:** The website served its home page for every unknown path.
- **Fix:** Publish a real support page.
- **Check:** Look for text that exists only on that page. A 200 status proves nothing.

### `ipad-only-defects` Problems appeared only on an iPad

**Outcome:** Caught early · **Guideline:** 2.1 · **When:** 2026-09

- **Seen:** A name field could not be focused, and three other defects appeared. iPhone testing had missed all four.
- **Cause:** The app was never tried on an iPad.
- **Fix:** Correct the layout and hit areas, then test on an iPad.
- **Check:** Test on an iPad even for an iPhone-only app: App Review has used one for an iPhone-only build. Phone links may do nothing there, so offer a fallback such as copying the number.

### `microphone-crash` The microphone button crashed the released app

**Outcome:** After release · **Guideline:** 2.1 · **When:** 2026-08

- **Seen:** Tapping the microphone crashed the app on real devices.
- **Cause:** Audio playback was still active, and the input format was used without checking that it was valid. The simulator did not show it.
- **Fix:** Stop playback, set up the audio session with real error handling, and check the channel count and sample rate before recording. Our records do not show a later test on a real device.
- **Check:** Try every hardware feature on a real device through TestFlight.

### `held-out-framework` An unfinished feature was still linked into the app

**Outcome:** Rejected · **Guideline:** 2.1, then 2.5.1 · **When:** 2026-09

- **Seen:** Apple asked whether the app used Screen Time. An explanation in the notes did not help, and the next review rejected it.
- **Cause:** The settings row was hidden, but the Screen Time frameworks were still linked.
- **Fix:** Remove the code from the app target, so that the frameworks are gone from the binary.
- **Check:** Run `otool -L` on the built executable, list `PlugIns/` and print the entitlements. Since October 2026, Guideline 2.5.19 covers dormant features and names account termination.

### `receipt-gated-unlock` A test switch shipped inside the App Store build

**Outcome:** After release · **Guideline:** 2.5.19, 3.1.1 · **When:** 2026-10

- **Seen:** An audit found that seven taps on the version row could reveal an "Unlock Pro" switch. The app was taken off sale the same day.
- **Cause:** The switch was guarded by a receipt check at run time, so it was compiled into every build.
- **Recommended fix:** Put test paths inside `#if DEBUG`, around both the gesture and the function it calls. An early `return` is not enough.
- **Check:** Search Release code for multi-tap gestures, `sandboxReceipt` and launch arguments. App Review must see the same behaviour as users.

### `ugc-without-moderation` Other people's posts had no report or block option

**Outcome:** Caught early · **Guideline:** 1.2 · **When:** 2026-07

- **Seen:** User posts appeared on the first screen with no way to report or block. Review had stalled for a week, and the team suspected this was why.
- **Cause:** Moderation was planned for later.
- **Fix:** Add filtering, reporting, blocking and contact details.
- **Check:** Test blocking everywhere, including search and after a restart. Both had bugs in the first version.
