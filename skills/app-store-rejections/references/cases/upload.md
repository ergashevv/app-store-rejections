# Upload errors

These stop a build before a reviewer sees it.

### `itms-90062` The version number was not raised

**Outcome:** Upload refused · **Error:** ITMS-90062 · **When:** 2026-07

- **Seen:** "This bundle is invalid" for an update.
- **Cause:** Only the build number was raised. The marketing version still equalled the one on sale. Several earlier test builds could not be used for the update either.
- **Fix:** Raise `MARKETING_VERSION` in every target and archive again. It cannot be changed after upload.
- **Check:** `preflight.py --app <build> --live-version <version on sale>`

### `itms-90186` The version was closed to new builds

**Outcome:** Upload refused · **Error:** 90186, Invalid Pre-Release Train · **When:** 2026-09

- **Seen:** A corrected build could not be uploaded for a version waiting for review.
- **Cause:** Apple accepts no new builds for a version in that state.
- **Fix:** Use the next version number, or withdraw the version and lose its place in the queue.
- **Check:** Read the version's state in App Store Connect before archiving.

### `itms-90474` iPad orientations were missing

**Outcome:** Upload refused · **Error:** ITMS-90474 · **When:** 2026-10

- **Seen:** "Invalid bundle. No orientations were specified." The archive and export had given no warning.
- **Cause:** The app declared iPad support but not the orientations that iPad multitasking requires. In another app, a target setting had silently switched iPad support on.
- **Fix:** Declare all four iPad orientations, or make the app iPhone-only.
- **Check:** Read `UIDeviceFamily` and `UISupportedInterfaceOrientations~ipad` in the built `Info.plist`. The script does this.

### `itms-91053` The privacy manifest was missing

**Outcome:** Caught early · **Error:** ITMS-91053 · **When:** 2026-08 and 2026-09

- **Seen:** Audits found apps and widgets that used `UserDefaults` without a `PrivacyInfo.xcprivacy` file.
- **Cause:** `UserDefaults` is one of the APIs for which Apple requires a declared reason.
- **Fix:** Add the manifest to every target that uses such an API, with the right reason code.
- **Check:** Look for the file inside the archive. Compare its data types with your App Privacy answers.

### `build-number-taken` The build number had already been used

**Outcome:** Upload refused · **Error:** duplicate build number · **When:** 2026-08

- **Seen:** A finished archive had to be made again with a new number.
- **Cause:** The number came from the project file, but App Store Connect already had that build.
- **Fix:** Use the highest uploaded number plus one.
- **Check:** Ask App Store Connect just before archiving. Sort by upload date, because the per-app build list is not sorted.

### `extension-version-frozen` The widget kept its first version number

**Outcome:** After release · **Error:** version mismatch warning · **When:** 2026-08

- **Seen:** An upload warning appeared for seventeen builds.
- **Cause:** The widget's `Info.plist` held fixed numbers instead of `$(MARKETING_VERSION)` and `$(CURRENT_PROJECT_VERSION)`. Project generators can write such fixed values.
- **Fix:** Use the build settings in every target.
- **Check:** Read the versions from the built app and each extension. The script compares them.

### `extension-missing` The share extension vanished from three builds

**Outcome:** After release · **Error:** none · **When:** 2026-07

- **Seen:** Three TestFlight builds had no share extension, and nothing reported it.
- **Cause:** Regenerating the project had dropped the target.
- **Fix:** Add the extension back to the project definition.
- **Check:** List `PlugIns/` in every archive and compare it with what you expect.

### `entitlement-deleted` A capability was removed to make the archive succeed

**Outcome:** After release · **Error:** provisioning failure · **When:** 2026-07

- **Seen:** The archive succeeded, but the share extension could no longer pass data to the app on real devices. The simulator still worked.
- **Cause:** The App Group was deleted instead of fixing the provisioning profile.
- **Recommended fix:** Restore the capability and correct the profile.
- **Check:** Compare `codesign -d --entitlements - MyApp.app` with what the code needs, then test on a device.

### `bundle-id-locked` The bundle ID could not be changed

**Outcome:** Submission blocked · **Error:** none · **When:** 2026-08

- **Seen:** The app was renamed, but its bundle ID had to stay. In another project the chosen ID already belonged to someone else, and every service had to be set up again.
- **Cause:** App Store Connect locks the bundle ID after the first uploaded build.
- **Fix:** Keep the old ID; users do not see it.
- **Check:** Register the ID on the first day and settle it before the first upload.

### `altool-says-finished` The upload tool reported success after a refusal

**Outcome:** Upload refused · **Error:** hidden by the log text · **When:** 2026-08

- **Seen:** `altool` printed "upload finished", although the server had refused the build.
- **Cause:** The script read the log text and ignored the exit code.
- **Fix:** Read the real error and upload again.
- **Check:** Test `$?` after the upload, then confirm that the build appears in App Store Connect.

### `export-compliance` Each upload waited for an encryption answer

**Outcome:** Caught early · **Error:** missing compliance · **When:** 2026-08

- **Seen:** `ITSAppUsesNonExemptEncryption` was missing before the first TestFlight upload.
- **Cause:** The key is not in a new project.
- **Fix:** Set the key to the truthful value for your app.
- **Check:** Look for it in the built `Info.plist`.
