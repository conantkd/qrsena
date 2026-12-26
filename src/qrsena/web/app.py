"""Web UI: a form with a live preview of the flyer.

Run locally with ``qrsena ui``. Set ``QRSENA_PUBLIC=1`` to serve it on the
internet behind a reverse proxy (see deploy/): that turns on per-IP rate
limits and trusts the proxy's forwarded client address.
"""

from __future__ import annotations

import asyncio
import base64
import io
import json
import logging
import os
import re
import shutil
import tempfile
import threading
import time
import uuid
import zipfile
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path

import pypdfium2
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    PlainTextResponse,
    RedirectResponse,
    Response,
    StreamingResponse,
)
from PIL import Image, UnidentifiedImageError

from .. import __version__
from ..builder import build
from ..config import BrandConfig
from ..fonts import available_fonts, register_font
from ..layouts import build_a5_posters
from ..links import is_google_link, resolve_link
from ..palette import PRESETS, suggest
from ..qr import make_qr
from ..validate import check_scan
from . import guide, i18n


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


PUBLIC = os.environ.get("QRSENA_PUBLIC", "").lower() in {"1", "true", "yes"}
BASE_URL = os.environ.get("QRSENA_BASE_URL", "").rstrip("/")
JOB_TTL_SECONDS = _env_int("QRSENA_JOB_TTL", 600)
MAX_LOGO_BYTES = _env_int("QRSENA_MAX_LOGO_MB", 5) * 1024 * 1024
MAX_LOCATIONS = _env_int("QRSENA_MAX_LOCATIONS", 20)
MAX_LOGO_PIXELS = 25_000_000
PREVIEWS_PER_MINUTE = _env_int("QRSENA_PREVIEWS_PER_MINUTE", 40)
BUILDS_PER_MINUTE = _env_int("QRSENA_BUILDS_PER_MINUTE", 6)
PALETTES_PER_MINUTE = _env_int("QRSENA_PALETTES_PER_MINUTE", 20)
# Rendering is CPU-bound: cap how many run at once so one visitor cannot starve the rest.
_WORK_SLOTS = threading.BoundedSemaphore(_env_int("QRSENA_MAX_CONCURRENT", 2))

STATIC = Path(__file__).parent / "static"
JOBS = Path(tempfile.gettempdir()) / "qrsena-jobs"
_JOB_RE = re.compile(r"^[0-9a-f]{32}$")
# The only image parsers an upload can reach: Pillow must not even try its other formats.
_LOGO_FORMATS = ("PNG", "JPEG", "WEBP")

log = logging.getLogger("qrsena.web")
if not log.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(_handler)
    log.setLevel(logging.INFO)

CLEANUP_INTERVAL_SECONDS = 60


async def _cleanup_loop() -> None:
    """Delete expired kits on a timer, so they go away even if nobody builds another one."""
    while True:
        try:
            await run_in_threadpool(_clean_old_jobs)
        except OSError as exc:
            log.warning("cleanup failed: %s", exc)
        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    task = asyncio.create_task(_cleanup_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="QRseña", docs_url=None, redoc_url=None, openapi_url=None, lifespan=_lifespan)


# ---------------------------------------------------------------- rate limit
class RateLimiter:
    """Sliding-window limit per client IP, kept in memory (one process)."""

    def __init__(self) -> None:
        self._hits: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._last_sweep = time.monotonic()

    def allow(self, key: str, bucket: str, limit: int, window: float = 60.0) -> bool:
        now = time.monotonic()
        with self._lock:
            if now - self._last_sweep > 300:
                self._hits = defaultdict(deque, {k: v for k, v in self._hits.items() if v and now - v[-1] < window})
                self._last_sweep = now
            hits = self._hits[(key, bucket)]
            while hits and now - hits[0] > window:
                hits.popleft()
            if len(hits) >= limit:
                return False
            hits.append(now)
            return True


_limiter = RateLimiter()


