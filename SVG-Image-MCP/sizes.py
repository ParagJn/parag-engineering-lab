"""Size presets, grouping by aspect ratio, and filename slugs."""

import re
from dataclasses import dataclass
from math import gcd


@dataclass(frozen=True)
class Preset:
    key: str
    width: int
    height: int
    use: str

    @property
    def ratio(self) -> tuple[int, int]:
        g = gcd(self.width, self.height)
        return self.width // g, self.height // g


PRESETS: dict[str, Preset] = {
    p.key: p
    for p in (
        Preset("og", 1200, 630, "Open Graph / LinkedIn / Twitter link card"),
        Preset("square", 1080, 1080, "Instagram or LinkedIn feed post"),
        Preset("hero", 1920, 1080, "16:9 blog hero or slide background"),
        Preset("story", 1080, 1920, "Vertical story / reel cover"),
        Preset("thumb", 512, 512, "Small square thumbnail or icon"),
    )
}

DEFAULT_SIZES = ["og"]


@dataclass(frozen=True)
class RatioGroup:
    """Presets that share an aspect ratio, so they can be rendered from one SVG."""

    ratio: tuple[int, int]
    width: int  # canvas (viewBox) = the largest preset in the group
    height: int
    presets: tuple[Preset, ...]

    @property
    def key(self) -> str:
        return f"{self.ratio[0]}x{self.ratio[1]}"


def resolve_sizes(sizes: list[str] | None) -> list[Preset]:
    """Validate requested preset keys (order kept, duplicates dropped)."""
    keys = [s.strip().lower() for s in (sizes or DEFAULT_SIZES) if s and s.strip()]
    if not keys:
        keys = list(DEFAULT_SIZES)
    unknown = [k for k in keys if k not in PRESETS]
    if unknown:
        raise ValueError(f"Unknown size preset(s) {unknown}. Available: {sorted(PRESETS)}")
    seen: dict[str, Preset] = {}
    for k in keys:
        seen.setdefault(k, PRESETS[k])
    return list(seen.values())


def group_by_ratio(presets: list[Preset]) -> list[RatioGroup]:
    buckets: dict[tuple[int, int], list[Preset]] = {}
    for p in presets:
        buckets.setdefault(p.ratio, []).append(p)
    groups = []
    for ratio, members in buckets.items():
        biggest = max(members, key=lambda p: p.width)
        groups.append(RatioGroup(ratio, biggest.width, biggest.height, tuple(members)))
    return groups


def slugify(text: str, fallback: str = "image", maxlen: int = 40) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", text or "").strip("-").lower()[:maxlen].strip("-")
    return slug or fallback
