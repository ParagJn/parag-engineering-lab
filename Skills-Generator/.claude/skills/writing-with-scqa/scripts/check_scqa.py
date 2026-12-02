#!/usr/bin/env python3
"""Structural checker for SCQA openings (Situation, Complication, Question, Answer).

Input is a labeled text file (or stdin) whose sections start with S:, C:, Q:, A:
or the full words Situation:, Complication:, Question:, Answer:. Markdown
decorations such as bullets and **bold** around the label are accepted.

Checks:
  - all four labels present, each exactly once
  - order matches the chosen pattern
  - no section empty or longer than --max-words
  - Question ends with '?' (and contains only one question)
  - Situation free of problem signal words (warning)

Prints JSON {status, pattern, errors, warnings, word_counts, order_found}.
Exit codes: 0 pass, 1 failures found, 2 usage or file error.
"""

import argparse
import json
import re
import sys

# A section longer than about 80 words stops being a readable single paragraph.
DEFAULT_MAX_WORDS = 80

LABEL_NAMES = {
    "S": "Situation",
    "C": "Complication",
    "Q": "Question",
    "A": "Answer",
}

# Expected label order for each supported pattern.
PATTERNS = {
    "standard": ["S", "C", "Q", "A"],
    "answer-first": ["A", "S", "C", "Q"],
    "question-first": ["Q", "S", "C", "A"],
}

# Words that signal a problem and therefore belong in the Complication.
PROBLEM_WORDS = re.compile(
    r"\b(but|however|unfortunately|problems?|issues?|risks?)\b", re.IGNORECASE
)

# Matches "S:", "**Situation:**", "- Question: text", "**Answer**: text", etc.
LABEL_RE = re.compile(
    r"^\s*(?:[-*>]\s+)?(?:\*\*|__)?"
    r"(Situation|Complication|Question|Answer|S|C|Q|A)"
    r"\s*(?:\*\*|__)?\s*:\s*(?:\*\*|__)?\s*(.*)$",
    re.IGNORECASE,
)


def fail_usage(message):
    """Print an error to stderr and exit with the usage/file error code."""
    print(f"error: {message}", file=sys.stderr)
    sys.exit(2)


def read_input(path):
    """Return the input text from a file path or from stdin when path is '-'."""
    if path == "-":
        if sys.stdin.isatty():
            fail_usage(
                "no input file given and stdin is a terminal. "
                "Pass a file path or pipe text, e.g. cat draft.txt | check_scqa.py -"
            )
        text = sys.stdin.read()
    else:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
        except FileNotFoundError:
            fail_usage(f"file not found: {path}")
        except IsADirectoryError:
            fail_usage(f"path is a directory, not a file: {path}")
        except PermissionError:
            fail_usage(f"permission denied reading: {path}")
        except UnicodeDecodeError:
            fail_usage(f"file is not valid UTF-8 text: {path}")
        except OSError as exc:
            fail_usage(f"could not read {path}: {exc}")
    if not text.strip():
        fail_usage("input is empty. Provide text with S:, C:, Q:, A: labels.")
    return text


def parse_sections(text):
    """Split text into an ordered list of (key, text) sections.

    Lines before the first label are ignored. Lines after a label, including
    blank lines, belong to that section until the next label.
    """
    sections = []
    current = None
    for line in text.splitlines():
        match = LABEL_RE.match(line)
        if match:
            label, rest = match.group(1), match.group(2)
            # A single letter must be uppercase, so prose like "a: b" is not a label.
            if len(label) == 1 and not label.isupper():
                match = None
            else:
                current = {"key": label[0].upper(), "lines": [rest]}
                sections.append(current)
                continue
        if current is not None:
            current["lines"].append(line)

    result = []
    for section in sections:
        joined = " ".join(part.strip() for part in section["lines"] if part.strip())
        # Remove stray markdown emphasis markers at the edges.
        joined = joined.strip("*_ ").strip()
        result.append((section["key"], joined))
    return result


def word_count(text):
    return len(text.split())


