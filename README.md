---
title: Media Inspector
emoji: 🔍
colorFrom: blue
colorTo: indigo
sdk: gradio
app_file: app.py
pinned: false
---

# media-inspector

An educational command-line tool that shows **where a web page declares its media files**: `<video>`/`<source>` tags, Open Graph meta tags, JSON-LD, and raw `.mp4` / `.m3u8` URLs inside scripts.

> For learning only. Use it on your own pages, public-domain or test media, or content you have permission to download. It checks `robots.txt` and does not follow iframes. Do not use it to bypass paywalls, DRM, or to download content you don't have rights to.

## Install and run

```bash
git clone https://github.com/<your-username>/media-inspector.git
cd media-inspector
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python extractor.py https://www.w3schools.com/html/html5_video.asp
python extractor.py https://www.w3schools.com/html/html5_video.asp --json
```

Other safe practice pages: any page of your own, https://test-videos.co.uk, Blender's open movies (Big Buck Bunny, Sintel).

## Learn it by hand first: browser DevTools

1. Open the page, press `F12`, go to the **Network** tab.
2. Reload, click the **Media** filter (or type `m3u8` / `mp4` in the filter box).
3. Press play. The real file request appears. Right-click it > *Copy > Copy URL*.
4. In the **Elements** tab, `Ctrl+F` for `<video`, `<source`, `og:video`.
5. In **Sources** or **View page source**, search for `.mp4`, `.m3u8`, `.mpd`.

What you'll learn:
- **Progressive files** (`.mp4`, `.webm`): one direct URL.
- **Streaming playlists** (`.m3u8` HLS, `.mpd` DASH): a manifest listing many small segments. Tools like `ffmpeg` or `yt-dlp` handle these for content you're allowed to save.
- **JavaScript-loaded players**: the static HTML has nothing, but the Network tab shows the request. To automate this you'd use a headless browser such as Playwright.
- **Iframes**: the player lives on another page; inspect that page separately.

## Publish on GitHub (free)

```bash
git init
git add .
git commit -m "Initial commit: media-inspector"
git branch -M main
git remote add origin https://github.com/<your-username>/media-inspector.git
git push -u origin main
```
Create the empty repo first on github.com (New repository, no README), and add an open-source license (Settings, or "Add file > Create new file > LICENSE" and pick MIT).

## Free hosting

- **Code**: GitHub (above).
- **Docs / project page**: GitHub Pages. Repo > Settings > Pages > Deploy from branch `main`, folder `/ (root)` or `/docs`. Static only, so it can host this README as a site but **can't run Python**.
- **Running the tool as a web app/API**: wrap `extract()` in a small Flask/FastAPI app and deploy on a free tier (Render, Hugging Face Spaces, or PythonAnywhere). Free tiers sleep when idle and have limits, which is fine for a demo.
