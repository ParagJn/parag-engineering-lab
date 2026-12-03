"""Generate self-contained magazine HTML from curated content."""

import json
from datetime import datetime
from email.utils import parsedate_to_datetime

from config import get_settings


def _iso(value: str, fallback: str) -> str:
    """Best-effort ISO-8601 for RSS / meta dates; falls back to the edition timestamp."""
    value = (value or "").strip()
    if not value:
        return fallback
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).isoformat(timespec="seconds")
    except ValueError:
        pass
    try:
        return parsedate_to_datetime(value).isoformat(timespec="seconds")
    except (TypeError, ValueError):
        return fallback


def _json_ld(data: dict) -> str:
    """Serialise JSON-LD safely for embedding in a <script> tag (no </script> breakout)."""
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


HOT_CSS = """
/* ═══ HOT TAKES THEME ═══ */
body.mode-hot { background: #0b0b0c; }
.mode-hot .cover { background: #070707; }
.mode-hot .cover::before {
  background: radial-gradient(circle at 25% 35%, rgba(239,68,68,0.28), transparent 50%),
              radial-gradient(circle at 75% 65%, rgba(249,115,22,0.22), transparent 50%);
  animation: flicker 6s ease-in-out infinite;
}
@keyframes flicker { 0%,100% { opacity: 1; transform: translate(0,0); } 45% { opacity: .75; } 50% { opacity: 1; transform: translate(1%,-1%); } }
.mode-hot .cover h1 {
  font-family: 'Anton', 'Fraunces', serif;
  font-weight: 400;
  text-transform: uppercase;
  letter-spacing: 0.01em;
  line-height: 0.98;
  background: linear-gradient(180deg, #fff 30%, #fca5a5 70%, #ef4444);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
.mode-hot .cover .tagline { font-style: italic; opacity: .8; }
.mode-hot .cover .source-badge { border-color: #ef4444; color: #fecaca; background: rgba(239,68,68,0.12); }
.mode-hot .cover .meta { display: block; margin-bottom: 1rem; }
.hot-stamp {
  display: table; margin: 0 auto 1.6rem; padding: .35rem 1rem;
  border: 2px solid #ef4444; color: #ef4444; font-weight: 800; font-size: .8rem;
  letter-spacing: .35em; text-transform: uppercase; transform: rotate(-3deg);
}
.mode-hot .toc { background: #111113; }
.mode-hot .toc-heading { color: #ef4444; border-bottom-color: #27272a; font-family: 'Anton', 'Fraunces', serif; font-weight: 400; }
.mode-hot .toc-item { border-bottom-color: #1c1c1f; }
.mode-hot .toc-item:hover { background: #1a1a1d; }
.mode-hot .toc-cat { color: #71717a; }
.mode-hot .toc-headline { color: #fafafa; }
.mode-hot .toc-item:hover .toc-arrow { color: #ef4444; }
.mode-hot .headline { font-family: 'Anton', 'Fraunces', serif; font-weight: 400; text-transform: uppercase; letter-spacing: .005em; line-height: 1.02; }
.mode-hot .footer { background: #000; }
.mode-hot .back-to-top:hover { background: #ef4444; box-shadow: 0 6px 25px rgba(239,68,68,0.45); }

/* heat meter */
.heat { display: flex; align-items: center; gap: .6rem; margin-bottom: 1.2rem; font-size: .72rem; font-weight: 800; letter-spacing: .2em; text-transform: uppercase; }
.heat-bars { display: inline-flex; gap: 4px; }
.heat-bars i { display: block; width: 22px; height: 8px; border-radius: 2px; background: currentColor; opacity: .18; }
.heat-bars i.on { opacity: 1; background: linear-gradient(90deg, #f59e0b, #ef4444); }

/* claim vs pushback */
.debate { display: grid; grid-template-columns: 1fr 1fr; gap: 0; margin: 2rem 0; border: 2px solid currentColor; }
.debate > div { padding: 1.2rem 1.4rem; }
.debate .d-label { font-size: .7rem; font-weight: 800; letter-spacing: .25em; text-transform: uppercase; margin-bottom: .5rem; opacity: .75; }
.debate .d-text { font-size: 1.02rem; line-height: 1.5; font-weight: 500; }
.debate .d-claim { border-right: 2px solid currentColor; }
.debate .d-claim .d-label { color: #ef4444; opacity: 1; }
.debate .d-push .d-label { color: #0ea5e9; opacity: 1; }
@media (max-width: 640px) { .debate { grid-template-columns: 1fr; } .debate .d-claim { border-right: 0; border-bottom: 2px solid currentColor; } }

/* new spread styles */
.spread-inferno { background: radial-gradient(ellipse at 20% 0%, #7f1d1d 0%, #1c0606 55%, #0a0303 100%); color: #fef2f2; }
.spread-inferno .headline { color: #fff; text-shadow: 0 0 40px rgba(239,68,68,.45); }
.spread-inferno .category-label { color: #f87171; }
.spread-inferno .pull-quote { border-color: #ef4444; color: #fecaca; }
.spread-inferno .numeral { color: #ef4444; opacity: .22; }
.spread-inferno .read-more { color: #fca5a5; }

.spread-tabloid { background: #fde047; color: #0a0a0a; background-image: repeating-linear-gradient(-45deg, rgba(0,0,0,.05) 0 14px, transparent 14px 28px); }
.spread-tabloid .headline { color: #0a0a0a; }
.spread-tabloid .category-label { background: #0a0a0a; color: #fde047; display: inline-block; padding: .35rem .8rem; }
.spread-tabloid .pull-quote { border-color: #0a0a0a; background: rgba(255,255,255,.55); padding: 1.6rem 1.4rem; }
.spread-tabloid .numeral { color: #0a0a0a; opacity: .12; }
.spread-tabloid .read-more { color: #0a0a0a; }

.spread-verdict { background: #fafaf9; color: #18181b; border-top: 10px solid #dc2626; border-bottom: 10px solid #dc2626; }
.spread-verdict .headline { color: #991b1b; }
.spread-verdict .category-label { color: #dc2626; border-bottom: 2px solid #dc2626; display: inline-block; padding-bottom: .3rem; }
.spread-verdict .pull-quote { border-color: #dc2626; }
.spread-verdict .numeral { color: #dc2626; opacity: .12; }
.spread-verdict .read-more { color: #991b1b; }

.spread-ink { background: #f5f5f4; color: #0a0a0a; }
.spread-ink .headline { font-size: clamp(2.6rem, 6.5vw, 5.2rem); }
.spread-ink .category-label { color: #0a0a0a; border-top: 4px solid #0a0a0a; padding-top: .6rem; }
.spread-ink .pull-quote { border-color: #0a0a0a; font-style: normal; font-weight: 700; }
.spread-ink .numeral { color: #0a0a0a; opacity: .08; }
.spread-ink .read-more { color: #0a0a0a; }

.spread-ember { background: linear-gradient(160deg, #1c1917 0%, #292524 60%, #431407 100%); color: #fafaf9; }
.spread-ember .headline { color: #fdba74; }
.spread-ember .category-label { color: #fb923c; }
.spread-ember .pull-quote { border-color: #f97316; color: #fed7aa; }
.spread-ember .numeral { color: #f97316; opacity: .2; }
.spread-ember .read-more { color: #fdba74; }
"""


