#!/usr/bin/env python3
"""Verify that NN/g scannability formatting made zero word/content edits.

Usage:
  python -I verify_verbatim.py <original_file> <formatted_file> [--allow-headings]

Exit codes:
  0 = PASS (100% verbatim token match)
  1 = FAIL (word/token mismatch; prints exact diff hunks)
  2 = usage / file error
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

HR_RE = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")
BLOCKQUOTE_RE = re.compile(r"^\s*(?:>\s*)+")
HEADING_RE = re.compile(r"^\s*#{1,6}\s+(.*?)\s*#*\s*$")
UL_BULLET_RE = re.compile(r"^\s*[-*+•]\s+")

# Inline emphasis markers that preserve snake_case (foo_bar) and math (2 * 3).
OPEN_EMPH_STAR_RE = re.compile(r"(?<!\w)\*(?=\S)")
CLOSE_EMPH_STAR_RE = re.compile(r"(?<=\S)\*(?!\w)")
OPEN_EMPH_UNDERSCORE_RE = re.compile(r"(?<!\w)_(?=\S)")
CLOSE_EMPH_UNDERSCORE_RE = re.compile(r"(?<=\S)_(?!\w)")
DOUBLE_UNDERSCORE_RE = re.compile(r"(?<!\w)__|__(?!\w)")


def strip_inline_markdown(line: str) -> str:
    text = line.replace("**", "").replace("~~", "").replace("`", "")
    text = DOUBLE_UNDERSCORE_RE.sub("", text)
    for _ in range(3):
        prev = text
        text = OPEN_EMPH_STAR_RE.sub("", text)
        text = CLOSE_EMPH_STAR_RE.sub("", text)
        text = OPEN_EMPH_UNDERSCORE_RE.sub("", text)
        text = CLOSE_EMPH_UNDERSCORE_RE.sub("", text)
        if text == prev:
            break
    return text


def extract_tokens(raw: str) -> tuple[list[str], list[bool]]:
    """Return (tokens, is_heading_token) for every non-formatting token."""
    tokens: list[str] = []
    is_heading: list[bool] = []

    for line in raw.splitlines():
        cleaned = BLOCKQUOTE_RE.sub("", line)
        if HR_RE.match(cleaned):
            continue
        heading_match = HEADING_RE.match(cleaned)
        if heading_match:
            line_tokens = strip_inline_markdown(heading_match.group(1)).split()
            tokens.extend(line_tokens)
            is_heading.extend([True] * len(line_tokens))
        else:
            cleaned = UL_BULLET_RE.sub("", cleaned)
            line_tokens = strip_inline_markdown(cleaned).split()
            tokens.extend(line_tokens)
            is_heading.extend([False] * len(line_tokens))

    return tokens, is_heading


def compare_tokens(
    orig_tokens: list[str],
    fmt_tokens: list[str],
    fmt_is_heading: list[bool],
    *,
    allow_headings: bool,
) -> tuple[bool, list[str], dict[str, int], list[str]]:
    matcher = difflib.SequenceMatcher(a=orig_tokens, b=fmt_tokens, autojunk=False)
    hunks: list[str] = []
    added_headings: list[str] = []
    counts = {"added": 0, "removed": 0, "changed": 0}

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag == "insert":
            if allow_headings and all(fmt_is_heading[j1:j2]):
                added_headings.append(" ".join(fmt_tokens[j1:j2]))
                continue
            counts["added"] += j2 - j1
            hunks.append(f"  + added   @ out[{j1}:{j2}]: {' '.join(fmt_tokens[j1:j2])}")
        elif tag == "delete":
            counts["removed"] += i2 - i1
            hunks.append(f"  - removed @ orig[{i1}:{i2}]: {' '.join(orig_tokens[i1:i2])}")
        elif tag == "replace":
            counts["changed"] += max(i2 - i1, j2 - j1)
            hunks.append(
                f"  ~ changed @ orig[{i1}:{i2}] -> out[{j1}:{j2}]: "
                f"{' '.join(orig_tokens[i1:i2])!r} -> {' '.join(fmt_tokens[j1:j2])!r}"
            )

    return len(hunks) == 0, hunks, counts, added_headings


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Verify format-only NN/g output preserves 100% of original tokens."
    )
    parser.add_argument("original", type=Path, help="Path to original text file")
    parser.add_argument("formatted", type=Path, help="Path to formatted output file")
    parser.add_argument(
        "--allow-headings",
        action="store_true",
        help="Allow newly inserted Markdown # heading lines while requiring 100% verbatim body tokens.",
    )
    args = parser.parse_args(argv)

    try:
        orig_text = args.original.read_text(encoding="utf-8")
        fmt_text = args.formatted.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    orig_tokens, _ = extract_tokens(orig_text)
    fmt_tokens, fmt_is_heading = extract_tokens(fmt_text)

    ok, hunks, counts, added_headings = compare_tokens(
        orig_tokens,
        fmt_tokens,
        fmt_is_heading,
        allow_headings=args.allow_headings,
    )

    if ok:
        extra = f" | headings added: {len(added_headings)}" if args.allow_headings else ""
        print(
            f"PASS: {len(orig_tokens)} / {len(orig_tokens)} tokens preserved "
            f"(0 added, 0 removed, 0 changed){extra}."
        )
        for h in added_headings:
            print(f"  [heading] {h}")
        return 0

    print(
        f"FAIL: token mismatch "
        f"(added={counts['added']}, removed={counts['removed']}, changed={counts['changed']}; "
        f"orig={len(orig_tokens)}, out={len(fmt_tokens)}):"
    )
    for hunk in hunks[:25]:
        print(hunk)
    if len(hunks) > 25:
        print(f"  ... and {len(hunks) - 25} more mismatch(es)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
