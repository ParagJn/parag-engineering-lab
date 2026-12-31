"""Morning Edition — FastAPI Backend."""

import os
import json
import re
from datetime import datetime

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response
from pydantic import BaseModel

# Load .env from project root
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from config import get_settings
from sources import get_all_sources, get_source, edition_mode
from fetcher import fetch_rss_stories, enrich_stories_with_gemini
from research import research_stories
from curator import curate_magazine
from magazine import generate_magazine_html
from pdf_generator import generate_pdf
from emailer import send_magazine_email
from linkedin import generate_linkedin_posts
from linkedin_image import THEMES as CARD_THEMES, build_svg, render_png
from linkedin_renderer import render_linkedin_html
from x_article import generate_x_article
from x_banner import build_banner_svg, render_banner_png

app = FastAPI(title="Morning Edition API", version="1.0.0")

ARCHIVE_DIR = os.path.join(os.path.dirname(__file__), "..", "Archive")
os.makedirs(ARCHIVE_DIR, exist_ok=True)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5210", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/sources")
async def list_sources():
    """Return available news sources."""
    return {"sources": get_all_sources()}


class GenerateRequest(BaseModel):
    source_ids: list[str]
    provider: str = "ibm_ica"


@app.post("/api/generate")
async def generate_magazine(req: GenerateRequest):
    """Generate the morning edition magazine from one or more sources."""
    if not req.source_ids:
        raise HTTPException(status_code=400, detail="At least one source is required")

    resolved_sources = []
    for sid in req.source_ids:
        source = get_source(sid)
        if not source:
            raise HTTPException(status_code=400, detail=f"Unknown source: {sid}")
        resolved_sources.append((sid, source))

    try:
        # Step 1: Fetch stories from all sources in parallel
        import asyncio
        fetch_tasks = [fetch_rss_stories(src["feed_url"]) for _, src in resolved_sources]
        all_results = await asyncio.gather(*fetch_tasks, return_exceptions=True)

        all_stories = []
        for (sid, src), result in zip(resolved_sources, all_results):
            if isinstance(result, Exception) or not result:
                continue
            # Tag each story with its source
            for story in result:
                story["_source_name"] = src["name"]
                story["_source_id"] = sid
                story["_source_kind"] = src.get("kind", "news")
            all_stories.extend(result)

        if not all_stories:
            raise HTTPException(status_code=502, detail="No stories fetched from any source")

        # Build combined source name for display
        source_names = [src["name"] for _, src in resolved_sources]
        combined_source = " + ".join(source_names)

        # Hot Takes mode is on only when every selected source is from that group
        mode = edition_mode(req.source_ids)

        # Step 2: Enrich with Gemini (search & categorize)
        enriched = await enrich_stories_with_gemini(all_stories, combined_source, req.provider, hot=(mode == "hot"))

        # Step 3: Research — read the original articles + find corroborating coverage
        research_stats = await research_stories(enriched, req.source_ids)

        # Step 4: Curate with Claude (writes, reviews, revises)
        edition_date = datetime.now().strftime("%A, %B %d, %Y")
        magazine_data = await curate_magazine(enriched, combined_source, edition_date, req.provider, mode)

        # Step 5: Render HTML (canonical URL is known up front from the archive filename)
        now = datetime.now()
        safe_source = re.sub(r'[^a-zA-Z0-9]', '-', combined_source).strip('-')
        filename = f"{now.strftime('%Y-%m-%d_%H-%M-%S')}_{safe_source}.html"
        page_url = _published_url(filename, {"created_at": now.isoformat()})
        html = generate_magazine_html(magazine_data, combined_source, page_url=page_url, mode=mode)

        # Step 6: Save to Archive
        filepath = os.path.join(ARCHIVE_DIR, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)

        # Save metadata alongside
        meta = {
            "filename": filename,
            "title": magazine_data.get("magazine_title", "Morning Edition"),
            "source": combined_source,
            "source_ids": req.source_ids,
            "mode": mode,
            "date": now.strftime("%a, %b %d, %Y"),
            "time": now.strftime("%I:%M %p"),
            "story_count": len(magazine_data.get("stories", [])),
            "created_at": now.isoformat(),
            "stories": magazine_data.get("stories", []),
            "research": research_stats,
            "review": magazine_data.get("review", {}),
        }
        meta_path = filepath.replace(".html", ".json")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2)

        return {
            "html": html,
            "title": magazine_data.get("magazine_title", "Morning Edition"),
            "story_count": len(magazine_data.get("stories", [])),
            "archive_file": filename,
            "source_ids": req.source_ids,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate/html", response_class=HTMLResponse)
async def generate_magazine_html_endpoint(req: GenerateRequest):
    """Generate and return raw HTML directly."""
    result = await generate_magazine(req)
    return HTMLResponse(content=result["html"])


# ── Archive Endpoints ──


@app.get("/api/archive")
async def list_archive():
    """List all archived magazines, newest first."""
    entries = []
    for fname in sorted(os.listdir(ARCHIVE_DIR), reverse=True):
        if not fname.endswith(".json"):
            continue
        meta_path = os.path.join(ARCHIVE_DIR, fname)
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            # Exclude full story bodies from the listing to keep the response light
            entries.append({k: v for k, v in meta.items() if k != "stories"})
        except (json.JSONDecodeError, OSError):
            continue
    return {"archive": entries}


@app.get("/api/archive/{filename}", response_class=HTMLResponse)
async def get_archived_magazine(filename: str):
    """Serve an archived magazine HTML file."""
    # Sanitize filename to prevent path traversal
    safe_name = os.path.basename(filename)
    if not safe_name.endswith(".html"):
        raise HTTPException(status_code=400, detail="Invalid filename")
    filepath = os.path.join(ARCHIVE_DIR, safe_name)
    if not os.path.isfile(filepath):
        raise HTTPException(status_code=404, detail="Archive not found")
    with open(filepath, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.delete("/api/archive/{filename}")
async def delete_archived_magazine(filename: str):
    """Delete an archived magazine."""
    safe_name = os.path.basename(filename)
    html_path = os.path.join(ARCHIVE_DIR, safe_name)
    meta_path = html_path.replace(".html", ".json")
    if not os.path.isfile(html_path):
        raise HTTPException(status_code=404, detail="Archive not found")
    os.remove(html_path)
    if os.path.isfile(meta_path):
        os.remove(meta_path)
    return {"deleted": safe_name}


@app.delete("/api/archive")
async def clear_archive():
    """Delete all archived magazines."""
    count = 0
    for fname in os.listdir(ARCHIVE_DIR):
        fpath = os.path.join(ARCHIVE_DIR, fname)
        if os.path.isfile(fpath):
            os.remove(fpath)
            count += 1
    return {"deleted_count": count}


# ── PDF & Email Endpoints ──


def _published_url(filename: str, meta: dict) -> str:
    """Live URL of an edition once published, e.g. <base>/morning-edition-2026-10-12.html."""
    base = get_settings().public_base_url.strip().rstrip("/")
    if not base:
        return ""
    # Archive files are named "YYYY-MM-DD_HH-MM-SS_<source>.html"; created_at is the fallback
    date = filename[:10] if re.match(r"\d{4}-\d{2}-\d{2}", filename) else (meta.get("created_at") or "")[:10]
    return f"{base}/morning-edition-{date}.html" if date else ""


@app.get("/api/linkedin-posts/{filename}")
async def get_linkedin_posts(filename: str, provider: str = "ibm_ica"):
    """Generate a LinkedIn teaser post that links to an archived magazine."""
    safe_name = os.path.basename(filename)
    if not safe_name.endswith(".html"):
        raise HTTPException(status_code=400, detail="Invalid filename")
    meta_path = os.path.join(ARCHIVE_DIR, safe_name.replace(".html", ".json"))
    if not os.path.isfile(meta_path):
        raise HTTPException(status_code=404, detail="Archive metadata not found")

    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    stories = meta.get("stories")
    if not stories:
        raise HTTPException(
            status_code=422,
            detail="No story data found in archive. Re-generate this magazine to enable LinkedIn posts.",
        )

    try:
        posts = await generate_linkedin_posts(
            stories, provider, meta.get("title", "Morning Edition"), _published_url(safe_name, meta),
            meta.get("date", ""), meta.get("mode", "standard"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"posts": posts, "magazine_title": meta.get("title", "Morning Edition")}


class LinkedInImageRequest(BaseModel):
    card: dict
    style: str = "professional"  # professional | editorial | dark | hot


@app.post("/api/linkedin-image/svg", response_class=Response)
async def linkedin_image_svg(req: LinkedInImageRequest):
    """Rebuild the share card as SVG (used after the user edits the card text)."""
    style = req.style if req.style in CARD_THEMES else "professional"
    return Response(content=build_svg(req.card, style), media_type="image/svg+xml")


@app.post("/api/linkedin-image/png")
async def linkedin_image_png(req: LinkedInImageRequest):
    """Render the share card to a 1200x1200 PNG (2in x 2in at 600 dpi) ready to upload to LinkedIn."""
    style = req.style if req.style in CARD_THEMES else "professional"
    try:
        png = await render_png(build_svg(req.card, style))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PNG rendering failed: {e}")
    stamp = re.sub(r"[^a-zA-Z0-9]+", "-", str(req.card.get("title", "card")))[:40].strip("-").lower() or "card"
    return Response(
        content=png,
        media_type="image/png",
        headers={"Content-Disposition": f'attachment; filename="linkedin-{stamp}-{style}.png"'},
    )


# ── X Article ──


class XArticleRequest(BaseModel):
    provider: str = "ibm_ica"
    exclude: list[int] = []  # story indexes already shown, so "pick another" re-rolls


@app.post("/api/x-article/{filename}")
async def create_x_article(filename: str, req: XArticleRequest):
    """Pick a random story from an archived edition and write an X Article about it."""
    safe_name = os.path.basename(filename)
    if not safe_name.endswith(".html"):
        raise HTTPException(status_code=400, detail="Invalid filename")
    meta_path = os.path.join(ARCHIVE_DIR, safe_name.replace(".html", ".json"))
    if not os.path.isfile(meta_path):
        raise HTTPException(status_code=404, detail="Archive metadata not found")
    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    stories = meta.get("stories")
    if not stories:
        raise HTTPException(status_code=422, detail="No story data found in archive. Re-generate this magazine to enable X articles.")
    try:
        article = await generate_x_article(
            stories, req.provider, meta.get("title", "Morning Edition"), meta.get("mode", "standard"), req.exclude
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return {"article": article, "magazine_title": meta.get("title", "Morning Edition")}


class XBannerRequest(BaseModel):
    art: dict
    style: str = "professional"  # professional | editorial | dark | hot
    seed: str = ""


@app.post("/api/x-banner/svg", response_class=Response)
async def x_banner_svg(req: XBannerRequest):
    """Rebuild the banner as SVG (used when the theme changes)."""
    style = req.style if req.style in CARD_THEMES else "professional"
    return Response(content=build_banner_svg(req.art, style, req.seed), media_type="image/svg+xml")


@app.post("/api/x-banner/png")
async def x_banner_png(req: XBannerRequest):
    """Render the banner to a 1920x368 PNG."""
    style = req.style if req.style in CARD_THEMES else "professional"
    try:
        png = await render_banner_png(build_banner_svg(req.art, style, req.seed))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PNG rendering failed: {e}")
    stamp = re.sub(r"[^a-zA-Z0-9]+", "-", req.seed)[:40].strip("-").lower() or "banner"
    return Response(
        content=png,
        media_type="image/png",
        headers={"Content-Disposition": f'attachment; filename="x-banner-{stamp}-{style}-1920x368.png"'},
    )


class LinkedInExportRequest(BaseModel):
    posts: list[dict]
    magazine_title: str
    style: str = "professional"  # professional | editorial | dark | hot


@app.post("/api/linkedin-posts/export-html", response_class=HTMLResponse)
async def export_linkedin_html(req: LinkedInExportRequest):
    """Return a styled, self-contained HTML document of LinkedIn posts."""
    valid_styles = {"professional", "editorial", "dark"}
    style = "dark" if req.style == "hot" else req.style  # the red-black card style pairs with the dark document
    style = style if style in valid_styles else "professional"
    html = render_linkedin_html(req.posts, req.magazine_title, style)
    safe_title = re.sub(r"[^a-zA-Z0-9]+", "-", req.magazine_title).strip("-").lower()
    filename = f"linkedin-posts-{safe_title}-{style}.html"
    return HTMLResponse(
        content=html,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/linkedin-posts/export-pdf")
async def export_linkedin_pdf(req: LinkedInExportRequest):
    """Return a PDF of the LinkedIn posts in the chosen style."""
    valid_styles = {"professional", "editorial", "dark"}
    style = "dark" if req.style == "hot" else req.style  # the red-black card style pairs with the dark document
    style = style if style in valid_styles else "professional"
    html = render_linkedin_html(req.posts, req.magazine_title, style)
    pdf_bytes = await generate_pdf(html)
    safe_title = re.sub(r"[^a-zA-Z0-9]+", "-", req.magazine_title).strip("-").lower()
    filename = f"linkedin-posts-{safe_title}-{style}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── PDF & Email Endpoints ──


@app.get("/api/archive/{filename}/pdf")
async def download_pdf(filename: str):
    """Generate and return PDF for an archived magazine."""
    safe_name = os.path.basename(filename)
    if not safe_name.endswith(".html"):
        raise HTTPException(status_code=400, detail="Invalid filename")
    filepath = os.path.join(ARCHIVE_DIR, safe_name)
    if not os.path.isfile(filepath):
        raise HTTPException(status_code=404, detail="Archive not found")

    with open(filepath, "r", encoding="utf-8") as f:
        html = f.read()

    pdf_bytes = await generate_pdf(html)
    pdf_name = safe_name.replace(".html", ".pdf")

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{pdf_name}"'},
    )


class EmailRequest(BaseModel):
    filename: str
    to_emails: list[str]


@app.post("/api/send-email")
async def send_email(req: EmailRequest):
    """Send an archived magazine as email with PDF attachment."""
    safe_name = os.path.basename(req.filename)
    if not safe_name.endswith(".html"):
        raise HTTPException(status_code=400, detail="Invalid filename")
    html_path = os.path.join(ARCHIVE_DIR, safe_name)
    meta_path = html_path.replace(".html", ".json")

    if not os.path.isfile(html_path):
        raise HTTPException(status_code=404, detail="Archive not found")

    # Load HTML + metadata
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    meta = {}
    if os.path.isfile(meta_path):
        with open(meta_path, "r", encoding="utf-8") as f:
            meta = json.load(f)

    # Generate PDF
    pdf_bytes = await generate_pdf(html)
    pdf_name = safe_name.replace(".html", ".pdf")

    # Extract story list from magazine data for email digest
    # Re-read stories from curator output embedded in meta, or build minimal list
    title = meta.get("title", "Morning Edition")
    source = meta.get("source", "")
    date_str = meta.get("date", datetime.now().strftime("%a, %b %d, %Y"))

    # Parse stories from the HTML for the email digest
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    stories = []
    for article in soup.find_all("article", class_="spread"):
        story = {
            "category_label": "",
            "headline": "",
            "deck": "",
            "original_url": "#",
            "applies_to_me": False,
        }
        cat_el = article.find(class_="category-label")
        if cat_el:
            story["category_label"] = cat_el.get_text(strip=True)
        hl_el = article.find(class_="headline")
        if hl_el:
            story["headline"] = hl_el.get_text(strip=True)
        deck_el = article.find(class_="deck")
        if deck_el:
            story["deck"] = deck_el.get_text(strip=True)
        link_el = article.find("a", class_="read-more")
        if link_el:
            story["original_url"] = link_el.get("href", "#")
        if article.find(class_="flag-badge"):
            story["applies_to_me"] = True
        stories.append(story)

    # Build tagline from cover
    tagline_el = soup.find(class_="tagline")
    tagline = tagline_el.get_text(strip=True) if tagline_el else ""

    subject = f"☕ {title} — {date_str}"

    try:
        result = send_magazine_email(
            to_emails=req.to_emails,
            subject=subject,
            title=title,
            tagline=tagline,
            stories=stories,
            date_str=date_str,
            pdf_bytes=pdf_bytes,
            pdf_filename=pdf_name,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Email sending failed: {e}")
