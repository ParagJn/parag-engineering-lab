"""Pure-function tests: no server, no network, no browser, no LLM.

Run from the project folder:  python -m pytest tests
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sizes import PRESETS, group_by_ratio, resolve_sizes, slugify  # noqa: E402
from svg_gen import SvgError, extract_svg, sanitize_svg  # noqa: E402

SVG_OPEN = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" width="10" height="10">'


# ---------- sizes ----------

def test_default_is_og():
    assert [p.key for p in resolve_sizes(None)] == ["og"]
    assert [p.key for p in resolve_sizes([])] == ["og"]


def test_unknown_preset_rejected():
    with pytest.raises(ValueError, match="Unknown size"):
        resolve_sizes(["og", "banner"])


def test_duplicates_dropped_and_case_insensitive():
    assert [p.key for p in resolve_sizes(["OG", "og", " square "])] == ["og", "square"]


def test_square_and_thumb_share_one_group():
    groups = group_by_ratio(resolve_sizes(["square", "thumb"]))
    assert len(groups) == 1
    assert (groups[0].width, groups[0].height) == (1080, 1080)  # canvas = largest member
    assert {p.key for p in groups[0].presets} == {"square", "thumb"}


def test_each_distinct_ratio_gets_its_own_group():
    groups = group_by_ratio(resolve_sizes(list(PRESETS)))
    # og (40:21), square/thumb (1:1), hero (16:9), story (9:16)
    assert len(groups) == 4


def test_slugify():
    assert slugify("Hello, World! AI & ML") == "hello-world-ai-ml"
    assert slugify("") == "image"
    assert slugify("!!!") == "image"
    assert len(slugify("x" * 200)) <= 40


# ---------- extract_svg ----------

def test_extract_from_fenced_reply():
    reply = f"Here you go:\n```svg\n{SVG_OPEN}<rect/></svg>\n```\nEnjoy!"
    assert extract_svg(reply).startswith("<svg") and extract_svg(reply).endswith("</svg>")


def test_extract_from_bare_reply_with_chatter():
    assert extract_svg(f"sure {SVG_OPEN}</svg> done").endswith("</svg>")


def test_extract_fails_without_svg_or_when_truncated():
    with pytest.raises(SvgError):
        extract_svg("no image here")
    with pytest.raises(SvgError):
        extract_svg(f"{SVG_OPEN}<rect/>")  # cut off before </svg>


# ---------- sanitize_svg ----------

def _clean(body: str, w: int = 1200, h: int = 630):
    return sanitize_svg(f"{SVG_OPEN}{body}</svg>", w, h)


def test_script_and_foreignobject_stripped():
    out, warnings = _clean("<script>alert(1)</script><foreignObject><div/></foreignObject><rect/>")
    assert "script" not in out.lower() and "foreignobject" not in out.lower()
    assert "<rect" in out
    assert warnings and "script" in warnings[0]


def test_event_handlers_stripped():
    out, _ = _clean('<rect onclick="x()" onload="y()" fill="red"/>')
    assert "onclick" not in out and "onload" not in out and 'fill="red"' in out


def test_external_href_stripped_internal_kept():
    body = (
        '<defs><linearGradient id="g"/></defs>'
        '<use href="#g"/><a href="https://evil.example/x"><rect/></a>'
        '<use xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="http://evil.example/y"/>'
    )
    out, _ = _clean(body)
    assert 'href="#g"' in out
    assert "evil.example" not in out


def test_image_tag_and_external_css_urls_stripped():
    out, _ = _clean(
        '<image href="data:image/png;base64,AAAA"/>'
        '<rect style="fill:url(http://evil.example/p)"/>'
        '<rect fill="url(#ok)"/>'
        '<style>@import url(http://evil.example/a.css); rect{fill:red}</style>'
    )
    assert "<image" not in out and "evil.example" not in out and "@import" not in out
    assert 'fill="url(#ok)"' in out


def test_canvas_size_forced():
    out, _ = sanitize_svg('<svg xmlns="http://www.w3.org/2000/svg" width="5" height="5"><rect/></svg>', 1200, 630)
    assert 'viewBox="0 0 1200 630"' in out and 'width="1200"' in out and 'height="630"' in out


def test_invalid_xml_and_wrong_root_rejected():
    with pytest.raises(SvgError):
        sanitize_svg("<svg><rect></svg>", 10, 10)
    with pytest.raises(SvgError):
        sanitize_svg("<html xmlns='http://www.w3.org/1999/xhtml'/>", 10, 10)


def test_entity_expansion_rejected():
    bomb = (
        '<?xml version="1.0"?><!DOCTYPE svg [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;">]>'
        '<svg xmlns="http://www.w3.org/2000/svg"><text>&b;</text></svg>'
    )
    with pytest.raises(SvgError):
        sanitize_svg(bomb, 10, 10)


# ---------- animation ----------

from svg_gen import build_system_prompt, count_animations  # noqa: E402
from video import clamp_duration, capture_size, frame_times, resolve_formats  # noqa: E402

ANIM_BODY = (
    '<circle r="5"><animate attributeName="r" values="5;9;5" dur="4s" repeatCount="indefinite"/></circle>'
    '<rect><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="4s" repeatCount="indefinite"/></rect>'
)


def test_static_mode_strips_animation():
    out, warnings = _clean(ANIM_BODY)
    assert "<animate" not in out and count_animations(out) == 0
    assert warnings


def test_animation_mode_keeps_smil_and_keyframes():
    out, warnings = sanitize_svg(
        f"{SVG_OPEN}{ANIM_BODY}<style>@keyframes spin{{to{{transform:rotate(360deg)}}}}</style></svg>", 100, 100, allow_animation=True
    )
    assert "<animate" in out and "animateTransform" in out and "@keyframes" in out
    assert count_animations(out) == 3
    assert not warnings


def test_animation_mode_still_strips_dangerous_things():
    body = (
        '<script>x()</script>'
        '<a><animate attributeName="href" values="https://evil.example/a;#b" dur="1s"/></a>'
        '<rect><set attributeName="fill" to="url(http://evil.example/p)" begin="0s"/></rect>'
        '<rect onclick="x()"/>'
    )
    out, _ = sanitize_svg(f"{SVG_OPEN}{body}</svg>", 100, 100, allow_animation=True)
    assert "script" not in out and "evil.example" not in out and "onclick" not in out


def test_animation_prompt_mentions_loop_and_duration():
    assert "6 seconds" in build_system_prompt(True, 6.0)
    assert "animation" in build_system_prompt(False).lower() and "still image" in build_system_prompt(False)


def test_duration_clamped():
    assert clamp_duration(None) == 4.0
    assert clamp_duration(0.1) == 1.0
    assert clamp_duration(99) == 10.0
    assert clamp_duration("nope") == 4.0


def test_formats():
    assert resolve_formats(None) == ["gif", "mp4"]
    assert resolve_formats(["MP4", "mp4"]) == ["mp4"]
    with pytest.raises(ValueError):
        resolve_formats(["webm"])


def test_frame_times_and_capture_size():
    t = frame_times(4)
    assert len(t) == 60 and t[0] == 0 and t[-1] < 4
    assert capture_size(1920, 1080) == (1280, 720)
    assert capture_size(1080, 1920) == (720, 1280)
    assert capture_size(512, 512) == (512, 512)
