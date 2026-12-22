#!/usr/bin/env python3
"""Report changes on Apple's requirement pages since the last comparison.

    check_apple.py            show what changed; exit code 1 if anything did
    check_apple.py --accept   store the current state after you have updated the text
"""
import hashlib
import html
import json
import os
import re
import sys
import urllib.request

STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "apple_state.json")
PAGES = {
    "Review guidelines": "https://developer.apple.com/app-store/review/guidelines/",
    "Upcoming requirements": "https://developer.apple.com/news/upcoming-requirements/",
    "Submitting apps": "https://developer.apple.com/app-store/submitting/",
    "Third-party SDK list": "https://developer.apple.com/support/third-party-SDK-requirements/",
}
NEWS = "https://developer.apple.com/news/rss/news.rss"


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "app-store-rejections"})
    with urllib.request.urlopen(request, timeout=30) as reply:
        return reply.read().decode("utf-8", "replace")


def page_text(source):
    main = re.search(r"(?s)<main.*?</main>", source)
    text = re.sub(r"(?s)<(script|style).*?</\1>|<[^>]+>", " ", main.group(0) if main else source)
    return " ".join(html.unescape(text).split())


def current_state():
    pages = {}
    for name, url in PAGES.items():
        text = page_text(fetch(url))
        if len(text) < 1000:
            raise RuntimeError("%s: the page has almost no text; its format may have changed" % url)
        pages[name] = hashlib.sha256(text.encode()).hexdigest()
    news = {}
    for item in re.findall(r"(?s)<item>.*?</item>", fetch(NEWS)):
        title, link = (re.search(r"(?s)<%s>(.*?)</%s>" % (tag, tag), item) for tag in ("title", "link"))
        if title and link:
            news[link.group(1).strip()] = html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", title.group(1))).strip()
    if not news:
        raise RuntimeError("the news feed is empty; its format may have changed")
    return {"pages": pages, "news": news}


def differences(old, new):
    lines = ["- Changed page: [%s](%s)" % (name, PAGES[name]) for name, digest in new["pages"].items()
             if old["pages"].get(name) != digest]
    return lines + ["- News: [%s](%s)" % (title, link) for link, title in new["news"].items()
                    if link not in old["news"]]


def main():
    new = current_state()
    if "--accept" in sys.argv[1:]:
        with open(STATE, "w", encoding="utf-8") as handle:
            json.dump(new, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        print("Stored the current state.")
        return 0
    with open(STATE, encoding="utf-8") as handle:
        lines = differences(json.load(handle), new)
    print("\n".join(lines) if lines else "Nothing changed.")
    return 1 if lines else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError) as error:
        print("check_apple: %s" % error, file=sys.stderr)
        sys.exit(2)