def _client(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _reject(request: Request, status: int, reason: str, message: str) -> HTTPException:
    """Log a refused request (one line, no content) and build the error to raise."""
    log.warning("rejected ip=%s path=%s status=%s reason=%s", _client(request), request.url.path, status, reason)
    return HTTPException(status, message)


def _limit(request: Request, bucket: str, limit: int, lang: str) -> None:
    if PUBLIC and not _limiter.allow(_client(request), bucket, limit):
        raise _reject(request, 429, f"rate_limit_{bucket}", i18n.error(lang, "rate_limited"))


# ---------------------------------------------------------------- helpers
def _clean_old_jobs() -> None:
    if not JOBS.exists():
        return
    cutoff = time.time() - JOB_TTL_SECONDS
    for job in JOBS.iterdir():
        try:
            expired = job.is_dir() and job.stat().st_mtime < cutoff
        except FileNotFoundError:
            continue  # another cleanup got there first
        if expired:
            shutil.rmtree(job, ignore_errors=True)


def _job_dir(job_id: str) -> Path:
    if not _JOB_RE.match(job_id):
        raise HTTPException(404)
    path = JOBS / job_id
    if not path.is_dir() or path.stat().st_mtime < time.time() - JOB_TTL_SECONDS:
        raise HTTPException(404, i18n.error("es", "expired") + " / " + i18n.error("en", "expired"))
    return path


def _parse_config(request: Request, raw: str, lang: str) -> dict:
    if len(raw) > 50_000:
        raise _reject(request, 413, "config_too_big", i18n.error(lang, "config_too_big"))
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("locations", []), list):
        raise _reject(request, 422, "config_invalid", i18n.error(lang, "config_invalid"))
    if len(data.get("locations") or []) > MAX_LOCATIONS:
        raise _reject(request, 422, "too_many_locations", i18n.error(lang, "max_locations", n=MAX_LOCATIONS))
    if PUBLIC:
        for loc in data.get("locations") or []:
            if not isinstance(loc, dict) or not isinstance(loc.get("link"), str):
                continue
            try:
                link = resolve_link(loc["link"])
            except ValueError:
                continue  # reported later with the engine's own message
            if not is_google_link(link):
                name = str(loc.get("name", ""))[:100]
                raise _reject(request, 422, "not_google_link", i18n.error(lang, "not_google", name=name))
    return data


