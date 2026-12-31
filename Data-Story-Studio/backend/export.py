"""Exports: a self-contained interactive HTML report, and a PDF printed from it.

The HTML embeds the prebuilt viewer bundle (frontend/dist-viewer) plus the dashboard JSON, so
the file works offline — animation, hover tooltips, insight notes, data tables and SQL all run
locally. Filters are frozen as they were at export time; asking new questions needs the live app.
"""

import html
import json
import re
import subprocess
import time
from pathlib import Path

from config import get_settings
from workspace import jsonable


class ExportError(RuntimeError):
    pass


def _rebuild_viewer_if_stale(dist: Path) -> None:
    """The report is drawn by the prebuilt viewer bundle; if the frontend sources are newer, rebuild it so an
    export never shows an older layout than the app does."""
    frontend = dist.parent
    built = max((f.stat().st_mtime for f in dist.glob("*.js")), default=0)
    sources = [p for d in ("src",) for p in (frontend / d).rglob("*") if p.is_file()]
    sources += [frontend / n for n in ("package.json", "vite.viewer.config.ts") if (frontend / n).exists()]
    if not sources or max(p.stat().st_mtime for p in sources) <= built:
        return
    try:
        subprocess.run(["npm", "run", "build:viewer"], cwd=frontend, check=True, capture_output=True, timeout=180)
    except Exception as err:  # keep exporting with the existing bundle rather than failing the download
        print(f"[export] viewer rebuild failed, using the existing bundle: {err}", flush=True)


def _viewer_assets() -> tuple[str, str]:
    dist: Path = get_settings().viewer_dist
    _rebuild_viewer_if_stale(dist)
    js = sorted(dist.glob("*.js"))
    css = sorted(dist.glob("*.css"))
    if not js:
        raise ExportError("Report viewer isn't built yet — run start.sh (it builds frontend/dist-viewer).")
    return js[0].read_text(), "\n".join(c.read_text() for c in css)


def build_html(payload: dict, title: str) -> str:
    js, css = _viewer_assets()
    data = json.dumps(payload, default=jsonable, separators=(",", ":"))
    # keep "</script>" inside JSON from closing the tag
    data = data.replace("</", "<\\/")
    js = js.replace("</script", "<\\/script")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>{css}</style>
</head>
<body>
<div id="root"></div>
<script id="dashboard-data" type="application/json">{data}</script>
<script>{js}</script>
</body>
</html>"""


def safe_filename(title: str, ext: str) -> str:
    base = re.sub(r"[^A-Za-z0-9]+", "-", title).strip("-")[:60] or "dashboard"
    return f"{base}-{time.strftime('%Y%m%d')}.{ext}"


async def build_pdf(html_doc: str, title: str = "", book: bool = False) -> bytes:
    try:
        from playwright.async_api import async_playwright
    except ImportError as err:
        raise ExportError("PDF export needs Playwright: pip install playwright && playwright install chromium") from err
    async with async_playwright() as p:
        try:
            browser = await p.chromium.launch()
        except Exception as err:
            raise ExportError(f"Couldn't start Chromium for PDF export ({err}). Run: playwright install chromium") from err
        try:
            # lay the page out at the printable width (A4 less 12mm margins = 703 CSS px) so charts are sized for the
            # page they print on, not for a wide screen and then cut off at the edge
            # a book is laid out on fixed A4 pages (794 CSS px wide), so it needs the full page width
            page = await browser.new_page(viewport={"width": 794 if book else 703, "height": 1123 if book else 1000}, device_scale_factor=2)
            await page.emulate_media(media="print", reduced_motion="reduce")
            # the viewer reads #print to skip animation and expand everything
            await page.set_content(html_doc.replace('<div id="root"></div>', '<div id="root" data-print="1"></div>'),
                                   wait_until="load")
            await page.wait_for_function("window.__DASHBOARD_READY__ === true", timeout=30000)
            await page.wait_for_timeout(400)
            if book:  # the book draws its own page numbers and margins
                over = await page.evaluate("window.__BOOK_OVERFLOW__ || 0")
                if over:
                    print(f"[export] story book: {over} page(s) still overflow after shrinking to fit", flush=True)
                return await page.pdf(width="210mm", height="297mm", print_background=True, prefer_css_page_size=True,
                                      margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
            foot = ('<div style="width:100%;font-size:8px;color:#898781;padding:0 12mm;display:flex;justify-content:space-between;'
                    'font-family:-apple-system,Helvetica,Arial,sans-serif"><span>' + html.escape(title)[:90] +
                    '</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>')
            return await page.pdf(format="A4", print_background=True, prefer_css_page_size=True,
                                  display_header_footer=True, header_template="<div></div>", footer_template=foot,
                                  margin={"top": "14mm", "bottom": "16mm", "left": "12mm", "right": "12mm"})
        finally:
            await browser.close()


async def print_pdf(html_doc: str) -> bytes:
    """Print a plain static HTML document (no viewer bundle) to an A4 PDF; margins come from its @page rule."""
    try:
        from playwright.async_api import async_playwright
    except ImportError as err:
        raise ExportError("PDF export needs Playwright: pip install playwright && playwright install chromium") from err
    async with async_playwright() as p:
        try:
            browser = await p.chromium.launch()
        except Exception as err:
            raise ExportError(f"Couldn't start Chromium for PDF export ({err}). Run: playwright install chromium") from err
        try:
            page = await browser.new_page()
            await page.set_content(html_doc, wait_until="load")
            return await page.pdf(format="A4", print_background=True, prefer_css_page_size=True)
        finally:
            await browser.close()
