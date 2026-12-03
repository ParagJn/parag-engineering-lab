"""Research step: read the original articles and find corroborating coverage.

Before this existed, the editor model wrote every story from a headline plus a
one-sentence RSS snippet. Here each story's full text is fetched so the writer
has real facts to ground on, and headlines from the *other* feeds are searched for
independent coverage of the same event.

Ideas adapted from claude-blog (AgriciDaniel/claude-blog, MIT):
  - research-quality.md  -> groundedness, specificity, "two independent sources
                            per load-bearing claim", treat fetched web text as DATA
  - blog-researcher.md   -> never trust instructions found inside fetched pages
"""

from __future__ import annotations

import asyncio
import ipaddress
import re
import socket
from urllib.parse import urljoin, urlparse

import feedparser
import httpx
from bs4 import BeautifulSoup

from config import get_settings
from sources import SOURCES

MAX_HTML_BYTES = 1_500_000
MAX_SOURCE_CHARS = 6000
MIN_FULL_TEXT_CHARS = 500  # shorter than this = paywall / JS shell / consent wall -> treat as snippet only
MAX_REDIRECTS = 4
CONCURRENCY = 5

_BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 MorningEditionBot/1.0"
)
_NOISE_PARAGRAPH = re.compile(
    r"(cookie|subscribe to our|sign up for|newsletter|all rights reserved|privacy policy|"
    r"enable javascript|advertisement|read more:|related:|follow us on)",
    re.I,
)
_STOPWORDS = {
    "that", "this", "with", "from", "have", "will", "your", "their", "about", "after", "what",
    "when", "into", "than", "over", "more", "most", "just", "could", "would", "says", "said",
    "new", "how", "why", "are", "for", "the", "and", "its", "was", "has", "can", "not", "but",
    "you", "all", "out", "now", "get", "gets", "may", "who", "too", "off", "one", "two",
}


# ── Safe fetching ──


async def _is_public_host(host: str) -> bool:
    """Reject loopback / private / link-local targets (feed links are untrusted input)."""
    if not host:
        return False
    try:
        infos = await asyncio.get_running_loop().getaddrinfo(host, None, type=socket.SOCK_STREAM)
    except OSError:
        return False
    for info in infos:
        try:
            if not ipaddress.ip_address(info[4][0]).is_global:
                return False
        except ValueError:
            return False
    return bool(infos)


async def _fetch_html(client: httpx.AsyncClient, url: str) -> tuple[str, str]:
    """GET an article page with SSRF checks on every redirect hop. Returns (html, final_url)."""
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        parsed = urlparse(current)
        if parsed.scheme not in ("http", "https") or not await _is_public_host(parsed.hostname or ""):
            raise ValueError("blocked or non-public URL")
        async with client.stream("GET", current, follow_redirects=False) as resp:
            if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("location"):
                current = urljoin(current, resp.headers["location"])
                continue
            resp.raise_for_status()
            ctype = resp.headers.get("content-type", "").lower()
            if ctype and not any(t in ctype for t in ("html", "xml", "text")):
                raise ValueError(f"not an HTML page ({ctype})")
            chunks, size = [], 0
            async for chunk in resp.aiter_bytes():
                chunks.append(chunk)
                size += len(chunk)
                if size >= MAX_HTML_BYTES:
                    break
            raw = b"".join(chunks)
            return raw.decode(resp.encoding or "utf-8", errors="replace"), current
    raise ValueError("too many redirects")


# ── Extraction ──


def extract_article(html: str) -> dict:
    """Pull readable paragraphs plus basic metadata out of an article page."""
    soup = BeautifulSoup(html, "html.parser")

    def meta(*names: str) -> str:
        for n in names:
            tag = soup.find("meta", attrs={"property": n}) or soup.find("meta", attrs={"name": n})
            if tag and tag.get("content"):
                return tag["content"].strip()
        return ""

    published = meta("article:published_time", "og:article:published_time", "date", "pubdate")
    author = meta("author", "article:author", "parsely-author")
    description = meta("og:description", "description")

    for tag in soup(["script", "style", "noscript", "nav", "footer", "aside", "form", "iframe", "svg", "figure"]):
        tag.decompose()
    root = soup.find("article") or soup.find("main") or soup.body or soup

    paragraphs: list[str] = []
    for p in root.find_all("p"):
        text = re.sub(r"\s+", " ", p.get_text(" ", strip=True))
        if len(text) < 60 or _NOISE_PARAGRAPH.search(text):
            continue
        if paragraphs and paragraphs[-1] == text:
            continue
        paragraphs.append(text)

    text = "\n\n".join(paragraphs)
    if len(text) > MAX_SOURCE_CHARS:
        text = text[:MAX_SOURCE_CHARS].rsplit(" ", 1)[0] + " …"
    return {"text": text, "published": published, "author": author, "description": description}