def generate_magazine_html(magazine_data: dict, source_name: str, page_url: str = "", mode: str = "standard") -> str:
    """Generate a complete self-contained HTML magazine.

    `page_url` is the live URL of this edition (blank until PUBLIC_BASE_URL is configured);
    it feeds canonical, og:url and the schema.org graph.
    """
    settings = get_settings()
    hot = mode == "hot"
    site_name = settings.site_name or "Morning Edition"
    og_image = settings.og_image_url.strip()
    page_url = (page_url or "").strip()

    title = magazine_data.get("magazine_title", "Hot Takes" if hot else "Morning Edition")
    tagline = magazine_data.get("edition_tagline", "The loudest arguments in tech" if hot else "Your daily tech briefing")
    seo_desc = magazine_data.get("seo_description", f"{title} — {tagline}. AI-curated tech news from {source_name}.")
    seo_keywords = magazine_data.get("seo_keywords", "tech news, AI, software engineering, developer tools, cybersecurity")
    stories = magazine_data.get("stories", [])
    now = datetime.now()
    date_str = now.strftime("%A, %B %d, %Y")
    iso_date = now.astimezone().isoformat(timespec="seconds")
    seo_title = magazine_data.get("seo_title") or title
    page_title = f"{seo_title} | {site_name}"
    keyword_list = [k.strip() for k in str(seo_keywords).split(",") if k.strip()]

    spreads_html = ""
    for i, story in enumerate(stories):
        spreads_html += _render_spread(story, i, hot)

    # Build Table of Contents
    toc_items = ""
    for i, story in enumerate(stories):
        cat = _esc(story.get("category_label", "TECH"))
        headline = _esc(story.get("headline", "Untitled"))
        numeral = _esc(story.get("numeral", f"{i+1:02d}"))
        style = story.get("spread_style", "editorial")
        style_colors = {
            "hero": "#6366f1", "midnight": "#818cf8", "rose_alert": "#e11d48",
            "terminal": "#4ade80", "academic": "#a16207", "big_stat": "#818cf8",
            "blueprint": "#2563eb", "neon": "#e879f9", "editorial": "#dc2626",
            "sunset": "#92400e", "inferno": "#ef4444", "tabloid": "#facc15", "verdict": "#dc2626",
            "ink": "#e5e5e5", "ember": "#fb923c",
        }
        accent = style_colors.get(style, "#6366f1")
        toc_items += f"""
      <a href="#story-{i}" class="toc-item">
        <span class="toc-numeral" style="color:{accent}">{numeral}</span>
        <span class="toc-text">
          <span class="toc-cat">{cat}</span>
          <span class="toc-headline">{headline}</span>
        </span>
        <span class="toc-arrow">→</span>
      </a>"""

    # Build JSON-LD structured data (@graph: publisher, edition page, one NewsArticle per story)
    publisher = {"@type": "Organization", "@id": (page_url.rsplit("/", 1)[0] + "/#publisher") if page_url else "#publisher", "name": site_name}
    article_nodes = []
    for i, story in enumerate(stories):
        node = {
            "@type": "NewsArticle",
            "headline": story.get("headline", "Untitled"),
            "description": story.get("summary") or story.get("deck", ""),
            "articleSection": story.get("category_label", "Technology"),
            "datePublished": _iso(story.get("source_published", ""), iso_date),
            "dateModified": iso_date,
            "inLanguage": "en",
            "author": {"@type": "Organization", "name": f"{site_name} Editorial (AI-assisted)"},
            "publisher": {"@id": publisher["@id"]},
            "position": i + 1,
        }
        if page_url:
            node["@id"] = f"{page_url}#story-{i}"
            node["url"] = f"{page_url}#story-{i}"
            node["mainEntityOfPage"] = {"@type": "WebPage", "@id": page_url}
        if og_image:
            node["image"] = [og_image]
        cites = [src["url"] for src in story.get("sources", []) if src.get("url")] or (
            [story["original_url"]] if story.get("original_url") else []
        )
        if cites:
            node["isBasedOn"] = cites[0]
            node["citation"] = cites
        article_nodes.append(node)

    page_node = {
        "@type": "CollectionPage",
        "name": seo_title,
        "description": seo_desc,
        "datePublished": iso_date,
        "dateModified": iso_date,
        "inLanguage": "en",
        "publisher": {"@id": publisher["@id"]},
        "keywords": ", ".join(keyword_list),
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(article_nodes),
            "itemListElement": [{"@type": "ListItem", "position": n["position"], "item": n} for n in article_nodes],
        },
    }
    if page_url:
        page_node["@id"] = page_url
        page_node["url"] = page_url
    if og_image:
        page_node["image"] = og_image
    graph = [publisher, page_node]
    if page_url:
        base = page_url.rsplit("/", 1)[0]
        graph.append({
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": site_name, "item": base + "/"},
                {"@type": "ListItem", "position": 2, "name": f"{title} — {date_str}", "item": page_url},
            ],
        })
    jsonld = _json_ld({"@context": "https://schema.org", "@graph": graph})

    canonical_tag = f'<link rel="canonical" href="{_esc_attr(page_url)}">' if page_url else ""
    og_url_tag = f'<meta property="og:url" content="{_esc_attr(page_url)}">' if page_url else ""
    og_image_tags = (
        f'<meta property="og:image" content="{_esc_attr(og_image)}">\n'
        f'<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
        f'<meta property="og:image:alt" content="{_esc_attr(title)} — {_esc_attr(site_name)}">\n'
        f'<meta name="twitter:image" content="{_esc_attr(og_image)}">'
        if og_image else ""
    )
    article_tags = "\n".join(f'<meta property="article:tag" content="{_esc_attr(k)}">' for k in keyword_list[:12])

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{_esc(page_title)}</title>

