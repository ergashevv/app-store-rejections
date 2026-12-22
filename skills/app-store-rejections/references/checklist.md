# Pre-submission checklist

Work from top to bottom. An item passes only when you have performed it.
Names in `code` are IDs. Search `cases/` for a real example, or
[`requirements.md`](requirements.md) for Apple's rule and its source.

## 1. Before you archive

- [ ] The marketing version is greater than the version on sale. `itms-90062`
- [ ] The version is not already in review. `itms-90186`
- [ ] The build number is greater than every build in App Store Connect. `build-number-taken`
- [ ] The app and all its extensions share one version and build. `extension-version-frozen`
- [ ] If the app declares iPad, it declares all four iPad orientations. `itms-90474`
- [ ] No entitlement was removed just to make the archive succeed. `entitlement-deleted`
- [ ] Test switches are inside `#if DEBUG`, not behind a receipt, flag or launch argument. `receipt-gated-unlock`
- [ ] The SDK and the minimum iOS version meet the current rule and the next deadline. `sdk-april-2027`
- [ ] Unfinished features are absent from the binary, not hidden. `held-out-framework`

## 2. The built app

- [ ] `preflight.py` reports no errors.
- [ ] A build made with the iOS 27 SDK was launched on iOS 27. `scene-lifecycle`
- [ ] The layout works on iPhone Duo, open and closed, and in a resized window. `resizable-layout`
- [ ] Permission texts are translated for every language of the app. `purpose-string-languages`
- [ ] Every purpose string reads as a real sentence in every language. `purpose-string-key-name`
- [ ] The privacy manifest is present and matches the App Privacy answers. `itms-91053`
- [ ] Every expected extension is in the archive. `extension-missing`
- [ ] Every screen was seen in light and dark mode, on the smallest phone with large text, and on an iPad. `ipad-only-defects`
- [ ] Hardware features were tried on a real device. `microphone-crash`

## 3. Reviewer access

- [ ] You signed in with the exact user name and password stored in App Store Connect. `demo-password-drift`
- [ ] The demo account exists on the production server and holds enough data to show each feature. `demo-account-empty`
- [ ] The review notes do not ask the reviewer to delete that demo account. `demo-account-deleted`
- [ ] The notes give numbered steps and use the current button names. `stale-review-notes`
- [ ] The notes describe each new feature and stay within 4,000 bytes. `notes-truncated`
- [ ] The notes list external services, tested devices and regional differences. `review-information`
- [ ] With subscriptions, there is a second demo account whose subscription has expired. `review-information`
- [ ] The backend is live, and one real request succeeded for each main feature. `paid-feature-backend-gone`

## 4. Accounts and privacy

- [ ] The app is useful without an account, unless its core needs one. `login-wall`
- [ ] Sign-in never leaves the app for the browser. `sign-in-opens-browser`
- [ ] Third-party login comes with an equivalent private option. `only-third-party-login`
- [ ] Account deletion starts inside the app, is in the attached build, and removes server data. `no-account-deletion`
- [ ] Deletion also revokes the Sign in with Apple token. `apple-token-not-revoked`
- [ ] No home-made card or page asks for permission to share usage data. `custom-tracking-prompt`
- [ ] The privacy policy, App Privacy answers, manifest and code agree. `privacy-story-drift`
- [ ] The app asks before it sends personal data to a third-party AI service. `third-party-ai`
- [ ] The server accepts both private email domains of Sign in with Apple. `relay-domain`
- [ ] User content can be filtered and reported, and users can be blocked. `ugc-without-moderation`

## 5. Purchases

- [ ] Every product in the submission can be reached and bought in the build. `paywall-unreachable`
- [ ] Every product the paywall needs is in the submission. `product-left-out`
- [ ] The description links to the Terms of Use if the app has auto-renewing subscriptions. `missing-eula-link`
- [ ] Nothing digital unlocks through a typed code, link or QR code. `promo-code-unlock`
- [ ] The Paid Apps Agreement is active, and every product was bought in the sandbox. `products-in-review`
- [ ] Every payment link outside In-App Purchase is allowed where it appears. `external-purchase`
- [ ] The server really gives paying users what the paywall promises. `paid-limit-not-lifted`

## 6. Store page

- [ ] Screenshots come from the submitted build, in the right language. `stale-screenshots`
- [ ] The required screenshot sizes exist, and more than half show the app in use. `screenshot-sizes`
- [ ] The name, keywords and other fields are within the limits. `metadata-limits`
- [ ] The description, website and in-app help promise only what this build does. `listing-oversells`
- [ ] The support and privacy URLs show the right page, not a fallback. `support-url-fallback`
- [ ] Every localization has a privacy policy URL and a full set of screenshots. `empty-privacy-url`

## 7. The submission record

- [ ] The attached build is the one you tested. `wrong-build-attached`
- [ ] The price schedule contains a price. `price-schedule-empty`
- [ ] The app is available in at least one territory. `no-availability-record`
- [ ] App Privacy, copyright, content rights and export compliance are answered. `privacy-questionnaire`
- [ ] The new age rating questions are answered. `age-rating`
- [ ] A health or medical app has declared its medical device status. `medical-device`
- [ ] No old submission is still open. `stale-submission`

## 8. After approval

- [ ] The store page opens in the countries you target, including the EU. `eu-trader-status`
- [ ] The downloaded version and build are the ones you expected. `wrong-build-attached`
- [ ] Sign-in, purchase, restore, push and deletion work in the store build. `push-entitlement-missing`
