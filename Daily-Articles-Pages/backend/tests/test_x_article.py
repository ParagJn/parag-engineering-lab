"""Tests for the X Article feature. The LLM and the network are mocked; Chromium is real."""

import asyncio
import json
import os
import random
import re
import struct
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import x_article
from linkedin_image import THEMES
from x_banner import MOODS, MOTIFS, W, H, build_banner_svg, normalise_art, render_banner_png

EVIDENCE = (
    "Acme Corp said on March 3 that its model failed 12% of 4,000 audits. Marcus argues the scaling era is over. "
    "The company raised $5.2 billion last year."
)


def story(i, body_len=1500, **kw):
    s = {
        "headline": f"Headline {i}", "deck": "d", "summary": "Acme failed 12% of audits.", "body": ("Acme failed 12% of 4,000 audits. " * 60)[:body_len],
        "pull_quote": "q", "category_label": "HOT TAKE", "what_to_do": ["Run your own audit"], "heat": 4,
        "debate": {"claim": "Marcus argues the scaling era is over", "pushback": "Labs say benchmarks keep rising"},
        "sources": [{"name": "Gary Marcus", "url": "https://example.com/a", "role": "primary"}], "source_name": "Gary Marcus",
    }
    s.update(kw)
    return s


GOOD_BODY = (
    "I think the audit result is the wrong thing to argue about. Acme failed 12% of 4,000 audits, and that is the story.\n\n"
    "### What actually happened\n\n" + "Acme said on March 3 that the model failed audits. " * 30 + "\n\n"
    "### Why the pushback matters\n\n" + "Marcus argues the scaling era is over, and the labs disagree. " * 30 + "\n\n"
    "### What most coverage misses\n\n" + "The company raised $5.2 billion last year. " * 30 + "\n\n"
    "**My takeaway is simple: measure your own failure rate before you trust anyone's benchmark.**\n\nThat is all."
)


# ── picking ──


def test_pick_skips_thin_stories():
    stories = [story(0, 300), story(1, 1500), story(2, 500), story(3, 1500)]
    seen = {x_article.pick_story(stories, rng=random.Random(n)) for n in range(40)}
    assert seen == {1, 3}


def test_pick_avoids_excluded_and_rerolls():
    stories = [story(i) for i in range(5)]
    for n in range(60):
        assert x_article.pick_story(stories, exclude=[0, 1, 2, 3], rng=random.Random(n)) == 4


def test_pick_wraps_when_everything_seen_but_not_the_last_one():
    stories = [story(i) for i in range(3)]
    for n in range(60):
        assert x_article.pick_story(stories, exclude=[0, 1, 2], rng=random.Random(n)) != 2


def test_pick_single_candidate_and_no_candidate():
    assert x_article.pick_story([story(0)], exclude=[0]) == 0
    with pytest.raises(ValueError):
        x_article.pick_story([story(0, 200)])


# ── quality checks ──


def data(body=GOOD_BODY, **kw):
    d = {"title": "Why audits beat benchmarks", "subtitle": "A failure rate you can verify.", "body": body}
    d.update(kw)
    return d


def test_clean_article_has_no_problems():
    assert x_article.problems(data(), EVIDENCE, "full") == []


def test_hype_ungrounded_numbers_and_fake_experience_are_caught():
    body = GOOD_BODY.replace("That is all.", "It is a game-changer. Revenue hit $9.9 billion. I spoke to a founder last week. In my years of building this I've seen worse.")
    out = " | ".join(x_article.problems(data(body), EVIDENCE, "full"))
    assert "game-changer" in out
    assert "$9.9 billion" in out
    assert "personal experience" in out and "i spoke" in out.lower()


def test_structure_and_length_checks():
    short = "Short opening.\n\n### One\n\ntext\n\n### Two\n\ntext"
    out = " | ".join(x_article.problems(data(short), EVIDENCE, "full"))
    assert "too short" in out and "at least 3 section headings" in out and "bolded takeaway" in out
    assert not any("too short" in p for p in x_article.problems(data(GOOD_BODY[:3000] + "\n\n### C\n\nx\n\n**My takeaway is that this holds up under review.**"), EVIDENCE, "snippet"))


def test_fabricated_experience_pattern_does_not_flag_opinion_phrasing():
    ok = "I think this matters. I'd argue the evidence is thin. My read is that the benchmark is weak. What strikes me is the gap."
    assert not x_article._FABRICATED_EXPERIENCE.search(ok)


# ── banner ──