<!-- SEO Meta -->
<meta name="description" content="{_esc_attr(seo_desc)}">
<meta name="keywords" content="{_esc_attr(seo_keywords)}">
<meta name="author" content="{_esc_attr(site_name)} Editorial (AI-assisted)">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<meta name="generator" content="Morning Edition AI Magazine Generator">
{canonical_tag}

<!-- Open Graph / Facebook -->
<meta property="og:type" content="article">
<meta property="og:title" content="{_esc_attr(seo_title)}">
<meta property="og:description" content="{_esc_attr(seo_desc)}">
<meta property="og:site_name" content="{_esc_attr(site_name)}">
{og_url_tag}
{og_image_tags}
<meta property="og:locale" content="en_US">
<meta property="article:published_time" content="{iso_date}">
<meta property="article:section" content="Technology">
<meta property="article:modified_time" content="{iso_date}">
{article_tags}

<!-- Twitter Card -->
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{_esc_attr(seo_title)}">
<meta name="twitter:description" content="{_esc_attr(seo_desc)}">

<!-- JSON-LD Structured Data -->
<script type="application/ld+json">
{jsonld}
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,100..900;1,9..144,100..900&family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;700&family=Anton&display=swap" rel="stylesheet">
<style>
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html {{ scroll-behavior: smooth; font-size: 18px; }}
body {{ font-family: 'Inter', sans-serif; overflow-x: hidden; }}

