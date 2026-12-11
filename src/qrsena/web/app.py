"""Web UI: a form with a live preview of the flyer.

Run locally with ``qrsena ui``. Set ``QRSENA_PUBLIC=1`` to serve it on the
internet behind a reverse proxy (see deploy/): that turns on per-IP rate
limits and trusts the proxy's forwarded client address.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import shutil
import tempfile
import threading
import time
import uuid
import zipfile
from collections import defaultdict, deque
from pathlib import Path

import pypdfium2
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, Response, StreamingResponse
from PIL import Image, UnidentifiedImageError

from .. import __version__
from ..builder import build
from ..config import BrandConfig
from ..fonts import available_fonts, register_font
from ..layouts import build_a5_posters
from ..links import resolve_link
from ..qr import make_qr
from ..validate import check_scan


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
# Rendering is CPU-bound: cap how many run at once so one visitor cannot starve the rest.
_WORK_SLOTS = threading.BoundedSemaphore(_env_int("QRSENA_MAX_CONCURRENT", 2))

STATIC = Path(__file__).parent / "static"
JOBS = Path(tempfile.gettempdir()) / "qrsena-jobs"
_JOB_RE = re.compile(r"^[0-9a-f]{32}$")
_LOGO_FORMATS = {"PNG", "JPEG", "WEBP"}

app = FastAPI(title="QRseña", docs_url=None, redoc_url=None, openapi_url=None)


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


def _limit(request: Request, bucket: str, limit: int) -> None:
    if not PUBLIC:
        return
    client = request.client.host if request.client else "unknown"
    if not _limiter.allow(client, bucket, limit):
        raise HTTPException(429, "Demasiadas solicitudes. Espera un minuto e inténtalo de nuevo.")


# ---------------------------------------------------------------- helpers
def _clean_old_jobs() -> None:
    if not JOBS.exists():
        return
    cutoff = time.time() - JOB_TTL_SECONDS
    for job in JOBS.iterdir():
        if job.is_dir() and job.stat().st_mtime < cutoff:
            shutil.rmtree(job, ignore_errors=True)


def _job_dir(job_id: str) -> Path:
    if not _JOB_RE.match(job_id):
        raise HTTPException(404)
    path = JOBS / job_id
    if not path.is_dir() or path.stat().st_mtime < time.time() - JOB_TTL_SECONDS:
        raise HTTPException(404, "Este kit ya expiró. Genéralo de nuevo.")
    return path


def _parse_config(raw: str) -> dict:
    if len(raw) > 50_000:
        raise HTTPException(413, "La configuración es demasiado grande.")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(422, "Configuración inválida.") from exc
    if not isinstance(data, dict):
        raise HTTPException(422, "Configuración inválida.")
    if len(data.get("locations") or []) > MAX_LOCATIONS:
        raise HTTPException(422, f"Máximo {MAX_LOCATIONS} sedes por kit.")
    return data


async def _read_logo(logo: UploadFile | None, dest_dir: Path | None) -> Path | None:
    """Validate the uploaded logo and save it as PNG. Returns its path, or None."""
    if logo is None or not logo.filename:
        return None
    data = await logo.read(MAX_LOGO_BYTES + 1)
    if len(data) > MAX_LOGO_BYTES:
        raise HTTPException(413, f"El logo pesa más de {MAX_LOGO_BYTES // (1024 * 1024)} MB.")
    try:
        with Image.open(io.BytesIO(data)) as probe:
            if probe.format not in _LOGO_FORMATS:
                raise HTTPException(422, "El logo debe ser PNG, JPG o WEBP.")
            if probe.width * probe.height > MAX_LOGO_PIXELS:
                raise HTTPException(422, "El logo tiene demasiados píxeles. Usa una imagen más pequeña.")
            probe.verify()
        with Image.open(io.BytesIO(data)) as img:
            img.load()
            img.thumbnail((1200, 1200))
            target = (dest_dir or Path(tempfile.mkdtemp(prefix="qrsena-logo-"))) / "logo.png"
            img.convert("RGBA").save(target, format="PNG")
            return target
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(422, "No se pudo leer el logo. Prueba con otro archivo PNG o JPG.") from exc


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
    qr_img = make_qr(location.link, config.logo, config.palette.primary, config.palette.secondary)
    scan = check_scan(qr_img, location.link, config.palette.background, config.language)

    pdf = io.BytesIO()
    build_a5_posters(pdf, config, [qr_img], register_font(config.font))
    doc = pypdfium2.PdfDocument(pdf.getvalue())
    try:
        png = io.BytesIO()
        doc[0].render(scale=1.3).to_pil().convert("RGB").save(png, format="PNG", optimize=True)
    finally:
        doc.close()
    return {
        "preview": "data:image/png;base64," + base64.b64encode(png.getvalue()).decode(),
        "scan": scan.to_dict(),
    }


def _run_limited(func, *args):
    if not _WORK_SLOTS.acquire(timeout=20):
        raise HTTPException(503, "El servidor está ocupado. Inténtalo en unos segundos.")
    try:
        return func(*args)
    finally:
        _WORK_SLOTS.release()


# ---------------------------------------------------------------- pages
@app.get("/", response_class=HTMLResponse)
def index() -> str:
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    return html.replace("{{BASE_URL}}", BASE_URL or "").replace("{{VERSION}}", __version__)


@app.get("/favicon.png")
def favicon() -> FileResponse:
    return FileResponse(STATIC / "favicon.png", headers={"Cache-Control": "public, max-age=604800"})


@app.get("/og-image.png")
def og_image() -> FileResponse:
    return FileResponse(STATIC / "og-image.png", headers={"Cache-Control": "public, max-age=604800"})


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots() -> str:
    lines = ["User-agent: *", "Allow: /$", "Disallow: /api/", "Disallow: /files/", "Disallow: /zip/"]
    if BASE_URL:
        lines.append(f"Sitemap: {BASE_URL}/sitemap.xml")
    return "\n".join(lines) + "\n"


@app.get("/sitemap.xml")
def sitemap() -> Response:
    if not BASE_URL:
        raise HTTPException(404)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<url><loc>{BASE_URL}/</loc></url></urlset>\n"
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
    request: Request, config: str = Form(...), logo: UploadFile | None = File(None), index: int = Form(0)
) -> dict:
    """One flyer page, rendered in memory. Nothing is written to disk except a transient logo copy."""
    _limit(request, "preview", PREVIEWS_PER_MINUTE)
    data = _parse_config(config)
    logo_path = await _read_logo(logo, None)
    try:
        brand = _to_config(data, logo_path)
        index = min(max(index, 0), len(brand.locations) - 1)
        return await run_in_threadpool(_run_limited, _render_preview, brand, index)
    finally:
        if logo_path:
            shutil.rmtree(logo_path.parent, ignore_errors=True)


@app.post("/api/build")
async def build_kit(request: Request, config: str = Form(...), logo: UploadFile | None = File(None)) -> dict:
    """Build the full kit. Files are kept for QRSENA_JOB_TTL seconds, then deleted."""
    _limit(request, "build", BUILDS_PER_MINUTE)
    await run_in_threadpool(_clean_old_jobs)
    data = _parse_config(config)
    job_id = uuid.uuid4().hex
    job = JOBS / job_id
    job.mkdir(parents=True)
    try:
        logo_path = await _read_logo(logo, job)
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
