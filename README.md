# App Store Rejections

**Check your iOS app against Apple's current rules and real rejections, before Apple does.**

[![Checks](https://github.com/ergashevv/app-store-rejections/actions/workflows/check.yml/badge.svg)](https://github.com/ergashevv/app-store-rejections/actions/workflows/check.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

This is an agent skill with two small read-only scripts. They look at the `.xcarchive` or `.ipa` that
Apple will receive and at your App Store Connect record. Your coding agent uses them, checks the
rest with you and explains a rejection.

It is built on two sources:

- <!-- rules -->30<!-- /rules --> requirements from Apple, each with its date and a link to Apple's page
- <!-- total -->63<!-- /total --> cases from real iOS projects, <!-- rejected -->12<!-- /rejected --> of which ended in a rejection by App Review

```text
$ python3 preflight.py MyApp.xcarchive

ERRORS (2)
  [PURPOSE-STRING] NSCameraUsageDescription shows its own key name instead of a sentence (this file overrides Info.plist for that language)
      at   en.lproj/InfoPlist.strings
      see  purpose-string-key-name in references/cases/privacy-and-accounts.md
  ...
```

That is the script's output for a build that Apple really rejected. Its `Info.plist` was correct, and a
review of the source had passed it. The script passes the corrected build.

## Coming deadlines

Compared with Apple's pages on December 23, 2026.

| When | What |
|---|---|
| January 12, 2027 | Two new age rating declarations for every app |
| Early 2027 | Medical device status for existing health and medical apps |
| April 2027 | iOS 27 SDK, iOS 15 as the lowest target, and iPhone Duo screenshots |

With the iOS 27 SDK, a UIKit app that does not use scenes closes at launch. The script finds that in the build.

## Install

**Claude Code**

```text
/plugin marketplace add ergashevv/app-store-rejections
/plugin install app-store-rejections@app-store-rejections
```

**Other agents that support skills**

```bash
npx skills add ergashevv/app-store-rejections
```

Then ask in your own words:

- "Is my app ready for the App Store?"
- "Apple rejected us under 5.1.1(v). Here is the message."
- "What do we have to change before April 2027?"
- "We are adding an AI chat. What will Apple want?"

## Use the scripts alone

You need Python 3.9 or later. Checks of the executable and the signature also need macOS with Xcode.

```bash
git clone https://github.com/ergashevv/app-store-rejections
cd ~/code/MyApp
python3 ~/app-store-rejections/skills/app-store-rejections/scripts/preflight.py
```

Without a path, it checks the project in the current folder and its newest build.

| Option | Meaning |
|---|---|
| `path` | A project folder, or a built `.xcarchive`, `.ipa` or `.app` |
| `--online` | Ask the App Store which version is on sale. This sends your bundle ID to Apple |
| `--screenshots` | A folder of screenshots to check |
| `--app`, `--source` | Give the build and the project separately |
| `--live-version`, `--last-build` | Compare with a version and build number that you type |
| `--json`, `--strict` | Machine-readable output, or fail on warnings too |

The exit code is `0` for no errors, `1` for errors and `2` if the check could not run, so it also works in CI.

**Check the App Store Connect record**

```bash
export ASC_KEY_ID=... ASC_ISSUER_ID=... ASC_KEY_PATH=~/keys/AuthKey.p8
python3 store_check.py com.example.myapp
```

It sends only GET requests and never prints your key or the demo password.

## What the scripts check

| Built app | Source | App Store Connect |
|---|---|---|
| SDK, lowest iOS version and the next deadline | Sign-in without deletion or token revocation | The attached build and newer builds |
| Launch screen and scene life cycle | Data sent to third-party AI services | Unanswered age rating questions |
| Permission texts, in every language | Payment links outside In-App Purchase | Empty or too long texts |
| Privacy manifests, required reasons and listed SDKs | Purchases without a restore action | Products that are incomplete or not submitted |
| Versions, orientations and extensions | Hidden gestures and test unlocks in Release | Price, countries and open submissions |
| Development signing in an `.ipa` | The old private relay domain | Support and privacy pages |

`preflight.py` works for any iOS app. For Flutter and React Native projects it also reads Dart,
JavaScript and TypeScript, but with fewer checks than for Swift and Objective-C.
Source checks are pattern matches. Treat their warnings as questions, not verdicts.

## Read it yourself

**Apple's rules**

- [Requirements with dates and sources](skills/app-store-rejections/references/requirements.md)
- [Rules by kind of app](skills/app-store-rejections/references/by-app-type.md): subscriptions, user content, AI, kids, health, finance and more
- [After a rejection](skills/app-store-rejections/references/review-process.md): reply, resubmit or appeal, with templates
- [Pre-submission checklist](skills/app-store-rejections/references/checklist.md)

**Real cases**

Each case says what was seen, what caused it, what to do and how to check it.

| Topic | Guidelines or errors |
|---|---|
| [Completeness and metadata](skills/app-store-rejections/references/cases/completeness-and-metadata.md) | 1.2, 2.1, 2.3, 2.5 |
| [Purchases](skills/app-store-rejections/references/cases/purchases.md) | 3.1.1, 3.1.2 |
| [Design, login and spam](skills/app-store-rejections/references/cases/design-and-spam.md) | 4, 4.2.6, 4.3, 4.8 |
| [Privacy and accounts](skills/app-store-rejections/references/cases/privacy-and-accounts.md) | 5.1.1 to 5.1.4 |
| [Upload errors](skills/app-store-rejections/references/cases/upload.md) | ITMS-90062, ITMS-90474, ITMS-91053, 90186 |
| [Submission errors](skills/app-store-rejections/references/cases/submission.md) | `STATE_ERROR`, `409`, `ASSET_FAILED` |
| [After approval](skills/app-store-rejections/references/cases/after-release.md) | Missing from the store, broken push |

There is also a page of [App Store Connect API notes](skills/app-store-rejections/references/asc-api.md).

## Limits

- A clean result does not mean that Apple will approve the app.
- No script can judge your design, your demo account or the spam rule. The checklist covers those.
- The cases come from one group of small apps, so they do not show how common each problem is.
- App names and identifying details have been removed. Where a cause is our guess, the case says so.
- Rules change. A weekly job compares Apple's pages with the last reviewed state and opens an issue here. [Apple's current text](https://developer.apple.com/app-store/review/guidelines/) always wins.

The scripts never upload, submit or change anything.

## Contribute

A rejection that is not listed here is the most useful thing you can share.
[Report one](https://github.com/ergashevv/app-store-rejections/issues/new?template=rejection.yml) or read [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE). This project is not affiliated with Apple.
