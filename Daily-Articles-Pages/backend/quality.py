"""Deterministic editorial review of curator output (no LLM call needed to *find* problems).

Adapted from claude-blog (AgriciDaniel/claude-blog, MIT):
  - agents/blog-reviewer.md            -> known hype phrases, opening-word repetition
  - references/ai-slop-detection.md    -> structural reflexes survive a vocabulary swap
  - references/research-quality.md     -> "groundedness": a number the writer states must
                                          exist in the material it was given
  - agents/blog-seo.md                 -> title / meta-description length checks

`review_edition` returns issues per story so the curator can ask the model to fix only
the stories that need it (one revision pass, never a loop).
"""

from __future__ import annotations

import re
from collections import Counter

HYPE_PHRASES = [
    "in today's digital landscape", "in today's fast-paced", "it's important to note", "it is important to note",
    "it's worth noting", "it is worth noting", "dive into", "deep dive", "game-changer", "game changer",
    "navigate the landscape", "revolutionize", "revolutionizing", "seamless", "seamlessly", "empower",
    "cutting-edge", "state-of-the-art", "harness the power", "unlock the potential", "at its core",
    "tapestry", "ever-evolving", "rapidly evolving", "in the realm of", "paradigm shift", "ushering in",
    "a testament to", "the key insight is", "what's important here is", "delve", "buckle up",
    "you won't believe", "shocking",
]
_HYPE_RE = re.compile("|".join(re.escape(p) for p in sorted(HYPE_PHRASES, key=len, reverse=True)), re.I)

_NUM_RE = re.compile(r"(?<![\w.])[$£€]?\d[\d,]*(?:\.\d+)?\s?(?:%|percent|[kKmMbB]\b|million|billion|trillion|thousand)?")

SEO_TITLE_MAX = 60
SEO_DESC_MIN, SEO_DESC_MAX = 120, 160


def _norm_number(raw: str) -> str:
    return re.sub(r"[^\d.]", "", raw.replace(",", "")).strip(".")


def _is_trivial_number(raw: str, digits: str) -> bool:
    """Years, tiny counts and bare list numbers are not 'claims' worth grounding."""
    if not digits:
        return True
    has_marker = bool(re.search(r"[$£€%]|percent|million|billion|trillion|thousand|[kKmMbB]\b", raw))
    if not has_marker:
        try:
            val = float(digits)
        except ValueError:
            return True
        if 1900 <= val <= 2100 or val < 10:
            return True
    return False


def ungrounded_numbers(text: str, evidence: str) -> list[str]:
    """Numbers stated in `text` that appear nowhere in `evidence`."""
    ev_digits = {_norm_number(m.group(0)) for m in _NUM_RE.finditer(evidence)}
    ev_flat = re.sub(r"[^\d.]", "", evidence.replace(",", ""))
    bad = []
    for m in _NUM_RE.finditer(text):
        raw = m.group(0).strip()
        digits = _norm_number(raw)
        if _is_trivial_number(raw, digits):
            continue
        if digits in ev_digits or (len(digits) >= 3 and digits in ev_flat):
            continue
        bad.append(raw)
    return sorted(set(bad))


def hype_hits(text: str) -> list[str]:
    return sorted({m.group(0).lower() for m in _HYPE_RE.finditer(text)})


def evidence_for(source_story: dict) -> str:
    """Everything the writer was legitimately given for one story."""
    parts = [
        source_story.get("title", ""),
        source_story.get("rss_summary", ""),
        source_story.get("source_text", ""),
    ]
    for c in source_story.get("corroboration", []):
        parts += [c.get("title", ""), c.get("summary", "")]
    return "\n".join(parts)


def match_sources(curated_stories: list[dict], source_stories: list[dict]) -> list[dict | None]:
    """Pair each curated story with the input story it came from (by id, then URL, then position)."""
    by_id = {str(s["id"]): s for s in source_stories if "id" in s}
    by_url = {s.get("link"): s for s in source_stories if s.get("link")}
    out = []
    for i, cs in enumerate(curated_stories):
        src = by_id.get(str(cs.get("id"))) or by_url.get(cs.get("original_url"))
        if src is None and i < len(source_stories):
            src = source_stories[i]
        out.append(src)
    return out


def _word_count(text: str) -> int:
    return len(text.split())


def review_edition(magazine: dict, source_stories: list[dict]) -> dict:
    """Return {"stories": {index: [issue,...]}, "edition": [issue,...]}."""
    stories = magazine.get("stories", [])
    sources = match_sources(stories, source_stories)
    per_story: dict[int, list[str]] = {}

    for i, (story, src) in enumerate(zip(stories, sources)):
        issues: list[str] = []
        body = story.get("body", "") if isinstance(story.get("body"), str) else "\n\n".join(map(str, story.get("body", [])))
        visible = " ".join([story.get("headline", ""), story.get("deck", ""), story.get("summary", ""), body, story.get("pull_quote", "")])

        hits = hype_hits(visible)
        if hits:
            issues.append(f"remove stock/hype phrasing: {', '.join(hits)}")

        evidence = evidence_for(src) if src else ""
        if evidence:
            bad = ungrounded_numbers(visible, evidence)
            if bad:
                issues.append(
                    "these figures are not in the source material and must be removed or replaced "
                    f"with figures that are: {', '.join(bad)}"
                )

        min_words = 170 if (src and src.get("source_quality") == "full") else 90
        if _word_count(body) < min_words:
            issues.append(f"body is thin ({_word_count(body)} words); use more concrete detail from the source text")
        if not story.get("summary"):
            issues.append("missing 'summary' (the 1-2 sentence answer naming who/what/when)")
        if src and src.get("source_quality") == "full" and not story.get("what_to_do"):
            issues.append("missing 'what_to_do' (2-3 concrete actions for practitioners)")
        if issues:
            per_story[i] = issues

    edition_issues: list[str] = []
    openers = Counter()
    for s in stories:
        first = (s.get("body", "") or "").strip().split(" ", 1)[0].lower().strip(",.:;—-")
        if first:
            openers[first] += 1
    for word, n in openers.items():
        if n >= 3:
            edition_issues.append(f"{n} stories open with the same word ('{word}'); vary the openings")
    return {"stories": per_story, "edition": edition_issues}


def tidy_meta(magazine: dict) -> None:
    """Enforce SERP-friendly lengths on the edition-level SEO fields (in place)."""

    def clip(text: str, limit: int) -> str:
        text = re.sub(r"\s+", " ", (text or "")).strip()
        if len(text) <= limit:
            return text
        cut = text[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:—- ")
        return cut + "…"

    magazine["seo_title"] = clip(magazine.get("seo_title") or magazine.get("magazine_title", ""), SEO_TITLE_MAX)
    magazine["seo_description"] = clip(magazine.get("seo_description", ""), SEO_DESC_MAX)
