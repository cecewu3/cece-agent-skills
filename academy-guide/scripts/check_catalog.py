"""Check freshness and eligible item URLs in a previously fetched Academy JSON response."""

import json
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit


FIELDS = ("kind", "title", "url", "summary", "level", "products", "tags", "visibility")
PREFIX = {"course": "courses", "tutorial": "tutorials", "use-case": "use-cases"}


def instant(value):
    if not isinstance(value, str):
        return None
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    try:
        stamp = datetime.fromisoformat(value)
    except ValueError:
        return None
    return stamp if stamp.utcoffset() is not None else None


def valid_item(item):
    if not isinstance(item, dict) or not isinstance(item.get("title"), str) or not item["title"].strip():
        return False
    url, kind = item.get("url"), item.get("kind")
    if not isinstance(url, str) or not isinstance(kind, str) or kind not in PREFIX:
        return False
    if any(c.isspace() or ord(c) < 32 for c in url):
        return False
    try:
        parsed = urlsplit(url)
    except ValueError:
        return False
    parts = parsed.path.rstrip("/").split("/")
    return (
        url.startswith("https://academy.claude.com/")
        and parsed.netloc == "academy.claude.com"
        and len(parts) == 3
        and parts[1] == PREFIX[kind]
        and parts[2] not in ("", ".", "..")
    )


def check(catalog, now):
    unusable = {"usable": False, "items": []}
    if not isinstance(catalog, dict) or not isinstance(catalog.get("items"), list):
        return unusable
    if "staleAfter" in catalog:
        expiry = instant(catalog["staleAfter"])
        if expiry is None or now >= expiry:
            return unusable
    else:
        created = instant(catalog.get("generatedAt"))
        if created is None or not timedelta(0) <= now - created <= timedelta(days=30):
            return unusable
    return {
        "usable": True,
        "items": [
            {field: item[field] for field in FIELDS if field in item}
            for item in catalog["items"] if valid_item(item)
        ],
    }


if __name__ == "__main__":
    try:
        response = json.load(sys.stdin.buffer)
    except (OSError, ValueError):
        response = None
    print(json.dumps(check(response, datetime.now(timezone.utc)), ensure_ascii=True))
