# Purchases and subscriptions (Guidelines 3.1.1, 3.1.2)

See also [`paywall-unreachable`](completeness-and-metadata.md), the most direct purchase rejection in this collection.

### `missing-eula-link` The description had no Terms of Use link

**Outcome:** Rejected · **Guideline:** 3.1.2 · **When:** 2026-07

- **Seen:** An automated message rejected the build, and its subscriptions showed "Rejected".
- **Cause:** The paywall had the terms, but the App Store metadata did not.
- **Fix:** Add a working link to the description. Apple's standard licence agreement is enough. The app was approved the next day.
- **Check:** For auto-renewing subscriptions, confirm that Terms of Use and privacy policy links work in the app and in the metadata.

### `product-left-out` One purchase option was missing from the live paywall

**Outcome:** After release · **Guideline:** 2.1(b) · **When:** 2026-08

- **Seen:** The paywall showed two plans instead of three.
- **Cause:** The lifetime purchase was never added to the submission. The purchase SDK silently left out the unapproved product.
- **Fix:** Submit the missing product with the next version.
- **Check:** Compare the products on the paywall with the items in the submission, one by one.

### `promo-code-unlock` A typed code unlocked paid features

**Outcome:** Caught early · **Guideline:** 3.1.1 · **When:** 2026-10

- **Seen:** An audit found promo codes and invite links that granted paid access from the developer's own server.
- **Cause:** Gifts and referrals were built as a separate unlocking system.
- **Recommended fix:** Use App Store offer codes or StoreKit promotional offers.
- **Check:** Search for every place that grants a paid entitlement. Each one must begin with an App Store transaction.

### `paid-limit-not-lifted` Subscribers had the same limits as free users

**Outcome:** After release · **Guideline:** 2.3.1 · **When:** 2026-10

- **Seen:** The paywall promised unlimited use, but the server applied one limit to everyone.
- **Cause:** The paywall and the server were built separately, and nobody tested a paid account past the free limit.
- **Fix:** Make the server honour the promise, or change the promise.
- **Check:** Before each release, use a paid account beyond every free limit.

### `paid-feature-backend-gone` A paid feature called a server that no longer existed

**Outcome:** After release · **Guideline:** 2.1 · **When:** 2026-10

- **Seen:** Import and scanning failed for everyone, while the subscription still advertised them.
- **Cause:** The AI service behind them had been deleted. The backend hid the error, so nobody was alerted.
- **Fix:** Remove or restore the feature, and update the paywall to match.
- **Check:** Before each release, send one real request through every paid feature. Before you cancel a cloud service, list the apps that use it.
