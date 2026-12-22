# App Store Connect API notes

These calls worked in real releases between August and December 2026. The API changes, so compare
them with [Apple's documentation](https://developer.apple.com/documentation/appstoreconnectapi)
if a call fails. `GET` calls are safe. Ask the user before every `POST`, `PATCH` or `DELETE`.

`scripts/store_check.py <bundle id>` makes most of the read-only checks below for you.

## Token

```python
import os, time, jwt  # pip install "pyjwt[crypto]"

now = int(time.time())
token = jwt.encode(
    {"iss": os.environ["ASC_ISSUER_ID"], "iat": now - 60, "exp": now + 900, "aud": "appstoreconnect-v1"},
    open(os.environ["ASC_KEY_PATH"]).read(),
    algorithm="ES256",
    headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"},
)
```

- The 60-second offset avoids `401` errors when the local clock runs ahead.
- Keep the `.p8` key out of the repository, and never print it.
- In Node, sign with `dsaEncoding: "ieee-p1363"`.
- With `curl`, use `-g` when a URL contains `filter[...]`.

## Read-only checks before submitting

| Question | Call | Expect |
|---|---|---|
| Which build is attached? | `GET /v1/appStoreVersions/{version}/build` | the build you tested |
| What was uploaded last? | `GET /v1/builds?filter[app]={app}&sort=-uploadedDate&limit=3` | a lower number than your next build |
| Is an old submission open? | `GET /v1/reviewSubmissions?filter[app]={app}` | no `UNRESOLVED_ISSUES` |
| Is there a price? | `GET /v1/appPriceSchedules/{app}/manualPrices?include=appPricePoint` | at least one |
| Is it available anywhere? | `GET /v2/appAvailabilities/{app}` | data, not `404` |
| Which products exist? | `GET /v1/apps/{app}/inAppPurchasesV2` and `GET /v1/apps/{app}/subscriptionGroups?include=subscriptions` | every paywall product, none forgotten |

`/v1/apps/{app}/builds` is not sorted and can hide the newest build.

## Submit a version

1. `POST /v1/reviewSubmissions` with the app and platform. This creates a draft.
2. `POST /v1/reviewSubmissionItems` with the submission and `appStoreVersion`.
   A `409` lists every blocker in `errors[].meta.associatedErrors`.
3. Read the draft back and count its items.
4. After the user's clear yes: `PATCH /v1/reviewSubmissions/{id}` with `submitted: true`.

Steps 1 and 2 send nothing to Apple's reviewers. To undo step 2, use
`DELETE /v1/reviewSubmissionItems/{id}`.

### An app's first purchases

In October 2026, one app sent its first purchases through the API alone by adding more items to the same draft:

| Product | Read | Item relationship |
|---|---|---|
| In-app purchase | `GET /v2/inAppPurchases/{id}/versions` | `inAppPurchaseVersion` |
| Subscription | `GET /v1/subscriptions/{id}/versions` | `subscriptionVersion` |
| Subscription group | `GET /v1/subscriptionGroups/{id}/versions` | `subscriptionGroupVersion` |

A month later, another app still needed "Add for Review" on the product's web page. If the API refuses, use the website.

## Cancel a submission

`PATCH /v1/reviewSubmissions/{id}` with `canceled: true`, then poll until the state is
`COMPLETE`. Until then, new items fail with `ITEM_PART_OF_ANOTHER_SUBMISSION`.
Purchases and in-app events must be added again.

## What needed the website

- Reading a rejection message (Resolution Center)
- Creating the app record
- Answering App Privacy
- Agreements, tax and banking
- The expedited review form
- Resubmitting after a rejection, in one case where the API answered `409`

## Traps

- Review notes over 4,000 characters were cut without an error. Read them back.
- New languages do not inherit the privacy policy URL.
- `uploaded: true` on a screenshot does not mean that it was processed. Wait for `COMPLETE`.
- Screenshot sets cannot be added while a version is in review.
- For availability, read `contentStatuses`; `available` stays true even when the EU trader status hides the app.
