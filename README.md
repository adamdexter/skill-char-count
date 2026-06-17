# char-count

A [Claude skill](https://docs.claude.com) for counting characters, words, and
lines **deterministically** — by running code, not by eyeballing text.

## Why this exists

Language models read *tokens*, not individual characters, so they can't reliably
count characters by inspection. Ask a model "how many characters is this?" and
you get a confident guess that's often off by a handful. This skill hands the
text to a small Python script instead, so the count is exact and repeatable.

## What it measures

"Character count" is ambiguous once text leaves plain ASCII, so the script
reports three numbers:

| Count | What it is | When it's the one you want |
|---|---|---|
| **characters** (code points) | Python `len()` | Almost every "max N characters" limit: bios, posts, meta descriptions, SMS |
| **bytes** (utf-8) | `wc -c` | Fixed-size DB columns, byte-capped protocols |
| **visual chars** (graphemes) | what a human perceives as one glyph | Counting emoji/accented text the way a person sees it |

For pure ASCII, all three are identical. They diverge with accents (2 bytes
each) and emoji (a skin-tone or family emoji is several code points but one
glyph).

## Usage

```bash
# short literal
python3 scripts/count.py "text here"

# from a file (preferred for real content — avoids shell-escaping)
python3 scripts/count.py --file bio.txt

# check against a limit (reports headroom or overage)
python3 scripts/count.py --file bio.txt --limit 300

# machine-readable output
python3 scripts/count.py --file bio.txt --limit 300 --json

# count a trailing newline instead of stripping it (default: strip one)
python3 scripts/count.py --file data.txt --keep-trailing-newline
```

### Example

```
$ python3 scripts/count.py --file bio.txt --limit 300
  bytes (utf-8):       304
  characters:          304   <- the count a limit enforces
  visual chars:        304
  words:               41
  lines:               1
  vs 300 limit:       OVER by 4
```

## Notes

- **Trailing newline:** by default the script strips one trailing newline, since
  heredocs/editors append one and a web counter wouldn't count it. Use
  `--keep-trailing-newline` when the newline genuinely matters.
- **Exact graphemes:** the visual-character count uses a stdlib approximation
  that handles the common cases (combining marks, ZWJ sequences, skin-tone
  modifiers, flag pairs). For full Unicode-accurate grapheme segmentation,
  `pip install regex` and the script uses it automatically.
- **Tokens are out of scope.** Token counts need a model-specific tokenizer and
  are a different problem.

## Install as a Claude skill

Drop the `char-count/` folder (containing `SKILL.md` and `scripts/`) into your
skills directory, or package it into a `.skill` file. Once installed, Claude
runs the script automatically whenever an exact character or word count matters.

## Files

```
char-count/
├── SKILL.md           # skill definition + instructions for Claude
├── README.md          # this file
├── LICENSE            # MIT
└── scripts/
    └── count.py       # the counter (Python 3, no required dependencies)
```

## License

Released under the [MIT License](LICENSE). No dependencies beyond the Python 3
standard library.
