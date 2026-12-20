import asyncio
from urllib.parse import urljoin
from playwright.async_api import async_playwright
from playwright_stealth import stealth_async


async def extract_single_m3u8(browser, url: str, timeout_seconds: float = 20.0) -> str:
    page = await browser.new_page()
    found_event = asyncio.Event()
    m3u8_url: str | None = None

    async def handle_route(route):
        nonlocal m3u8_url
        req_url = route.request.url

        if found_event.is_set():
            await route.abort()
            return

        if ".m3u8" in req_url:
            m3u8_url = req_url
            found_event.set()
            await route.abort()
        else:
            await route.continue_()

    await page.route("**/*", handle_route)
    await stealth_async(page)

    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=25000)

        embed_url = await page.evaluate(
            """() => {
                const iframe = document.querySelector('.responsive-player iframe');
                return iframe ? iframe.src : null;
            }"""
        )

        if not embed_url:
            raise RuntimeError("Embed URL not found")

        resolved_embed_url = urljoin(url, embed_url)
        await page.goto(resolved_embed_url, wait_until="domcontentloaded", timeout=25000)

        await asyncio.wait_for(found_event.wait(), timeout=timeout_seconds)
        if not m3u8_url:
            raise RuntimeError("No .m3u8 URL captured")

        return m3u8_url
    except asyncio.TimeoutError:
        raise RuntimeError("Timed out waiting for dynamic .m3u8 request")
    finally:
        await page.close()


async def extract_m3u8_batch(urls: list[str]) -> list[dict]:
    results = []
    async with async_playwright() as p:
        browser = await p.firefox.launch(headless=True)
        try:
            for target_url in urls[:5]:
                try:
                    stream_url = await extract_single_m3u8(browser, target_url)
                    results.append({"url": target_url, "ok": True, "m3u8_url": stream_url})
                except Exception as exc:
                    results.append({"url": target_url, "ok": False, "error": str(exc)})
        finally:
            await browser.close()
    return results