def check(sections, pattern, max_words):
    """Return (errors, warnings, word_counts, order_found) for parsed sections."""
    errors = []
    warnings = []

    first = {}
    for key, content in sections:
        if key in first:
            errors.append(
                f"{LABEL_NAMES[key]} ({key}:) appears more than once; "
                "keep exactly one of each element."
            )
        else:
            first[key] = content

    word_counts = {LABEL_NAMES[k]: word_count(first[k]) for k in first}
    order_found = []
    for key, _ in sections:
        if key not in order_found:
            order_found.append(key)

    missing = [k for k in "SCQA" if k not in first]
    for key in missing:
        errors.append(
            f"Missing {LABEL_NAMES[key]}: add a line starting with '{key}:'."
        )

    # Empty and over-long sections.
    for key, content in first.items():
        name = LABEL_NAMES[key]
        count = word_count(content)
        if count == 0:
            errors.append(f"{name} section is empty: write at least one sentence.")
        elif count > max_words:
            errors.append(
                f"{name} has {count} words, over the limit of {max_words}. "
                "Shorten it or raise --max-words for long documents."
            )

    # Order, only meaningful when all four labels exist exactly once.
    if not missing and len(sections) == 4:
        expected = PATTERNS[pattern]
        if order_found != expected:
            other = [
                name for name, order in PATTERNS.items()
                if order == order_found and name != pattern
            ]
            found_text = " -> ".join(order_found)
            expected_text = " -> ".join(expected)
            if other:
                warnings.append(
                    f"Order is {found_text}, which matches the '{other[0]}' pattern, "
                    f"not '{pattern}' ({expected_text}). Re-run with "
                    f"--pattern {other[0]} if this is intentional."
                )
            else:
                errors.append(
                    f"Order is {found_text}; expected {expected_text} "
                    f"for the '{pattern}' pattern."
                )

    # Question must be phrased as a single question.
    if "Q" in first and first["Q"]:
        question = first["Q"]
        # Ignore closing quotes, brackets, and emphasis markers after the mark.
        trimmed = question.rstrip(" *_\"'\u201d\u2019)")
        if not trimmed.endswith("?"):
            errors.append(
                "Question is not phrased as a question: it must end with '?'."
            )
        if question.count("?") > 1:
            warnings.append(
                "Question contains more than one '?'. Keep a single Question "
                "and move the others into the body."
            )

    # Situation should hold accepted facts, not problems.
    if "S" in first and first["S"]:
        hits = sorted({m.group(0).lower() for m in PROBLEM_WORDS.finditer(first["S"])})
        if hits:
            warnings.append(
                "Situation contains problem words (" + ", ".join(hits) + "). "
                "Move the tension to the Complication."
            )

    return errors, warnings, word_counts, order_found


def build_parser():
    parser = argparse.ArgumentParser(
        description=(
            "Check the structure of an SCQA opening. The input holds lines or "
            "paragraphs starting with S:, C:, Q:, A: (or Situation:, "
            "Complication:, Question:, Answer:). Prints a JSON report. "
            "Exit code 0 = pass, 1 = failures, 2 = usage or file error."
        )
    )
    parser.add_argument(
        "file",
        nargs="?",
        default="-",
        help="path to the labeled text file; omit or use '-' to read stdin",
    )
    parser.add_argument(
        "--pattern",
        choices=sorted(PATTERNS),
        default="standard",
        help="expected order: standard (S,C,Q,A), answer-first (A,S,C,Q), "
        "question-first (Q,S,C,A); default: standard",
    )
    parser.add_argument(
        "--max-words",
        type=int,
        default=DEFAULT_MAX_WORDS,
        help=f"maximum words per section; default: {DEFAULT_MAX_WORDS} "
        "(about one readable paragraph)",
    )
    return parser


def main():
    args = build_parser().parse_args()
    if args.max_words < 1:
        fail_usage("--max-words must be a positive integer.")

    text = read_input(args.file)
    sections = parse_sections(text)
    if not sections:
        report = {
            "status": "fail",
            "pattern": args.pattern,
            "errors": [
                "No labels found. Start each element with S:, C:, Q:, A: "
                "(or Situation:, Complication:, Question:, Answer:)."
            ],
            "warnings": [],
            "word_counts": {},
            "order_found": [],
        }
        print(json.dumps(report, indent=2))
        sys.exit(1)

    errors, warnings, word_counts, order_found = check(
        sections, args.pattern, args.max_words
    )
    report = {
        "status": "fail" if errors else "pass",
        "pattern": args.pattern,
        "errors": errors,
        "warnings": warnings,
        "word_counts": word_counts,
        "order_found": order_found,
    }
    print(json.dumps(report, indent=2))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