.cover {{
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  background: #0a0a0a;
  color: #fff;
  text-align: center;
  padding: 4rem 2rem;
  position: relative;
  overflow: hidden;
}}
.cover::before {{
  content: '';
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(circle at 30% 40%, rgba(99,102,241,0.15), transparent 50%),
              radial-gradient(circle at 70% 60%, rgba(244,63,94,0.1), transparent 50%);
  animation: drift 20s ease-in-out infinite;
}}
@keyframes drift {{
  0%, 100% {{ transform: translate(0, 0) rotate(0deg); }}
  50% {{ transform: translate(2%, -2%) rotate(1deg); }}
}}
.cover-content {{ position: relative; z-index: 1; max-width: 900px; }}
.cover h1 {{
  font-family: 'Fraunces', serif;
  font-size: clamp(3rem, 8vw, 7rem);
  font-weight: 900;
  line-height: 1.05;
  letter-spacing: -0.03em;
  margin-bottom: 1rem;
}}
.cover .tagline {{
  font-size: clamp(1.2rem, 2.5vw, 1.8rem);
  opacity: 0.7;
  font-weight: 300;
  margin-bottom: 2rem;
}}
.cover .meta {{
  font-size: 1rem;
  opacity: 0.5;
  text-transform: uppercase;
  letter-spacing: 0.2em;
}}
.cover .source-badge {{
  display: inline-block;
  margin-top: 1.5rem;
  padding: 0.5rem 1.5rem;
  border: 1px solid rgba(255,255,255,0.3);
  border-radius: 100px;
  font-size: 0.9rem;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}}

