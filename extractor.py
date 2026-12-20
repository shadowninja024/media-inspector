#!/usr/bin/env python3
"""
media-inspector: an educational tool that shows where a web page declares its
media files (video/audio sources, Open Graph tags, JSON-LD, raw URLs in scripts).

Only use it on pages you own, public-domain/test media, or content you have
permission to download. It respects robots.txt and never follows iframes.
"""
import argparse
import json
import re
import sys
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

UA = "media-inspector-edu/0.1 (learning project)"
MEDIA_RE = re.compile(
    r"""https?:\\?/\\?/[^\s"'<>]+?\.(?:mp4|webm|m3u8|mpd|mp3|ogg)(?:\?[^\s"'<>]*)?""",
    re.I,
)
META_KEYS = {
    "og:video", "og:video:url", "og:video:secure_url",
    "og:audio", "twitter:player:stream",
}


def allowed_by_robots(url: str) -> bool:
    parts = urlparse(url)
    rp = RobotFileParser()
    rp.set_url(f"{parts.scheme}://{parts.netloc}/robots.txt")
    try:
        rp.read()
    except Exception:
        return True  # robots.txt unreachable -> treat as no rules
    return rp.can_fetch(UA, url)


def fetch(url: str) -> str:
    r = requests.get(url, headers={"User-Agent": UA}, timeout=20)
    r.raise_for_status()
    return r.text


def extract(html: str, base_url: str):
    soup = BeautifulSoup(html, "html.parser")
    found = []

    def add(kind, link):
        if link:
            found.append({"found_in": kind, "url": urljoin(base_url, link.replace("\\/", "/"))})

    # 1. <video>, <audio>, <source> tags
    for tag in soup.find_all(["video", "audio", "source"]):
        add(f"<{tag.name}> src", tag.get("src"))

    # 2. Open Graph / Twitter meta tags
    for m in soup.find_all("meta"):
        key = m.get("property") or m.get("name")
        if key in META_KEYS:
            add(f"meta {key}", m.get("content"))

    # 3. JSON-LD VideoObject
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(s.string or "")
        except Exception:
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                add("json-ld contentUrl", node.get("contentUrl"))
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)

    # 4. Raw URLs hiding in inline scripts / attributes
    for match in MEDIA_RE.findall(html):
        add("raw page source", match)

    # 5. Iframes are reported, not followed (the player lives in another page)
    for f in soup.find_all("iframe"):
        add("iframe (embedded player, not followed)", f.get("src"))

    # Deduplicate, keep order
    seen, unique = set(), []
    for item in found:
        if item["url"] not in seen:
            seen.add(item["url"])
            unique.append(item)
    return unique


def main():
    ap = argparse.ArgumentParser(description="List media sources declared by a web page.")
    ap.add_argument("url")
    ap.add_argument("--json", action="store_true", help="output JSON")
    ap.add_argument("--ignore-robots", action="store_true", help="skip robots.txt check (not recommended)")
    args = ap.parse_args()

    if not args.ignore_robots and not allowed_by_robots(args.url):
        sys.exit("robots.txt disallows fetching this URL. Stopping.")

    results = extract(fetch(args.url), args.url)
    if args.json:
        print(json.dumps(results, indent=2))
    elif not results:
        print("No media sources found in the static HTML (they may be loaded by JavaScript; see README).")
    else:
        for r in results:
            print(f"[{r['found_in']}]\n  {r['url']}")


if __name__ == "__main__":
    main()
