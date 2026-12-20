from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from app.extractor import extract_m3u8_batch

app = FastAPI(title="M3U8 Link Extractor")
templates = Jinja2Templates(directory="templates")


class ExtractRequest(BaseModel):
    urls: list[str]


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/extract")
async def api_extract(payload: ExtractRequest):
    cleaned_urls = [u.strip() for u in payload.urls if u and u.strip()]
    if not cleaned_urls:
        return JSONResponse(status_code=400, content={"error": "Please enter at least one URL."})

    results = await extract_m3u8_batch(cleaned_urls)
    return {"results": results}