/* === SPREAD BASE === */
.spread {{
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 6rem 2rem;
  position: relative;
}}
.spread-inner {{
  max-width: 900px;
  margin: 0 auto;
  width: 100%;
}}
.category-label {{
  font-size: 0.85rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.25em;
  margin-bottom: 1.5rem;
}}
.numeral {{
  font-family: 'Fraunces', serif;
  font-size: clamp(4rem, 10vw, 8rem);
  font-weight: 900;
  opacity: 0.12;
  position: absolute;
  top: 2rem;
  right: 3rem;
  line-height: 1;
}}
.headline {{
  font-family: 'Fraunces', serif;
  font-size: clamp(2.2rem, 5vw, 4rem);
  font-weight: 800;
  line-height: 1.1;
  letter-spacing: -0.02em;
  margin-bottom: 0.8rem;
}}
.deck {{
  font-size: clamp(1.1rem, 2vw, 1.4rem);
  font-weight: 300;
  opacity: 0.75;
  margin-bottom: 2.5rem;
  line-height: 1.4;
}}
.body p {{
  font-size: clamp(1.05rem, 1.5vw, 1.2rem);
  line-height: 1.8;
  margin-bottom: 1.2rem;
}}
.pull-quote {{
  font-family: 'Fraunces', serif;
  font-size: clamp(1.4rem, 3vw, 2rem);
  font-style: italic;
  font-weight: 400;
  line-height: 1.4;
  padding: 2rem 0;
  margin: 2rem 0;
  border-top: 3px solid currentColor;
  border-bottom: 1px solid currentColor;
  opacity: 0.9;
}}
.summary {{
  font-size: clamp(1.05rem, 1.6vw, 1.25rem);
  line-height: 1.6;
  padding-left: 1rem;
  margin-bottom: 1.8rem;
  border-left: 3px solid currentColor;
}}
.aux-block {{ margin: 1.5rem 0; }}
.aux-label {{
  font-family: 'Inter', sans-serif;
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.2em;
  opacity: 0.7;
  margin-bottom: 0.6rem;
}}
.aux-block ol, .aux-block ul {{ padding-left: 1.3rem; line-height: 1.6; font-size: 1rem; }}
.aux-block li {{ margin-bottom: 0.35rem; }}
.aux-block a {{ color: inherit; text-underline-offset: 3px; }}
.src-role {{ opacity: 0.6; font-size: 0.85em; }}
.read-more {{
  display: inline-block;
  margin-top: 1.5rem;
  font-weight: 600;
  font-size: 0.95rem;
  text-decoration: none;
  text-transform: uppercase;
  letter-spacing: 0.15em;
  padding: 0.7rem 1.5rem;
  border: 2px solid currentColor;
  transition: all 0.3s;
}}
.read-more:hover {{ opacity: 0.7; }}
.flag-badge {{
  display: inline-block;
  padding: 0.3rem 0.8rem;
  background: #f43f5e;
  color: white;
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.15em;
  border-radius: 3px;
  margin-bottom: 1rem;
  animation: pulse 2s ease-in-out infinite;
}}
@keyframes pulse {{
  0%, 100% {{ opacity: 1; }}
  50% {{ opacity: 0.7; }}
}}