async def _read_logo(request: Request, logo: UploadFile | None, dest_dir: Path | None, lang: str) -> Path | None:
    """Validate the uploaded logo and save it as PNG. Returns its path, or None."""
    if logo is None or not logo.filename:
        return None
    data = await logo.read(MAX_LOGO_BYTES + 1)
    if len(data) > MAX_LOGO_BYTES:
        raise _reject(request, 413, "logo_too_big", i18n.error(lang, "logo_too_big", n=MAX_LOGO_BYTES // (1024 * 1024)))
    try:
        with Image.open(io.BytesIO(data), formats=_LOGO_FORMATS) as probe:
            if probe.format not in _LOGO_FORMATS:
                raise _reject(request, 422, f"logo_format_{probe.format}", i18n.error(lang, "logo_format"))
            if probe.width * probe.height > MAX_LOGO_PIXELS:
                raise _reject(request, 422, "logo_pixels", i18n.error(lang, "logo_pixels"))
            probe.verify()
        with Image.open(io.BytesIO(data), formats=_LOGO_FORMATS) as img:
            img.load()
            img.thumbnail((1200, 1200))
            target = (dest_dir or Path(tempfile.mkdtemp(prefix="qrsena-logo-"))) / "logo.png"
            img.convert("RGBA").save(target, format="PNG")
            return target
    except UnidentifiedImageError as exc:
        raise _reject(request, 422, "logo_format", i18n.error(lang, "logo_format")) from exc
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as exc:
        raise _reject(request, 422, "logo_unreadable", i18n.error(lang, "logo_unreadable")) from exc


def _to_config(data: dict, logo_path: Path | None) -> BrandConfig:
    data = dict(data)
    data["logo"] = str(logo_path) if logo_path else None
    data.pop("font_file", None)  # never let visitors point at server files
    try:
        return BrandConfig.from_dict(data)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


def _render_preview(config: BrandConfig, index: int) -> dict:
    """Draw one A5 flyer in memory and return it as a PNG data URL with its scan check."""
    location = config.locations[index]
    try:
        location.link = resolve_link(location.link)
    except ValueError as exc:
        raise HTTPException(422, f"{location.name}: {exc}") from exc
    config.locations = [location]
    # Screen resolution is enough for the preview; the kit is built at print resolution.
    qr_img = make_qr(location.link, config.logo, config.palette.primary, config.palette.secondary, box_size=10)
    scan = check_scan(qr_img, location.link, config.palette.background, config.language)

    pdf = io.BytesIO()
    build_a5_posters(pdf, config, [qr_img], register_font(config.font))
    doc = pypdfium2.PdfDocument(pdf.getvalue())
    try:
        jpeg = io.BytesIO()
        doc[0].render(scale=1.5).to_pil().convert("RGB").save(jpeg, format="JPEG", quality=88)
    finally:
        doc.close()
    return {
        "preview": "data:image/jpeg;base64," + base64.b64encode(jpeg.getvalue()).decode(),
        "scan": scan.to_dict(),
    }


def _run_limited(func, *args):
    if not _WORK_SLOTS.acquire(timeout=20):
        log.warning("busy: all render slots taken for 20 s")
        raise HTTPException(503, i18n.error("es", "busy") + " / " + i18n.error("en", "busy"))
    try:
        return func(*args)
    finally:
        _WORK_SLOTS.release()


# ---------------------------------------------------------------- pages
_TEMPLATE = (STATIC / "index.html").read_text(encoding="utf-8")
_PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")


def _render_page(lang: str) -> str:
    texts = dict(i18n.PAGE[lang])
    for key in ("terms", "footer_left"):
        texts[key] = texts[key].format(email=i18n.CONTACT_EMAIL, version=__version__)
    texts.update(
        BASE_URL=BASE_URL,
        VERSION=__version__,
        SCRIPT=json.dumps(
            {**i18n.SCRIPT[lang], "presets": {k: asdict(v) for k, v in PRESETS.items()}}, ensure_ascii=False
        ).replace("</", "<\\/"),
        other_lang="en" if lang == "es" else "es",
        sel_es=" selected" if lang == "es" else "",
        sel_en=" selected" if lang == "en" else "",
    )
    return _PLACEHOLDER.sub(lambda m: texts.get(m.group(1), m.group(0)), _TEMPLATE)


_PAGES = {lang: _render_page(lang) for lang in i18n.LANGUAGES}


def _render_guide(lang: str) -> str:
    other = "en" if lang == "es" else "es"
    texts = {
        **guide.GUIDE[lang],
        "BASE_URL": BASE_URL,
        "path": guide.PATHS[lang],
        "path_es": guide.PATHS["es"],
        "path_en": guide.PATHS["en"],
        "other_path": guide.PATHS[other],
        "other_lang": other,
    }
    return _PLACEHOLDER.sub(lambda m: texts.get(m.group(1), m.group(0)), _GUIDE_TEMPLATE)


_GUIDE_TEMPLATE = (STATIC / "guide.html").read_text(encoding="utf-8")
_GUIDES = {lang: _render_guide(lang) for lang in i18n.LANGUAGES}


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return _PAGES["es"]


@app.get("/en/", response_class=HTMLResponse)
def index_en() -> str:
    return _PAGES["en"]


@app.get("/en", include_in_schema=False)
def index_en_redirect() -> RedirectResponse:
    return RedirectResponse("/en/", status_code=308)


@app.get(guide.PATHS["es"], response_class=HTMLResponse)
def guide_es() -> str:
    return _GUIDES["es"]


@app.get(guide.PATHS["en"], response_class=HTMLResponse)
def guide_en() -> str:
    return _GUIDES["en"]


@app.get("/favicon.png")
def favicon() -> FileResponse:
    return FileResponse(STATIC / "favicon.png", headers={"Cache-Control": "public, max-age=604800"})


@app.get("/og-image.png")
def og_image() -> FileResponse:
    return FileResponse(STATIC / "og-image.png", headers={"Cache-Control": "public, max-age=604800"})


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots() -> str:
    lines = ["User-agent: *", "Disallow: /api/", "Disallow: /files/", "Disallow: /zip/"]
    if BASE_URL:
        lines.append(f"Sitemap: {BASE_URL}/sitemap.xml")
    return "\n".join(lines) + "\n"


@app.get("/sitemap.xml")
def sitemap() -> Response:
    if not BASE_URL:
        raise HTTPException(404)
    urls = "".join(f"<url><loc>{BASE_URL}{path}</loc></url>" for path in ("/", "/en/", *guide.PATHS.values()))
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{urls}</urlset>\n"
    )
    return Response(xml, media_type="application/xml")


@app.get("/healthz", response_class=PlainTextResponse)
def healthz() -> str:
    return "ok"


# ---------------------------------------------------------------- API
@app.get("/api/fonts")
def fonts() -> list[str]:
    return ["auto", *available_fonts()]


@app.post("/api/preview")
async def preview(
    request: Request,
    config: str = Form(...),
    logo: UploadFile | None = File(None),
    index: int = Form(0),
    lang: str = Form("es"),
) -> dict:
    """One flyer page, rendered in memory. Nothing is written to disk except a transient logo copy."""
    lang = i18n.pick(lang)
    _limit(request, "preview", PREVIEWS_PER_MINUTE, lang)
    data = _parse_config(request, config, lang)
    logo_path = await _read_logo(request, logo, None, lang)
    try:
        brand = _to_config(data, logo_path)
        index = min(max(index, 0), len(brand.locations) - 1)
        return await run_in_threadpool(_run_limited, _render_preview, brand, index)
    finally:
        if logo_path:
            shutil.rmtree(logo_path.parent, ignore_errors=True)


@app.post("/api/palette")
async def palette(request: Request, logo: UploadFile = File(...), lang: str = Form("es")) -> dict:
    """Suggest flyer colors from the uploaded logo. The logo is deleted right after."""
    lang = i18n.pick(lang)
    _limit(request, "palette", PALETTES_PER_MINUTE, lang)
    logo_path = await _read_logo(request, logo, None, lang)
    if logo_path is None:
        raise _reject(request, 422, "logo_missing", i18n.error(lang, "logo_unreadable"))
    try:
        return await run_in_threadpool(suggest, logo_path)
    finally:
        shutil.rmtree(logo_path.parent, ignore_errors=True)


@app.post("/api/build")
async def build_kit(
    request: Request, config: str = Form(...), logo: UploadFile | None = File(None), lang: str = Form("es")
) -> dict:
    """Build the full kit. Files are kept for QRSENA_JOB_TTL seconds, then deleted."""
    lang = i18n.pick(lang)
    _limit(request, "build", BUILDS_PER_MINUTE, lang)
    await run_in_threadpool(_clean_old_jobs)
    data = _parse_config(request, config, lang)
    job_id = uuid.uuid4().hex
    job = JOBS / job_id
    job.mkdir(parents=True)
    try:
        logo_path = await _read_logo(request, logo, job, lang)
        brand = _to_config(data, logo_path)
        result = await run_in_threadpool(_run_limited, build, brand, job / "out")
    except HTTPException:
        shutil.rmtree(job, ignore_errors=True)
        raise
    except ValueError as exc:
        shutil.rmtree(job, ignore_errors=True)
        raise HTTPException(422, str(exc)) from exc
    if logo_path:
        logo_path.unlink(missing_ok=True)

    files = {kind: [f"/files/{job_id}/{Path(p).name}" for p in paths] for kind, paths in result.files.items()}
    return {
        "job": job_id,
        "zip": f"/zip/{job_id}",
        "files": files,
        "scans": result.scans,
        "warnings": result.warnings,
        "ok": result.ok,
        "expires_in": JOB_TTL_SECONDS,
    }


@app.get("/files/{job_id}/{name}")
def get_file(job_id: str, name: str) -> FileResponse:
    path = _job_dir(job_id) / "out" / Path(name).name
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, headers={"Cache-Control": "no-store"})


@app.get("/zip/{job_id}")
def get_zip(job_id: str) -> StreamingResponse:
    out = _job_dir(job_id) / "out"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(out.iterdir()):
            zf.write(path, path.name)
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="qrsena-kit.zip"', "Cache-Control": "no-store"},
    )


def run(host: str = "127.0.0.1", port: int = 8000, open_browser: bool = True) -> None:
    import uvicorn

    url = f"http://{'127.0.0.1' if host == '0.0.0.0' else host}:{port}"
    print(f"QRseña running at {url}  (Ctrl+C to stop)")
    if open_browser:
        import webbrowser

        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="warning",
        proxy_headers=PUBLIC,
        forwarded_allow_ips="*" if PUBLIC else None,
        server_header=False,
    )
