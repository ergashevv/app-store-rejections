# Apple's requirements

**Compared with Apple's pages on 2026-12-23.** These rules come from Apple, not from our own
rejections. If the date above is more than 30 days old, open Apple's
[upcoming requirements](https://developer.apple.com/news/upcoming-requirements/) and
[news](https://developer.apple.com/news/) before you rely on a deadline.

## Deadlines

| When | What | Details |
|---|---|---|
| In force since 2026-04-28 | Build with the iOS 26 SDK or later | `sdk-minimum` |
| In force since September 2026 | Answer the social media questions in the age rating | `age-rating` |
| In force since 2026-09-09 | Target iOS 13 or later | `ios-minimum` |
| In force since 2026-10-16 | New guidelines 2.3.14 and 2.5.19, stricter 1.2 | `guidelines-october-2026` |
| **2027-01-12** | Declare Shared Location and Dating and Relationships for every app | `age-rating` |
| Early 2027 | Declare the medical device status for existing health and medical apps | `medical-device` |
| Early 2027 | No On-Demand Resources in apps that have never used them | `on-demand-resources` |
| **April 2027** | Build with the iOS 27 SDK and target iOS 15 or later | `sdk-april-2027` |
| **April 2027** | Add iPhone Duo screenshots | `duo-screenshots` |

## The build

### `sdk-minimum` Build with a current SDK

**Status:** In force since 2026-04-28 · **Source:** [Upcoming requirements](https://developer.apple.com/news/upcoming-requirements/)

- **Rule:** Uploads must be built with Xcode 26 or later and the iOS 26 SDK or later.
- **Check:** `DTSDKName` in the built `Info.plist`. Check your CI machine as well as your own Mac.

### `sdk-april-2027` The next SDK step

**Status:** From April 2027 · **Source:** [Submitting apps](https://developer.apple.com/app-store/submitting/)

- **Rule:** Uploads must use the iOS 27 SDK or later and target iOS 15 or later. Apple has not named the day.
- **Check:** Move early, because this SDK also brings `launch-screen`, `scene-lifecycle` and `full-screen-key`.

### `ios-minimum` Lowest supported iOS version

**Status:** In force since 2026-09-09 · **Source:** [Upcoming requirements](https://developer.apple.com/news/upcoming-requirements/)

- **Rule:** iOS and iPadOS apps must target iOS 13 or later.
- **Check:** `MinimumOSVersion` in the built `Info.plist`.

### `beta-xcode` Do not submit from a beta Xcode

**Status:** In force · **Source:** [App Store Connect release notes](https://developer.apple.com/help/app-store-connect/release-notes/)

- **Rule:** Apple opens App Store uploads for release and release candidate versions. Beta SDKs are accepted for TestFlight only.
- **Check:** `DTXcodeBuild` usually ends in a lowercase letter for a beta.

### `launch-screen` A launch screen is mandatory

**Status:** In force for apps built with the iOS 27 SDK · **Source:** [TN3208](https://developer.apple.com/documentation/technotes/tn3208-preparing-your-apps-launch-screen-to-meet-app-store-requirements)

- **Rule:** `Info.plist` needs `UILaunchScreen`, `UILaunchScreens`, `UILaunchStoryboardName` or `UILaunchStoryboards`. Without one, the upload fails with ITMS-90870.
- **Check:** Look for the key in the built app. An empty `UILaunchScreen` dictionary is enough.

### `scene-lifecycle` UIKit apps must use scenes

**Status:** In force for apps built with the iOS 27 SDK · **Source:** [TN3187](https://developer.apple.com/documentation/technotes/tn3187-migrating-to-the-uikit-scene-based-life-cycle)

- **Rule:** In the release after iOS 26, apps built with the latest SDK do not launch unless they adopt the scene life cycle. Multiple windows stay optional. We tested two small apps on iOS 27.2: the one without scenes closed at launch, and the same app with scenes ran.
- **Check:** Look for `UISceneConfigurations` in `Info.plist` or `application(_:configurationForConnecting:options:)` in the app delegate. Apps that use the SwiftUI `App` type already comply. Then launch the build on iOS 27.

### `full-screen-key` UIRequiresFullScreen no longer stops resizing

**Status:** In force for apps built with the iOS 27 SDK · **Source:** [TN3192](https://developer.apple.com/documentation/technotes/tn3192-migrating-your-app-from-the-deprecated-uirequiresfullscreen-key)

- **Rule:** The system may resize the app on iPhone and iPad even with this key.
- **Check:** Remove the key, support all orientations and test in a resized window.

### `design-compatibility-key` The old design cannot be kept

**Status:** In force for apps built with the iOS 27 SDK · **Source:** [UIDesignRequiresCompatibility](https://developer.apple.com/documentation/bundleresources/information-property-list/uidesignrequirescompatibility)

- **Rule:** The system ignores `UIDesignRequiresCompatibility`.
- **Check:** Look at every screen in the new design before you change the SDK, then take new screenshots.

### `resizable-layout` Layouts must not assume a device

**Status:** Recommended by Apple · **Source:** [Prepare for iPhone Duo](https://developer.apple.com/iphone-duo/prepare/)

- **Rule:** Apps built with the iOS 27 SDK are resized on iPhone Duo. Fixed sizes, orientation checks and iPhone-or-iPad checks can break the layout.
- **Check:** Search for `UIScreen.main.bounds`, `UIDevice.current.orientation` and `userInterfaceIdiom`. Test on the iPhone Duo simulator, open and closed.

### `on-demand-resources` On-Demand Resources are ending

**Status:** From early 2027 · **Source:** [App Store Connect release notes](https://developer.apple.com/help/app-store-connect/release-notes/)

- **Rule:** App Store Connect will refuse them in new apps and in apps that have never used them.
- **Check:** Move to Background Assets.

### `build-size` Size limits

**Status:** In force · **Source:** [Maximum build file sizes](https://developer.apple.com/help/app-store-connect/reference/app-uploads/maximum-build-file-sizes)

- **Rule:** An iOS app may be 4 GB uncompressed, with 500 MB of executable code. A watchOS app may be 75 MB.
- **Check:** The script checks the total size of the iOS app.

### `background-modes` Background modes need a real use

**Status:** In force · **Source:** [Guideline 2.5.4](https://developer.apple.com/app-store/review/guidelines/#software-requirements)

- **Rule:** Use a background service only for its intended purpose, such as audio playback or location.
- **Check:** For each value in `UIBackgroundModes`, name the feature and explain it in the review notes.

### `insecure-http` Open network security needs a reason

**Status:** In force · **Source:** [NSAllowsArbitraryLoads](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity/nsallowsarbitraryloads)

- **Rule:** You must justify `NSAllowsArbitraryLoads` during review.
- **Check:** Remove it, or allow only the domains that need it.

## Privacy

### `privacy-manifest-invalid` The manifest must be valid

**Status:** In force since 2024-11-12 · **Source:** [TN3181](https://developer.apple.com/documentation/technotes/tn3181-debugging-invalid-privacy-manifest)

- **Rule:** Wrong keys, types, reasons or tracking domains cause ITMS-91056. This includes manifests from SDKs.
- **Check:** The script checks every manifest in the app against the rules in TN3181 for tracking and required-reason APIs.

### `required-reason-api` Some APIs need a declared reason

**Status:** In force since 2024-05-01 · **Source:** [Required reason API](https://developer.apple.com/documentation/bundleresources/describing-use-of-required-reason-api)

- **Rule:** Declare a reason for user defaults, file timestamps, system boot time, disk space and active keyboards.
- **Check:** The usual reason for an app's own `UserDefaults` is `CA92.1`, and for an App Group `1C8F.1`. Choose the one that is true for your app.

### `sdk-manifest` Listed SDKs must bring a manifest

**Status:** In force · **Source:** [Third-party SDK requirements](https://developer.apple.com/support/third-party-SDK-requirements/)

- **Rule:** This applies to new apps, and to updates that add a listed SDK. Binary SDKs on the list also need a signature.
- **Check:** Update the SDK. The script checks embedded frameworks by name.

### `purpose-string-languages` Permission texts in every language

**Status:** In force · **Source:** [App Review Help, 5.1.1(ii)](https://developer.apple.com/help/app-review/guideline-reference/5-1-1-purpose-strings)

- **Rule:** An app with several languages must translate its purpose strings. Each one names the feature and gives an example. You are responsible for permissions that an SDK requests.
- **Check:** Switch the device to each language and trigger each prompt. The script finds missing translations, but you must read whether each text gives an example.

### `tracking-permission` Tracking needs Apple's prompt

**Status:** In force · **Source:** [User privacy and data use](https://developer.apple.com/app-store/user-privacy-and-data-use/)

- **Rule:** Ask through App Tracking Transparency before tracking. From iOS 27.2, the EU has an alternative version of the prompt, but the rule about when to ask is the same.
- **Check:** `NSUserTrackingUsageDescription` exists, and no tracking request leaves the app before the answer.

### `third-party-ai` Sending data to an AI service

**Status:** In force since 2025-11-13 · **Source:** [Guideline 5.1.2(i)](https://developer.apple.com/app-store/review/guidelines/#data-use-and-sharing)

- **Rule:** Say clearly where personal data goes, including to third-party AI, and get explicit permission first.
- **Check:** Before the first request, the app names the provider and the data and asks. The privacy policy and App Privacy answers say the same. Keep the API key on your server.

### `relay-domain` New private email domain

**Status:** From late 2026 · **Source:** [Apple news, 2026-08-24](https://developer.apple.com/news/?id=1ptvdtcm)

- **Rule:** New Sign in with Apple addresses end in `private.icloud.com`. Old `privaterelay.appleid.com` addresses keep working.
- **Check:** Accept both in the app, on the server and in your email service.

## The App Store Connect record

### `age-rating` The age rating has new questions

**Status:** Deadline 2027-01-12 · **Source:** [Apple news, 2026-11-02](https://developer.apple.com/news/?id=yxkh08us) and [social media questions](https://developer.apple.com/news/?id=tlur8uvi)

- **Rule:** Every app must declare Shared Location and Dating and Relationships by 2027-01-12. The declarations are also needed for each update. Dating and Relationships means at least 18+. In Brazil, Shared Location means A16. Social media questions have been required since September 2026.
- **Check:** `store_check.py` lists unanswered questions.

### `metadata-limits` Required fields and lengths

**Status:** In force · **Source:** [Platform version information](https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information)

- **Rule:** Name: 2 to 30 characters. Keywords: 100 bytes. What's New: 4,000 characters. Review notes: 4,000 bytes. Description, keywords and support URL are required, and so is What's New for an update. The support page must show real contact details.
- **Check:** Live listings we checked hold up to 100 keyword characters in Chinese, Korean and Russian, far more than 100 bytes. The script therefore counts characters. Do not put other apps' names in the keywords.

### `review-information` What App Review needs

**Status:** In force · **Source:** [Provide information for a complete review](https://developer.apple.com/help/app-review/before-submitting-for-review/complete-review)

- **Rule:** Describe the app's purpose and audience, what changed, the devices and iOS versions you tested, the external services it uses and any regional differences. Give a working demo account for each account type.
- **Check:** With auto-renewing subscriptions, add a demo account whose subscription has expired. If sign-in sends a code, put a code in the notes. If the app needs hardware, attach a video of it working with a real device.

### `screenshot-sizes` Screenshot rules

**Status:** In force · **Source:** [Screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications)

- **Rule:** Upload 1 to 10 images per device size, as PNG or JPEG without transparency. An iPhone app needs an iPhone set, and an app that runs on iPad needs a 13-inch iPad set. For each device, more than half must show the app in use ([2.3.3](https://developer.apple.com/help/app-review/guideline-reference/2-3-3-screenshots)).
- **Check:** `preflight.py --screenshots <folder>`

### `duo-screenshots` iPhone Duo screenshots

**Status:** From April 2027 · **Source:** [Apple news, 2026-10-05](https://developer.apple.com/news/?id=kkphp5qo)

- **Rule:** Sizes are 1398 × 2034 for the outer display and 2007 × 2853 for the inner one, in either orientation. The news says that any submitted app will need them. The specification page says any app that uses the iOS 27.1 SDK or later.
- **Check:** Plan for them now. They also add a badge to the product page.

### `medical-device` Medical device status

**Status:** In force for new apps, early 2027 for existing ones · **Source:** [Declare the status](https://developer.apple.com/help/app-store-connect/manage-app-information/declare-regulated-medical-device-status)

- **Rule:** It applies in the EEA, UK and US to apps in Health & Fitness or Medical, and to apps that declare frequent medical information. Without it, updates will be blocked.
- **Check:** App Store Connect › App Compliance. If the app is not a medical device, choose No.

## Purchases

### `external-purchase` Links to other ways to pay

**Status:** In force · **Source:** [Guideline 3.1.1(a)](https://developer.apple.com/app-store/review/guidelines/#in-app-purchase)

- **Rule:** Digital goods use In-App Purchase. Links to other payment methods are allowed on the US storefront, and in some regions with an entitlement. Physical goods and services used outside the app must use another method, such as Apple Pay (3.1.3(e)).
- **Check:** List every payment link, what it sells and in which storefronts it appears.

### `restore-purchases` Purchases can be restored

**Status:** In force · **Source:** [Guideline 3.1.1](https://developer.apple.com/app-store/review/guidelines/#in-app-purchase)

- **Rule:** Offer a way to restore any purchase that can be restored.
- **Check:** Delete the app, install it again and restore.

### `products-in-review` Purchases must work in the sandbox

**Status:** In force · **Source:** [Configure In-App Purchases for review](https://developer.apple.com/help/app-review/before-submitting-for-review/configure-in-app-purchases)

- **Rule:** App Review buys in the sandbox. Products do not need earlier approval to work there, but the Paid Apps Agreement must be in effect.
- **Check:** Buy each product with a sandbox account. Mention any limits by country or device in the notes.

## Guidelines

### `guidelines-october-2026` What changed in the last year

**Status:** In force since 2026-10-16 · **Source:** [Apple news, 2026-10-16](https://developer.apple.com/news/?id=92th7e5i)

- **Rule:** 2.5.19 bans hidden, dormant and undocumented features. 2.3.14 covers creative assets: no prices, discounts or claims that cannot be verified. 1.2 now covers AI-made intimate images and requires you to prevent and remove them. Since June, 4.3(b) names crowded categories, and since November 2025, 4.1(c) bans another developer's icon, brand or product name in yours.
- **Check:** Read the rules for your kind of app in [`by-app-type.md`](by-app-type.md).
