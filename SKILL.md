---
name: char-count
description: Count the exact number of characters, words, or lines in a piece of text, and check whether text fits within a length limit. Use this skill WHENEVER the user asks "how many characters/words is this," needs text to fit a hard limit (a 300-character bio, a 160-character meta description, a 280-character post, an SMS, a database field), asks you to trim or pad text to an exact length, or asks you to verify a count — even casually. Language models cannot count characters reliably by inspection because they read tokens, not characters, so ALWAYS run this skill's script rather than estimating. Do not eyeball it.
---

# char-count

You cannot count characters reliably by looking at text — you process tokens, not
individual characters, so any count you produce "by eye" is a guess. This skill
removes the guess: it measures text with code, deterministically.

## When to use

Use this any time an exact length matters:

- "How many characters is this?" / "Is this under 300?"
- Trimming a bio, headline, meta description, post, or SMS to a hard limit.
- Padding or tightening text to hit a target length.
- Verifying that something you wrote fits before handing it back.

If a number could be wrong and the user would care, run the script.

## How to run it

The script reads text from an argument, a file, or stdin. For anything longer
than a few words — or anything containing quotes, newlines, or special
characters — write the text to a file first and use `--file`, which avoids
shell-escaping problems.

```bash
# short literal
python3 scripts/count.py "text here"

# from a file (preferred for real content)
python3 scripts/count.py --file /tmp/bio.txt

# check against a limit (reports headroom or overage)
python3 scripts/count.py --file /tmp/bio.txt --limit 300

# machine-readable, for piping into other tools
python3 scripts/count.py --file /tmp/bio.txt --limit 300 --json
```

## Reading the output — three counts, not one

The script reports three numbers because "character count" is genuinely
ambiguous once text leaves plain ASCII:

- **characters (code points)** — Python `len()`. This is what StartOut,
  LinkedIn, X, meta-description fields, and almost every "max N characters"
  limit actually enforces. **Report this number as "the character count"
  unless the user specifies otherwise.**
- **bytes (utf-8)** — what `wc -c` gives. An accented letter is 2 bytes, an
  emoji up to 4. This is what a fixed-size database column or a byte-capped
  protocol cares about, and almost never what a person means by "characters."
- **visual chars (graphemes)** — what a human perceives as one character. A
  skin-tone emoji or a flag is several code points but one glyph. Mention this
  only if the text contains emoji/combining marks and the distinction matters.

For pure ASCII text all three are identical, so just report the one number.
When they differ, lead with code points and name the others only if relevant.

## The trailing-newline gotcha

By default the script strips a SINGLE trailing newline before counting. This
matters because writing text to a file via a heredoc, `echo`, or most editors
appends a `\n`, and that newline would otherwise be counted as one extra
character — an off-by-one that won't match what a person sees pasting the same
text into a web counter. Stripping one trailing newline by default makes the
count match expectation.

When the trailing newline genuinely counts (a byte-exact protocol, a
fixed-width field, measuring an exact file payload), pass
`--keep-trailing-newline` to include it. The script only ever strips ONE
terminator, never collapses multiple trailing blank lines.

## Trimming to a limit

When asked to fit text to a limit: edit the text, write it to a file, run the
script with `--limit`, and iterate until `within_limit` is true. Confirm the
final count in your reply (e.g., "298 characters, 2 to spare") so the user can
trust it without re-counting. Never claim a length you haven't measured.

## Scope

This skill counts characters, words, and lines. It does NOT count *tokens* —
that needs a model-specific tokenizer (e.g. `tiktoken` or Anthropic's
tokenizer) and is a separate concern. If the user asks for a token count, say
so rather than reporting a character count as if it were tokens.
