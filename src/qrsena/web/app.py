"""Local web UI: a form with a live preview of the flyer. Run with ``qrsena ui``."""

from __future__ import annotations

import io
import json
import re
import shutil
import tempfile
import time
import uuid
import zipfile
from pathlib import Path

import pypdfium2
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse

from ..builder import build
from ..config import BrandConfig
from ..fonts import available_fonts

STATIC = Path(__file__).parent / "static"
JOBS = Path(tempfile.gettempdir()) / "qrsena-jobs"
JOB_TTL_SECONDS = 3600
_JOB_RE = re.compile(r"^[0-9a-f]{32}$")

app = FastAPI(title="QRseña", docs_url=None, redoc_url=None)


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
    if not path.is_dir():
        raise HTTPException(404, "This build expired. Generate it again.")
    return path


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return (STATIC / "index.html").read_text(encoding="utf-8")


@app.get("/api/fonts")
def fonts() -> list[str]:
    return ["auto", *available_fonts()]


@app.post("/api/build")
async def build_kit(config: str = Form(...), logo: UploadFile | None = File(None), preview: int = Form(0)) -> dict:
    _clean_old_jobs()
    job_id = uuid.uuid4().hex
    job = JOBS / job_id
    job.mkdir(parents=True)

    try:
        data = json.loads(config)
        if logo is not None and logo.filename:
            suffix = Path(logo.filename).suffix.lower()
            if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
                raise ValueError("The logo must be a PNG, JPG or WEBP image.")
            logo_path = job / f"logo{suffix}"
            logo_path.write_bytes(await logo.read())
            data["logo"] = str(logo_path)
        else:
            data["logo"] = None
        brand = BrandConfig.from_dict(data)
        result = build(brand, job / "out")
    except (ValueError, json.JSONDecodeError) as exc:
        shutil.rmtree(job, ignore_errors=True)
        raise HTTPException(422, str(exc)) from exc

    a5 = Path(result.files["a5"][0])
    doc = pypdfium2.PdfDocument(a5)
    try:
        page = min(max(preview, 0), len(doc) - 1)
        doc[page].render(scale=1.4).to_pil().save(job / "preview.png")
    finally:
        doc.close()

    files = {kind: [f"/files/{job_id}/{Path(p).name}" for p in paths] for kind, paths in result.files.items()}
    return {
        "job": job_id,
        "preview": f"/files/{job_id}/preview.png",
        "zip": f"/zip/{job_id}",
        "files": files,
        "scans": result.scans,
        "warnings": result.warnings,
        "ok": result.ok,
    }


@app.get("/files/{job_id}/{name}")
def get_file(job_id: str, name: str) -> FileResponse:
    job = _job_dir(job_id)
    safe = Path(name).name
    for candidate in (job / safe, job / "out" / safe):
        if candidate.is_file():
            return FileResponse(candidate)
    raise HTTPException(404)


@app.get("/zip/{job_id}")
def get_zip(job_id: str) -> StreamingResponse:
    out = _job_dir(job_id) / "out"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(out.iterdir()):
            zf.write(path, path.name)
    buf.seek(0)
    return StreamingResponse(
        buf, media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="qrsena-kit.zip"'}
    )


def run(host: str = "127.0.0.1", port: int = 8000, open_browser: bool = True) -> None:
    import threading
    import webbrowser

    import uvicorn

    url = f"http://{host}:{port}"
    print(f"QRseña running at {url}  (Ctrl+C to stop)")
    if open_browser:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    uvicorn.run(app, host=host, port=port, log_level="warning")
