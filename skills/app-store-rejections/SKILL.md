---
name: app-store-rejections
description: Check an iOS app against Apple's current, dated App Store requirements and real rejection cases, using read-only scripts that inspect the built .xcarchive or .ipa and the App Store Connect record. Also diagnoses App Review rejections and drafts replies. Use when preparing, archiving, uploading or submitting an iOS build; when App Review rejects an app; when the user mentions a guideline number (2.1, 2.3, 4.3, 4.8, 5.1.1, 5.1.2 ...), an ITMS error, a STATE_ERROR from App Store Connect, TestFlight, review notes, a demo account, screenshot sizes, SDK deadlines, age ratings or privacy labels; or when an approved app is missing from the store.
license: MIT
---

# App Store rejections

Find the problem that would get this app rejected, prove it with evidence, and
say how to fix it. There are two kinds of knowledge here, and you must not mix them up:

- **Requirements** in `references/requirements.md` are Apple's own rules, with dates and links.
- **Cases** in `references/cases/` happened to real apps and show how failures look in practice.

## Ground rules

- **Never submit, upload, cancel or withdraw anything without the user's clear
  yes for that action on that version.** Prepare, show, then ask.
- **Check the build that Apple will receive**, not only the source tree.
- **Report only what you verified.** Mark each item `pass`, `fail`, or
  `not checked`, with the evidence: a file and line, a command's output, or an
  API response. A filled-in field is not proof that it works.
- **Never help hide anything from App Review**, and never advise resubmitting
  from another account to get around a rejection.
- Never print passwords, private keys or tokens. Say that they exist and work.
- **Rules change.** `references/requirements.md` states the date it was compared with Apple. If that
  is more than 30 days ago, or a deadline there has passed, open the linked Apple page before you
  rely on it. Tell the user when you could not. Apple's current text always wins.

## Pick the task

| The user has | Do this |
|---|---|
| A build to submit, or "is my app ready?" | [Preflight](#preflight) |
| A question about a deadline or requirement | Read `references/requirements.md` |
| An idea or a new feature | Find its rows in `references/by-app-type.md` |
| A rejection message | [Diagnose a rejection](#diagnose-a-rejection) |
| An `ITMS-…` or upload error | Read `references/cases/upload.md` |
| A `STATE_ERROR…`, `409` or blocked Submit button | Read `references/cases/submission.md` |
| An approved app that is missing or broken | Read `references/cases/after-release.md` |
| Questions about App Store Connect API calls | Read `references/asc-api.md` |

## Preflight

`<skill>` is the folder of this file. Both scripts are read-only.

1. Ask whether Apple has rejected this app before, and look for saved messages in the project. An
   earlier reason comes first, whatever the script says. If a rejection is still open, read
   `references/review-process.md` too.
2. Run the check in the project folder. It finds the newest `.xcarchive` or `.ipa` by itself.

   ```bash
   python3 <skill>/scripts/preflight.py <project folder or build>
   ```

   Look at the build it chose. If it is old, or there is none, say that a new archive is needed for a
   full check and continue with the source. If the project has final store
   screenshots, add `--screenshots <folder>` for that folder only.
   Add `--online` to compare with the version on sale; it sends the bundle ID to Apple's public
   lookup service. Exit code 0 means no errors, 1 means errors, 2 means the check could not run.
3. If the user has an App Store Connect API key and agrees to use it, check the record too. This
   finds a wrong build, unanswered age rating questions, missing texts and forgotten products.

   ```bash
   python3 <skill>/scripts/store_check.py <bundle id>
   ```

   It reads `ASC_KEY_ID`, `ASC_ISSUER_ID` and `ASC_KEY_PATH` from the environment. Never ask the
   user to paste a private key into the chat.
4. For every finding, open the code or file and confirm it. The source checks are
   pattern matches, so expect some false positives. Drop the wrong ones and say why.
5. Read the entry that each `see` line names, in the file it names, before you propose a fix.
6. Find out what the app does, and check every matching row in `references/by-app-type.md`.
7. Go through `references/checklist.md` for everything that a script cannot see.
8. Compare the build with the source. Say so if there are newer or uncommitted changes.
9. Mention deadlines within the next six months that affect this app.
10. Report in the format below.

## Diagnose a rejection

1. Get Apple's exact message from the user. The App Store Connect API does not
   return it. Do not guess the reason from the code.
2. Note the guideline number, the build, the review device and any screenshot.
3. Open the case file for that number:

   | Guideline | File |
   |---|---|
   | Any number, for the rule itself | `references/by-app-type.md` and Apple's current text |
   | 1.2, 2.1, 2.3, 2.5 | `references/cases/completeness-and-metadata.md` |
   | 3.1.1, 3.1.2 | `references/cases/purchases.md` |
   | 4, 4.2.6, 4.3, 4.8 | `references/cases/design-and-spam.md` |
   | 5.1.1, 5.1.2, 5.1.3, 5.1.4 | `references/cases/privacy-and-accounts.md` |

4. Reproduce it on the rejected build, on a clean install, on the same kind of
   device. An iPhone-only app may be reviewed on an iPad.
5. Read `references/review-process.md` and choose the next step: a reply, a metadata fix, a new
   build or an appeal. Do not resubmit when a reply is enough.
6. Search for the same mistake elsewhere in the app before resubmitting.
7. Draft a short, factual reply from the templates there: what was wrong, what changed, and the exact
   steps to see it. Do not argue, and do not claim anything you did not verify.
8. For 4.3 (Spam), do not resubmit with cosmetic changes. Read the 4.3 cases first.

## Report format

```
Verdict: NOT READY | READY EXCEPT FOR UNCHECKED ITEMS | READY

Must fix
1. <problem> - Guideline <number>
   Evidence: <file:line, command output or API response>
   Fix: <specific change>
   Verify: <how to prove that it is fixed>

Should fix
...

Coming deadlines
- <date>: <what this app must change>

Not checked
- <item> - <what is needed to check it>
```

**Must fix** breaks a rule or would stop the review. **Should fix** is a risk that the user may accept.
Do not list the items that passed; give their number. Group similar items under "Not checked".
Use `READY` only when nothing is left under "Not checked". Never promise approval.
