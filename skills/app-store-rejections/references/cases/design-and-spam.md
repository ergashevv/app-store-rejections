# Design, login and spam (Guidelines 4, 4.2.6, 4.3, 4.8)

### `sign-in-opens-browser` Sign-in sent the reviewer to Safari

**Outcome:** Rejected · **Guideline:** 4 · **When:** 2026-09

- **Seen:** On an iPad, a messenger sign-in opened the default browser, and the app stayed stuck waiting.
- **Cause:** The button used an `https://` link. The messenger was not installed, so iOS opened Safari.
- **Fix:** Use the messenger's own URL scheme, show the button only when that app is installed, and open help pages in `SFSafariViewController`.
- **Check:** Search for `UIApplication.shared.open` with a web address. Test on a device without the third-party app.

### `only-third-party-login` The only login was a third-party service

**Outcome:** Caught early · **Guideline:** 4.8 · **When:** 2026-08

- **Seen:** An audit found a messenger login with no alternative.
- **Cause:** The rule was not checked when the login was chosen.
- **Fix:** Add an equivalent option that limits data to name and email and can keep the email private. Sign in with Apple qualifies.
- **Check:** Look at the first sign-in screen. If a third-party login is there, an equivalent option must be there too, unless a 4.8 exemption applies.

### `spam-concept` Two new apps were rejected as too similar to others

**Outcome:** Rejected · **Guideline:** 4.3(a) · **When:** 2026-10 and 2026-11

- **Seen:** Apple said that the app shared a similar binary, metadata or concept with other apps. The message warned about longer reviews and possible removal from the developer program.
- **Cause:** Apple did not name the exact reason. Both apps were in crowded categories, and several new apps had been submitted from the same account within weeks.
- **Fix:** For one app, a single factual reply explained the problem it solves, its audience, what differs and that it was written from scratch. No new build was sent. Eleven days later Apple thanked the developer and moved on to a different issue. It never wrote that 4.3 was resolved.
- **Check:** Before you build, search the store for the same idea and count recent launches. Be able to say in one sentence what the leading apps lack. Do not resubmit a 4.3 rejection with cosmetic changes, and do not move the app to another account to avoid it.

### `spam-generated` An app was rejected as spam and as template-made

**Outcome:** Rejected · **Guideline:** 4.3(a), 4.3(b), 4.2.6 · **When:** 2026-10

- **Seen:** Apple questioned whether the app differed from others and whether it came from a template or generation service. It asked for significant changes or for answers about the audience, market gap, shared code and ownership.
- **Cause:** Not stated beyond those guidelines. At first the team wrongly blamed another feature, because nobody had saved Apple's message.
- **Fix:** Open at the time of writing. Answer with facts that Apple can verify, or change the app substantially.
- **Check:** Save the full rejection text on the day it arrives. Submit a client's app from the client's own account.
