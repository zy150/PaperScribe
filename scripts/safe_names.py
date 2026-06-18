#!/usr/bin/env python3
"""Filename helpers for paper-scribe."""

from __future__ import annotations

import argparse
import re
import unicodedata

_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def safe_filename(title: str, max_length: int = 120) -> str:
    value = unicodedata.normalize("NFKC", title).strip()
    value = re.sub(r"[\\/:*?\"<>|\x00-\x1f]", " ", value)
    value = re.sub(r"\s+", " ", value).strip(" .")
    if not value:
        value = "untitled-paper"
    if value.upper() in _RESERVED:
        value = f"{value}-paper"
    if len(value) > max_length:
        value = value[:max_length].rstrip(" .-_")
    return value or "untitled-paper"


def main() -> None:
    parser = argparse.ArgumentParser(description="Create filesystem-safe paper names")
    parser.add_argument("title")
    parser.add_argument("--max-length", type=int, default=120)
    args = parser.parse_args()
    print(safe_filename(args.title, args.max_length))


if __name__ == "__main__":
    main()
