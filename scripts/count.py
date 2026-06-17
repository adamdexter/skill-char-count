#!/usr/bin/env python3
"""
count.py — deterministic text measurement.

Reports the three distinct ways to "count characters," because they diverge
the moment text contains accents, emoji, or other non-ASCII:

  bytes        what `wc -c` returns. accents/emoji inflate this. almost
               never what a platform's "character limit" means.
  code points  Python len(). what StartOut, LinkedIn, X, meta descriptions,
               and most "max N characters" fields actually enforce. <-- the
               number to trust for a character limit.
  graphemes    what a human perceives as one character (a skin-tone emoji or
               a flag is several code points but one visual glyph).

By default a SINGLE trailing newline is stripped before counting, because
files and heredocs almost always append one and a person pasting the same
text into a web counter would not count it. Use --keep-trailing-newline to
count it (e.g. when measuring against a byte-exact protocol or field).

Usage:
  python3 count.py "literal text"
  python3 count.py --file path.txt
  echo "piped text" | python3 count.py
  python3 count.py --file bio.txt --limit 300            # headroom vs a limit
  python3 count.py --file bio.txt --json                 # machine-readable
  python3 count.py --file data.txt --keep-trailing-newline
"""

import argparse
import json
import sys
import unicodedata

# Prefer the `regex` module's \X for true Unicode grapheme clustering if it's
# installed; otherwise fall back to a unicodedata-based approximation that
# handles the common cases (combining marks, ZWJ sequences, skin-tone and
# variation-selector modifiers, and regional-indicator flag pairs).
try:
    import regex as _re  # pip install regex

    def grapheme_count(s: str) -> int:
        return len(_re.findall(r"\X", s))

    _GRAPHEME_EXACT = True
except ImportError:

    def grapheme_count(s: str) -> int:
        clusters = []
        prev_ri = False  # was the previous code point a regional indicator?
        for ch in s:
            is_ri = "\U0001F1E6" <= ch <= "\U0001F1FF"
            cat = unicodedata.category(ch)
            join_prev = (
                clusters
                and (
                    cat.startswith("M")                       # combining mark
                    or ch == "\u200d"                          # zero-width joiner
                    or "\uFE00" <= ch <= "\uFE0F"              # variation selectors
                    or "\U0001F3FB" <= ch <= "\U0001F3FF"      # skin-tone modifiers
                    or clusters[-1].endswith("\u200d")         # follows a ZWJ
                    or (is_ri and prev_ri)                     # 2nd of a flag pair
                )
            )
            if join_prev:
                clusters[-1] += ch
            else:
                clusters.append(ch)
            prev_ri = is_ri and not (is_ri and prev_ri)
        return len(clusters)

    _GRAPHEME_EXACT = False


def strip_one_trailing_newline(text: str) -> str:
    """Remove exactly one trailing line terminator (\\r\\n or \\n), if present."""
    if text.endswith("\r\n"):
        return text[:-2]
    if text.endswith("\n"):
        return text[:-1]
    return text


def measure(text: str) -> dict:
    return {
        "bytes_utf8": len(text.encode("utf-8")),
        "code_points": len(text),
        "graphemes": grapheme_count(text),
        "graphemes_exact": _GRAPHEME_EXACT,
        "words": len(text.split()),
        "lines": text.count("\n") + (1 if text and not text.endswith("\n") else 0),
    }


def main() -> int:
    p = argparse.ArgumentParser(description="Count characters deterministically.")
    p.add_argument("text", nargs="?", help="Literal text to measure.")
    p.add_argument("--file", help="Path to a text file to measure.")
    p.add_argument("--limit", type=int, help="Report headroom against a code-point limit.")
    p.add_argument("--json", action="store_true", help="Emit JSON instead of a report.")
    p.add_argument(
        "--keep-trailing-newline",
        action="store_true",
        help="Count a single trailing newline instead of stripping it (default: strip).",
    )
    args = p.parse_args()

    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            text = f.read()
    elif args.text is not None:
        text = args.text
    elif not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        p.error("provide text as an argument, via --file, or via stdin")

    if not args.keep_trailing_newline:
        text = strip_one_trailing_newline(text)

    m = measure(text)

    if args.limit is not None:
        m["limit"] = args.limit
        m["over_under"] = args.limit - m["code_points"]
        m["within_limit"] = m["code_points"] <= args.limit

    if args.json:
        print(json.dumps(m, ensure_ascii=False))
        return 0

    approx = "" if m["graphemes_exact"] else "  (approx — `pip install regex` for exact)"
    print(f"  bytes (utf-8):       {m['bytes_utf8']}")
    print(f"  characters:          {m['code_points']}   <- the count a limit enforces")
    print(f"  visual chars:        {m['graphemes']}{approx}")
    print(f"  words:               {m['words']}")
    print(f"  lines:               {m['lines']}")
    if args.limit is not None:
        if m["within_limit"]:
            print(f"  vs {args.limit} limit:       OK, {m['over_under']} to spare")
        else:
            print(f"  vs {args.limit} limit:       OVER by {-m['over_under']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