/* === SPREAD STYLES === */
.spread-hero {{
  background: #fafaf9;
  color: #1a1a1a;
}}
.spread-hero .category-label {{ color: #6366f1; }}
.spread-hero .read-more {{ color: #1a1a1a; }}

.spread-midnight {{
  background: #0f172a;
  color: #e2e8f0;
}}
.spread-midnight .category-label {{ color: #818cf8; }}
.spread-midnight .numeral {{ color: #334155; opacity: 0.3; }}
.spread-midnight .read-more {{ color: #e2e8f0; }}

.spread-rose_alert {{
  background: #fff1f2;
  color: #1a1a1a;
  border-left: 8px solid #f43f5e;
}}
.spread-rose_alert .category-label {{ color: #e11d48; }}
.spread-rose_alert .pull-quote {{ border-color: #f43f5e; }}
.spread-rose_alert .numeral {{ color: #f43f5e; opacity: 0.15; }}
.spread-rose_alert .read-more {{ color: #e11d48; }}

.spread-terminal {{
  background: #0a0a0a;
  color: #4ade80;
  font-family: 'JetBrains Mono', monospace;
}}
.spread-terminal .headline {{
  font-family: 'JetBrains Mono', monospace;
  font-size: clamp(1.8rem, 4vw, 3rem);
}}
.spread-terminal .headline::before {{ content: '> '; opacity: 0.5; }}
.spread-terminal .body p {{ font-family: 'JetBrains Mono', monospace; font-size: 1rem; }}
.spread-terminal .pull-quote {{ border-color: #4ade80; font-family: 'JetBrains Mono', monospace; }}
.spread-terminal .category-label {{ color: #22d3ee; }}
.spread-terminal .numeral {{ color: #4ade80; }}
.spread-terminal .read-more {{ color: #4ade80; }}

.spread-academic {{
  background: #fef9ef;
  color: #292524;
}}
.spread-academic .body p:first-child::first-letter {{
  font-family: 'Fraunces', serif;
  font-size: 4.5rem;
  font-weight: 900;
  float: left;
  line-height: 0.8;
  margin-right: 0.5rem;
  margin-top: 0.1rem;
  color: #78716c;
}}
.spread-academic .category-label {{ color: #a16207; }}
.spread-academic .pull-quote {{ border-color: #d6d3d1; font-style: italic; }}
.spread-academic .read-more {{ color: #292524; }}

.spread-big_stat {{
  background: #1e1b4b;
  color: #e0e7ff;
  text-align: center;
}}
.spread-big_stat .spread-inner {{ text-align: center; }}
.spread-big_stat .headline {{ font-size: clamp(2.5rem, 6vw, 5rem); }}
.spread-big_stat .pull-quote {{
  font-size: clamp(3rem, 8vw, 6rem);
  font-weight: 900;
  font-style: normal;
  border: none;
  color: #a5b4fc;
}}
.spread-big_stat .body p {{ text-align: left; max-width: 700px; margin-left: auto; margin-right: auto; }}
.spread-big_stat .category-label {{ color: #818cf8; }}
.spread-big_stat .numeral {{ color: #312e81; opacity: 0.4; }}
.spread-big_stat .read-more {{ color: #e0e7ff; }}

.spread-blueprint {{
  background: #eff6ff;
  color: #1e3a5f;
  border: 2px dashed #93c5fd;
}}
.spread-blueprint .headline {{ color: #1e40af; }}
.spread-blueprint .category-label {{ color: #2563eb; }}
.spread-blueprint .pull-quote {{ border-color: #93c5fd; }}
.spread-blueprint .numeral {{ color: #3b82f6; opacity: 0.15; }}
.spread-blueprint .read-more {{ color: #1e40af; }}

.spread-neon {{
  background: #18181b;
  color: #fafafa;
}}
.spread-neon .headline {{ color: #f0abfc; text-shadow: 0 0 40px rgba(240,171,252,0.3); }}
.spread-neon .category-label {{ color: #22d3ee; text-shadow: 0 0 20px rgba(34,211,238,0.4); }}
.spread-neon .pull-quote {{ border-color: #a855f7; color: #e879f9; }}
.spread-neon .numeral {{ color: #a855f7; opacity: 0.25; }}
.spread-neon .read-more {{ color: #e879f9; }}

.spread-editorial {{
  background: #ffffff;
  color: #171717;
}}
.spread-editorial .pull-quote {{
  font-size: clamp(1.8rem, 4vw, 2.8rem);
  padding: 3rem 0;
  text-align: center;
}}
.spread-editorial .category-label {{ color: #dc2626; }}
.spread-editorial .read-more {{ color: #171717; }}

.spread-sunset {{
  background: linear-gradient(135deg, #fef3c7, #fde68a, #fbbf24, #f59e0b);
  color: #451a03;
}}
.spread-sunset .headline {{ color: #78350f; }}
.spread-sunset .category-label {{ color: #92400e; }}
.spread-sunset .pull-quote {{ border-color: #d97706; }}
.spread-sunset .numeral {{ color: #f59e0b; opacity: 0.2; }}
.spread-sunset .read-more {{ color: #78350f; }}

/* Footer */
.footer {{
  background: #0a0a0a;
  color: #737373;
  text-align: center;
  padding: 4rem 2rem;
  font-size: 0.9rem;
}}
.footer .logo {{ font-family: 'Fraunces', serif; font-size: 1.5rem; color: #fff; margin-bottom: 0.5rem; }}

/* === TABLE OF CONTENTS === */
.toc {{
  background: #fafaf9;
  padding: 5rem 2rem;
  position: relative;
}}
.toc-inner {{
  max-width: 800px;
  margin: 0 auto;
}}
.toc-heading {{
  font-family: 'Fraunces', serif;
  font-size: 1.2rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.25em;
  color: #a8a29e;
  margin-bottom: 2.5rem;
  padding-bottom: 1rem;
  border-bottom: 2px solid #e7e5e4;
}}
.toc-item {{
  display: flex;
  align-items: center;
  gap: 1.2rem;
  padding: 1rem 0;
  border-bottom: 1px solid #f5f5f4;
  text-decoration: none;
  color: inherit;
  transition: all 0.2s;
}}
.toc-item:hover {{
  padding-left: 0.5rem;
  background: #f5f5f4;
  border-radius: 0.5rem;
}}
.toc-numeral {{
  font-family: 'Fraunces', serif;
  font-size: 1.6rem;
  font-weight: 900;
  min-width: 3rem;
  text-align: center;
  opacity: 0.7;
}}
.toc-text {{
  flex: 1;
  min-width: 0;
}}
.toc-cat {{
  display: block;
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.2em;
  color: #a8a29e;
  margin-bottom: 0.2rem;
}}
.toc-headline {{
  display: block;
  font-family: 'Fraunces', serif;
  font-size: 1.15rem;
  font-weight: 700;
  color: #1c1917;
  line-height: 1.3;
}}
.toc-arrow {{
  font-size: 1.2rem;
  color: #d6d3d1;
  transition: transform 0.2s, color 0.2s;
}}
.toc-item:hover .toc-arrow {{
  transform: translateX(4px);
  color: #6366f1;
}}

/* === BACK TO TOP === */
.back-to-top {{
  position: fixed;
  bottom: 2rem;
  right: 2rem;
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: #0a0a0a;
  color: #fff;
  border: none;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.4rem;
  box-shadow: 0 4px 20px rgba(0,0,0,0.2);
  opacity: 0;
  transform: translateY(20px);
  transition: all 0.3s;
  z-index: 999;
}}
.back-to-top.visible {{
  opacity: 1;
  transform: translateY(0);
}}
.back-to-top:hover {{
  background: #6366f1;
  transform: translateY(-2px);
  box-shadow: 0 6px 25px rgba(99,102,241,0.4);
}}
{HOT_CSS if hot else ''}
</style>
</head>
<body class="{'mode-hot' if hot else ''}">

<header>
<section class="cover" role="banner">
  <div class="cover-content">
    {'<div class="hot-stamp">Hot Takes · Opinion &amp; Controversy</div>' if hot else ''}
    <time class="meta" datetime="{iso_date}">{_esc(date_str)}</time>
    <h1>{_esc(title)}</h1>
    <p class="tagline">{_esc(tagline)}</p>
    <div class="source-badge">{"Arguments drawn from" if hot else "Curated from"} {_esc(source_name)}</div>
  </div>
</section>
</header>

<nav class="toc" id="toc">
  <div class="toc-inner">
    <h2 class="toc-heading">{"On Today's Docket" if hot else "In This Edition"}</h2>
    {toc_items}
  </div>
</nav>

<main>
{spreads_html}
</main>

<button class="back-to-top" id="backToTop" onclick="window.scrollTo({{top:0,behavior:'smooth'}})" aria-label="Back to top">↑</button>

<footer class="footer">
  <div class="logo">{_esc(site_name)}</div>
  <p>{'AI-assisted commentary on published opinion pieces. Claims are attributed to their authors, not endorsed. Read the originals and decide for yourself.' if hot else 'AI-assisted editorial, written from the linked original reports. Check the sources listed under each story.'}</p>
  <p style="margin-top:0.5rem;"><time datetime="{iso_date}">{_esc(date_str)}</time></p>
</footer>

<script>
(function() {{
  var btn = document.getElementById('backToTop');
  window.addEventListener('scroll', function() {{
    if (window.scrollY > 600) {{
      btn.classList.add('visible');
    }} else {{
      btn.classList.remove('visible');
    }}
  }});
}})();
</script>

</body>
</html>"""


def _render_spread(story: dict, index: int, hot: bool = False) -> str:
    style = story.get("spread_style", "editorial")
    headline = _esc(story.get("headline", "Untitled"))
    deck = _esc(story.get("deck", ""))
    body = story.get("body", "")
    pull_quote = _esc(story.get("pull_quote", ""))
    category = _esc(story.get("category_label", "TECH"))
    numeral = _esc(story.get("numeral", f"{index+1:02d}"))
    url = story.get("original_url", "#")
    applies = story.get("applies_to_me", False)

    # Convert body paragraphs
    if isinstance(body, str):
        paragraphs = body.split("\n\n") if "\n\n" in body else body.split("\n")
        paragraphs = [p.strip() for p in paragraphs if p.strip()]
    else:
        paragraphs = [str(body)]

    body_html = "\n".join([f"      <p>{_esc(p)}</p>" for p in paragraphs])
    summary = story.get("summary", "")
    summary_html = f'<p class="summary"><strong>The short version:</strong> {_esc(summary)}</p>' if summary else ""

    todo = [t for t in (story.get("what_to_do") or []) if str(t).strip()]
    todo_html = (
        '<div class="aux-block todo"><h3 class="aux-label">Practical takeaways</h3><ol>'
        + "".join(f"<li>{_esc(t)}</li>" for t in todo)
        + "</ol></div>"
        if todo else ""
    )

    if hot:
        todo_html = todo_html.replace("What to do now", "Test it yourself").replace("Practical takeaways", "Test it yourself")

    debate = story.get("debate") or {}
    debate_html = ""
    if hot and isinstance(debate, dict) and debate.get("claim") and debate.get("pushback"):
        debate_html = (
            '<div class="debate">'
            f'<div class="d-claim"><div class="d-label">The claim</div><div class="d-text">{_esc(debate["claim"])}</div></div>'
            f'<div class="d-push"><div class="d-label">The pushback</div><div class="d-text">{_esc(debate["pushback"])}</div></div>'
            "</div>"
        )
    heat_html = ""
    if hot:
        try:
            heat = max(1, min(5, int(story.get("heat", 3))))
        except (TypeError, ValueError):
            heat = 3
        bars = "".join(f'<i class="{"on" if n < heat else ""}"></i>' for n in range(5))
        heat_html = f'<div class="heat" aria-label="Heat {heat} of 5"><span>Heat</span><span class="heat-bars">{bars}</span></div>'

    sources = [x for x in (story.get("sources") or []) if x.get("url")]
    if len(sources) > 1 or (sources and story.get("source_quality") == "full"):
        items = "".join(
            f'<li><a href="{_esc_attr(x["url"])}" target="_blank" rel="noopener noreferrer">{_esc(x.get("name", "Source"))}</a>'
            f'{" <span class=\"src-role\">· also reported</span>" if x.get("role") == "corroborating" else ""}</li>'
            for x in sources
        )
        sources_html = f'<div class="aux-block sources"><h3 class="aux-label">Sources</h3><ul>{items}</ul></div>'
    else:
        sources_html = ""

    flag_html = '<div class="flag-badge">⚡ Applies to You</div>' if applies else ""

    return f"""
<article class="spread spread-{style}" id="story-{index}">
  <div class="numeral" aria-hidden="true">{numeral}</div>
  <div class="spread-inner">
    {flag_html}
    <div class="category-label">{category}</div>
    {heat_html}
    <h2 class="headline">{headline}</h2>
    <p class="deck">{deck}</p>
    {summary_html}
    <div class="body">
{body_html}
    </div>
    {debate_html}
    <blockquote class="pull-quote">"{pull_quote}"</blockquote>
    {todo_html}
    {sources_html}
    <a href="{_esc_attr(url)}" target="_blank" rel="noopener noreferrer" class="read-more">Read Original →</a>
  </div>
</article>
"""


def _esc(text: str) -> str:
    """Escape HTML entities."""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _esc_attr(text: str) -> str:
    """Escape for HTML attributes."""
    return _esc(text).replace("'", "&#39;")
