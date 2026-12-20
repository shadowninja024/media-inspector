"""Safety helpers for running media-inspector as a public web tool."""
import ipaddress
import socket
import time
from collections import defaultdict, deque
from urllib.parse import urljoin, urlparse

import requests

from extractor import UA

MAX_URL_LEN = 2048
MAX_BYTES = 2_000_000      # stop reading a page after ~2 MB
TIMEOUT = 15               # seconds
MAX_REDIRECTS = 3
RATE_LIMIT = 10            # requests ...
RATE_WINDOW = 60           # ... per this many seconds, per visitor

_hits = defaultdict(deque)


class UnsafeURL(Exception):
    pass


def rate_limited(client_id: str) -> bool:
    now = time.time()
    q = _hits[client_id]
    while q and now - q[0] > RATE_WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        return True
    q.append(now)
    return False


def validate_url(url: str) -> str:
    url = (url or "").strip()
    if not url or len(url) > MAX_URL_LEN:
        raise UnsafeURL("Enter a URL (max 2048 characters).")
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise UnsafeURL("Only http:// and https:// URLs are allowed.")
    if parts.port not in (None, 80, 443):
        raise UnsafeURL("Only standard ports (80/443) are allowed.")
    try:
        infos = socket.getaddrinfo(parts.hostname, parts.port or 443, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise UnsafeURL("Could not resolve that hostname.")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not ip.is_global:  # blocks localhost, private LANs, link-local, cloud metadata
            raise UnsafeURL("That address is private or internal and is blocked.")
    return url


def safe_fetch(url: str) -> tuple[str, str]:
    """Fetch HTML, re-validating every redirect. Returns (final_url, html)."""
    for _ in range(MAX_REDIRECTS + 1):
        url = validate_url(url)
        r = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT,
                         stream=True, allow_redirects=False)
        if r.is_redirect or r.is_permanent_redirect:
            url = urljoin(url, r.headers.get("location", ""))
            r.close()
            continue
        r.raise_for_status()
        ctype = r.headers.get("content-type", "").lower()
        if "html" not in ctype and "xml" not in ctype and "json" not in ctype and "text" not in ctype:
            r.close()
            raise UnsafeURL(f"Not a web page (content-type: {ctype or 'unknown'}).")
        data = b""
        for chunk in r.iter_content(65536):
            data += chunk
            if len(data) > MAX_BYTES:
                break
        r.close()
        return url, data[:MAX_BYTES].decode(r.encoding or "utf-8", errors="replace")
    raise UnsafeURL("Too many redirects.")