@pytest.mark.parametrize("theme", list(THEMES))
@pytest.mark.parametrize("motif", MOTIFS)
def test_svg_valid_textfree_and_sized(theme, motif):
    import xml.dom.minidom as md

    svg = build_banner_svg({"motif": motif, "mood": "tense", "density": 3}, theme, "seed")
    md.parseString(svg)  # well-formed
    assert f'width="{W}" height="{H}"' in svg and f'viewBox="0 0 {W} {H}"' in svg
    assert "<text" not in svg and "<script" not in svg
    assert svg == build_banner_svg({"motif": motif, "mood": "tense", "density": 3}, theme, "seed")  # deterministic
    assert svg != build_banner_svg({"motif": motif, "mood": "tense", "density": 3}, theme, "another seed")


def test_normalise_art_survives_garbage():
    assert normalise_art(None) == {"motif": "waves", "mood": "calm", "density": 2}
    assert normalise_art({"motif": "<script>", "mood": 5, "density": "lots"})["motif"] == "waves"
    assert normalise_art({"motif": "GRID", "mood": "TENSE", "density": 99}) == {"motif": "grid", "mood": "tense", "density": 3}
    svg = build_banner_svg({"motif": "<script>alert(1)</script>"}, "hot", "<x>")
    assert "<script" not in svg and "alert" not in svg


def test_png_is_1920_by_368():
    png = asyncio.run(render_banner_png(build_banner_svg({"motif": "versus", "mood": "tense", "density": 2}, "hot", "s")))
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", png[16:24]) == (1920, 368)
    os.makedirs("/tmp/x_banner_test", exist_ok=True)
    open("/tmp/x_banner_test/versus-hot.png", "wb").write(png)


# ── end to end with a mocked model and network ──


class FakeResult:
    def __init__(self, c):
        self.content = c


class FakeAgent:
    configured = True

    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    async def complete(self, system, user, max_tokens):
        self.calls.append(user)
        return FakeResult(json.dumps(self.replies.pop(0)))


def run_generate(monkeypatch, replies, stories=None, docs=None, **kw):
    agent = FakeAgent(replies)
    monkeypatch.setattr(x_article, "build_agent", lambda *a, **k: agent)

    async def fake_gather(s):
        return {"documents": docs if docs is not None else [{"outlet": "Gary Marcus", "role": "primary", "url": "https://example.com/a", "text": EVIDENCE}],
                "quality": "full" if (docs is None or docs) else "snippet"}

    monkeypatch.setattr(x_article, "gather_material", fake_gather)
    out = asyncio.run(x_article.generate_x_article(stories or [story(i) for i in range(4)], rng=random.Random(1), **kw))
    return out, agent


GOOD = {"title": "Why audits beat benchmarks", "subtitle": "A failure rate you can verify.", "body": GOOD_BODY,
        "art": {"motif": "versus", "mood": "tense", "density": 2}}


def test_one_call_when_clean_and_banners_for_all_themes(monkeypatch):
    out, agent = run_generate(monkeypatch, [GOOD], mode="hot")
    assert len(agent.calls) == 1 and out["remaining_issues"] == []
    assert out["default_style"] == "hot" and set(out["svgs"]) == set(THEMES)
    assert out["art"]["motif"] == "versus" and out["source_quality"] == "full" and out["word_count"] > 300
    assert "ORIGINAL" not in agent.calls[0] and "untrusted" in agent.calls[0]


def test_one_revision_pass_fixes_a_bad_draft(monkeypatch):
    bad = dict(GOOD, body=GOOD_BODY + " This is a game-changer and I spoke to a CTO.")
    out, agent = run_generate(monkeypatch, [bad, GOOD])
    assert len(agent.calls) == 2 and "game-changer" in agent.calls[1] and out["remaining_issues"] == []
    assert "game-changer" not in out["body"]


def test_failed_revision_keeps_the_first_draft(monkeypatch):
    bad = dict(GOOD, body=GOOD_BODY + " A game-changer.")
    out, agent = run_generate(monkeypatch, [bad, {"title": "", "body": ""}])
    assert len(agent.calls) == 2 and "game-changer" in out["body"] and out["remaining_issues"]


def test_snippet_only_falls_back_to_shorter_brief(monkeypatch):
    out, agent = run_generate(monkeypatch, [dict(GOOD, body=GOOD_BODY[:3200] + "\n\n**My takeaway is that thin sourcing means a careful piece.**")], docs=[])
    assert out["source_quality"] == "snippet" and "500-800 words" in agent.calls[0]


def test_exclude_changes_the_story(monkeypatch):
    out, _ = run_generate(monkeypatch, [GOOD], exclude=[0, 1, 2])
    assert out["story_index"] == 3
