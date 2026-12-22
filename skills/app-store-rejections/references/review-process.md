# After a rejection

Based on Apple's [App Review Help](https://developer.apple.com/help/app-review/), read on 2026-12-23.

## Choose the right next step

| Situation | Do this |
|---|---|
| Apple only asks for information | **Reply** in App Store Connect. Do not resubmit |
| Only metadata, a demo account or the server was wrong | Fix it, then **reply**. No new build is needed |
| The message says "Bug Fix Submissions: The issues we've identified below are eligible to be resolved on your next update" | **Reply** and ask for approval now. Fix the issues in the next update. They cannot be postponed twice |
| The build is wrong | Fix every issue, upload a new build and **resubmit** |
| Some items were accepted and others rejected | Remove the rejected items and resubmit |
| You do not understand the reason | **Reply** with one specific question, or ask there for a call. Calls usually take 3 to 5 business days |
| You believe that the app follows the rules | Reply first. If that fails, **appeal once** and answer every guideline in the message |
| A critical bug or a dated event | Submit first, then ask for an **expedited review**. Give the reason in the notes |
| You are unsure before submitting | Book a 30-minute [App Review appointment](https://developer.apple.com/help/app-review/before-submitting-for-review/app-review-appointment) |

**Resubmitting has a cost.** It starts a new review, App Review can no longer answer the earlier message,
and an open appeal is closed.

## How long it takes

Apple aims to review at least 50% of submissions within 24 hours and 90% within 48 hours. New
developers, apps that need documents and complex apps can take longer. Do not cancel and
resubmit only because the review feels slow.

## Reply templates

Send only what is true and tested. Fill in every bracket. Show the text to the user before sending it.

**The problem is fixed without a new build**

> Thank you for the review. The issue under Guideline [number] was caused by [cause]. We have
> corrected [what], and no new build is needed. To check it: 1. [step] 2. [step] 3. [result].
> We tested this on [device, iOS version] on [date].

**A new build fixes it**

> Thank you for the review. In build [number] we changed [what] to resolve Guideline [number].
> To see the change: 1. [step] 2. [step] 3. [result].

**The feature was missed**

> The feature is in the submitted build. To find it: 1. [step] 2. [step]. It needs [account, data or
> permission], which is already set up in the demo account. A screen recording is attached.

**We need a clearer reason**

> We want to resolve this correctly. Could you tell us which screen or text led to the finding under
> Guideline [number]? We reviewed [what] and found [facts].

**Appeal**

> Our app was rejected under Guideline [number]. The guideline requires [requirement]. The app
> meets it because [facts that Apple can check]. Steps: [steps].

## If a live app is removed

- For less serious problems, Apple may give 14 days for a corrected update. Serious ones can lead to immediate removal.
- An app that has had no update for three years and almost no downloads gets 90 days.
- An app that crashes at launch is removed at once.