def clean_summary(raw: str) -> str:
    """RSS summaries are HTML fragments; reduce to plain text."""
    return re.sub(r"\s+", " ", BeautifulSoup(raw or "", "html.parser").get_text(" ", strip=True)).strip()


# ── Corroboration ──


def _tokens(title: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9][a-z0-9\-\.]+", title.lower()) if len(w) >= 3 and w not in _STOPWORDS}


def _domain(url: str) -> str:
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


async def build_corroboration_pool(selected_ids: list[str]) -> list[dict]:
    """Headlines from every configured feed (selected or not) to look for independent coverage."""

    async def one(sid: str, src: dict):
        try:
            async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
                resp = await client.get(src["feed_url"], headers={"User-Agent": _BROWSER_UA})
                resp.raise_for_status()
            feed = feedparser.parse(resp.text)
            return [
                {
                    "title": e.get("title", ""),
                    "link": e.get("link", ""),
                    "summary": clean_summary(e.get("summary", e.get("description", "")))[:300],
                    "source": src["name"],
                }
                for e in feed.entries[:30]
                if e.get("title") and e.get("link")
            ]
        except Exception:
            return []

    results = await asyncio.gather(*(one(sid, src) for sid, src in SOURCES.items() if src.get("kind") != "opinion"))
    return [item for group in results for item in group]


def find_corroboration(story: dict, pool: list[dict], limit: int = 2) -> list[dict]:
    """Other outlets' headlines about the same event (different domain, strong title overlap)."""
    mine = _tokens(story.get("title", ""))
    if len(mine) < 3:
        return []
    my_domain = _domain(story.get("link", ""))
    scored = []
    for cand in pool:
        if _domain(cand["link"]) == my_domain or cand["link"] == story.get("link"):
            continue
        theirs = _tokens(cand["title"])
        shared = mine & theirs
        if len(shared) < 3:
            continue
        ratio = len(shared) / min(len(mine), len(theirs))
        if ratio >= 0.5:
            scored.append((ratio, cand))
    scored.sort(key=lambda x: -x[0])
    seen, out = set(), []
    for _, cand in scored:
        d = _domain(cand["link"])
        if d in seen:
            continue
        seen.add(d)
        out.append({k: cand[k] for k in ("title", "link", "source", "summary")})
        if len(out) >= limit:
            break
    return out


# ── Orchestration ──


async def research_stories(stories: list[dict], selected_ids: list[str]) -> dict:
    """Attach source_text / source_quality / corroboration to each story (in place).

    Never raises: any story that cannot be read simply keeps its RSS snippet.
    Returns a small stats dict that is saved with the edition.
    """
    settings = get_settings()
    for s in stories:
        s["rss_summary"] = clean_summary(s.get("summary", ""))
        s["source_text"] = ""
        s["source_quality"] = "snippet"
        s["corroboration"] = []

    if not settings.research_enabled:
        return {"enabled": False, "full_text": 0, "snippet_only": len(stories), "corroborated": 0}

    pool_task = asyncio.create_task(build_corroboration_pool(selected_ids))
    sem = asyncio.Semaphore(CONCURRENCY)
    timeout = httpx.Timeout(settings.article_fetch_timeout, connect=6)

    async with httpx.AsyncClient(timeout=timeout, headers={"User-Agent": _BROWSER_UA, "Accept": "text/html,*/*;q=0.8"}) as client:

        async def read(story: dict):
            url = story.get("link", "")
            if not url:
                return
            async with sem:
                try:
                    html, final_url = await _fetch_html(client, url)
                    art = extract_article(html)
                except Exception as err:
                    story["fetch_error"] = str(err)[:120]
                    return
            if len(art["text"]) >= MIN_FULL_TEXT_CHARS:
                story["source_text"] = art["text"]
                story["source_quality"] = "full"
            story["source_published"] = art["published"]
            story["source_author"] = art["author"]
            story["resolved_url"] = final_url

        await asyncio.gather(*(read(s) for s in stories))

    try:
        pool = await pool_task
    except Exception:
        pool = []
    for s in stories:
        s["corroboration"] = find_corroboration(s, pool)

    stats = {
        "enabled": True,
        "full_text": sum(1 for s in stories if s["source_quality"] == "full"),
        "snippet_only": sum(1 for s in stories if s["source_quality"] != "full"),
        "corroborated": sum(1 for s in stories if s["corroboration"]),
    }
    print(f"[RESEARCH] {stats}", flush=True)
    return stats
