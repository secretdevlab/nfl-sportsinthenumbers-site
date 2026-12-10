#!/usr/bin/env python3
"""Confirm on-page figures and source URLs come from each video's stats lock.

Usage: python3 scripts/check_stats.py /path/to/directory/of/lock/files

Lock filenames must match each video's statsLock field.
A stat's lockQuote must be an exact substring of that file, and every number
in the stat value must appear in that quote.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "videos.json"

SIGNED = re.compile(r"(?<![\d.])[+-]\d+(?:\.\d+)?")
COMPOUND = re.compile(r"\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?)+")
NUMBER = re.compile(r"\d+(?:\.\d+)?")
THOUSANDS = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")


def norm(text: str) -> str:
    return THOUSANDS.sub("", text)


def numbers_in(text: str) -> list[str]:
    cleaned = norm(text)
    found = SIGNED.findall(cleaned) + COMPOUND.findall(cleaned) + NUMBER.findall(cleaned)
    return found


def require_numbers(label: str, text: str, haystack: str, errors: list[str], strict_compounds: bool = True) -> None:
    pool = norm(haystack)
    cleaned = norm(text)
    for token in SIGNED.findall(cleaned):
        if token not in pool:
            errors.append(f"{label}: signed {token!r} from {text!r} is not in the locked text")
    for token in COMPOUND.findall(cleaned):
        if token in pool:
            continue
        missing = [part for part in token.split("-") if part not in pool]
        if strict_compounds or missing:
            errors.append(f"{label}: score {token!r} from {text!r} is not in the locked text")
    for token in NUMBER.findall(cleaned):
        if token not in pool:
            errors.append(f"{label}: number {token!r} from {text!r} is not in the locked text")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/check_stats.py LOCK_DIR", file=sys.stderr)
        return 2
    lock_dir = Path(sys.argv[1])
    data = json.loads(DATA.read_text(encoding="utf-8"))
    errors: list[str] = []
    for video in data["videos"]:
        path = lock_dir / video["statsLock"]
        if not path.is_file():
            errors.append(f"{video['id']}: missing lock file {path}")
            continue
        lock = path.read_text(encoding="utf-8")
        quotes: list[str] = []
        for group in video["stats"]:
            group_quotes: list[str] = []
            for item in group["items"]:
                quote = item.get("lockQuote", "")
                label = f"{video['id']} / {item['label']}"
                if not quote or quote not in lock:
                    errors.append(f"{label}: lockQuote is not an exact substring of the lock")
                    continue
                quotes.append(quote)
                group_quotes.append(quote)
                require_numbers(label, item["value"], quote, errors, strict_compounds=True)
                require_numbers(label, item["label"], quote, errors, strict_compounds=True)
                for source in item["sources"]:
                    url = source.get("url")
                    if url and url not in lock:
                        errors.append(f"{label}: source URL not in the lock: {url}")
                    if not url and source["name"] not in lock:
                        errors.append(f"{label}: sourceless name {source['name']!r} not in the lock")
            require_numbers(
                f"{video['id']} / group {group['group']}",
                group["group"],
                "\n".join(group_quotes),
                errors,
                strict_compounds=True,
            )
        joined = "\n".join(quotes)
        for field in ("title", "summary", "description"):
            require_numbers(f"{video['id']} / {field}", video[field], joined, errors, strict_compounds=False)
        for item in video["highlights"]:
            blob = " ".join([item.get("value", ""), item.get("label", ""), item.get("detail", "")])
            require_numbers(f"{video['id']} / highlight", blob, joined, errors, strict_compounds=False)
    banned = ("STATS LOCK", "team16.json", "src/", "HTTP 403")
    for html_path in [ROOT / "index.html", ROOT / "about.html", * (ROOT / "videos").glob("*.html")]:
        if not html_path.is_file():
            continue
        text = html_path.read_text(encoding="utf-8")
        for token in banned:
            if token in text:
                errors.append(f"{html_path.name} contains {token!r}")
    if errors:
        print("\n".join(errors))
        print(f"\n{len(errors)} problem(s)")
        return 1
    print(f"Checked {len(data['videos'])} videos against their stats locks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
