"""SVG -> PNG with headless Chromium (Playwright).

The SVG is shown through an <img> data URI, which browsers treat as a static image: scripts and
external loads are disabled there. Every request that isn't data:/about: is also aborted, as a
second guard. One browser is started lazily and reused for the life of the server.
"""

import asyncio
import base64
from pathlib import Path


class RenderError(RuntimeError):
    pass


# Pause every animation and jump to time t (seconds); resolves after a repaint
_JS_SEEK = """(t) => new Promise((resolve) => {
  const svg = document.querySelector('svg');
  if (svg && svg.pauseAnimations) { svg.pauseAnimations(); svg.setCurrentTime(t); }
  document.getAnimations().forEach((a) => { a.pause(); a.currentTime = t * 1000; });
  requestAnimationFrame(() => requestAnimationFrame(resolve));
})"""


class Renderer:
    def __init__(self, max_parallel: int = 2):
        self._sem = asyncio.Semaphore(max(1, max_parallel))
        self._lock = asyncio.Lock()
        self._pw = None
        self._browser = None

    async def _get_browser(self):
        async with self._lock:
            if self._browser is not None and self._browser.is_connected():
                return self._browser
            try:
                from playwright.async_api import async_playwright
            except ImportError as err:
                raise RenderError("Playwright is not installed: pip install playwright && playwright install chromium") from err
            if self._pw is None:
                self._pw = await async_playwright().start()
            try:
                self._browser = await self._pw.chromium.launch()
            except Exception as err:
                raise RenderError(f"Couldn't start Chromium ({err}). Run: playwright install chromium") from err
            return self._browser

    async def render(self, svg: str, canvas_w: int, canvas_h: int, out_w: int, out_h: int, out_path: Path) -> None:
        """Draw a canvas_w x canvas_h SVG into an out_w x out_h PNG (same aspect ratio, so no letterboxing)."""
        encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
        html = (
            "<!doctype html><html><head><meta charset='utf-8'></head>"
            "<body style='margin:0;background:#ffffff;overflow:hidden'>"
            f"<img id='art' src='data:image/svg+xml;base64,{encoded}' "
            f"style='display:block;width:{out_w}px;height:{out_h}px'>"
            "</body></html>"
        )
        async with self._sem:
            browser = await self._get_browser()
            context = await browser.new_context(viewport={"width": out_w, "height": out_h}, device_scale_factor=1)
            try:
                async def _guard(route):
                    if route.request.url.startswith(("data:", "about:")):
                        await route.continue_()
                    else:
                        await route.abort()

                await context.route("**/*", _guard)
                page = await context.new_page()
                await page.set_content(html, wait_until="load")
                ok = await page.evaluate("() => { const i = document.getElementById('art'); return i.complete && i.naturalWidth > 0; }")
                if not ok:
                    raise RenderError("Chromium could not decode the SVG as an image")
                # let web-safe fonts settle before capture
                await page.evaluate("() => document.fonts ? document.fonts.ready.then(() => true) : true")
                out_path.parent.mkdir(parents=True, exist_ok=True)
                await page.screenshot(path=str(out_path), type="png", full_page=False)
            except RenderError:
                raise
            except Exception as err:
                raise RenderError(f"Render failed for {out_path.name}: {err}") from err
            finally:
                await context.close()

    async def render_frames(
        self, svg: str, out_w: int, out_h: int, times: list[float], frame_path
    ) -> None:
        """Capture the SVG at exact animation timestamps (seconds), one PNG per time.

        The (already sanitised) SVG is inlined so its SMIL and CSS animations can be paused and
        stepped, which gives smooth, deterministic frames instead of a real-time recording.
        frame_path(i) returns the Path for frame i.
        """
        html = (
            "<!doctype html><html><head><meta charset='utf-8'><style>"
            "html,body{margin:0;padding:0;background:#fff;overflow:hidden}"
            f"svg{{display:block;width:{out_w}px;height:{out_h}px}}"
            f"</style></head><body>{svg}</body></html>"
        )
        async with self._sem:
            browser = await self._get_browser()
            context = await browser.new_context(viewport={"width": out_w, "height": out_h}, device_scale_factor=1)
            try:
                async def _guard(route):
                    if route.request.url.startswith(("data:", "about:")):
                        await route.continue_()
                    else:
                        await route.abort()

                await context.route("**/*", _guard)
                page = await context.new_page()
                await page.set_content(html, wait_until="load")
                if not await page.evaluate("() => !!document.querySelector('svg')"):
                    raise RenderError("Chromium could not parse the SVG")
                for i, t in enumerate(times):
                    await page.evaluate(_JS_SEEK, t)
                    path = frame_path(i)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    await page.screenshot(path=str(path), type="png", full_page=False)
            except RenderError:
                raise
            except Exception as err:
                raise RenderError(f"Frame capture failed: {err}") from err
            finally:
                await context.close()

    async def close(self) -> None:
        async with self._lock:
            try:
                if self._browser is not None:
                    await self._browser.close()
                if self._pw is not None:
                    await self._pw.stop()
            finally:
                self._browser = None
                self._pw = None
