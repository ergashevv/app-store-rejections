# Contributing

## Share a case

Open an issue with the rejection form, or add the case to a file in
`skills/app-store-rejections/references/cases/`. Every case must have happened to a real app.

Before you post, remove app names, account details, email addresses, passwords, keys and the reviewer's messages in full.
Summarize what Apple said and give the guideline number.

Use this format:

```markdown
### `short-id` One-line summary

**Outcome:** Rejected · **Guideline:** 2.1 · **When:** 2026-07

- **Seen:** What Apple or App Store Connect reported.
- **Cause:** What was wrong. Say so if you are guessing.
- **Fix:** What solved it. Write "Recommended fix" if it has not been confirmed.
- **Check:** How to catch it before submitting.
```

The outcome is one of `Rejected`, `Upload refused`, `Submission blocked`, `After release` or `Caught early`.

## Change a requirement

`references/requirements.md` holds Apple's own rules. Every entry needs a link to a page on
developer.apple.com, a status and a way to check it. Do not add rules from blogs or from memory.

`python3 tools/check_apple.py` shows which Apple pages changed since the last comparison. It also
runs every week and opens an issue. After you have read the changes and updated the text, run it
with `--accept` and change the date in `requirements.md` and `CHECKED` in `preflight.py`.

## Change the script

- Standard library only, Python 3.9 or later.
- It must stay read-only. `preflight.py` may use the network only with `--online`, and `store_check.py` may send only GET requests.
- Add two tests for each check: one that triggers it and one that does not.
- Use `error` only when the build itself proves the problem. Use `warning` for anything that needs a person to look.

## Run the checks

```bash
python3 -m unittest discover -s tests
python3 tools/validate.py
```
