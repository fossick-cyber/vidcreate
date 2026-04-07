"""FastAPI application for the vidcreate web control panel."""

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse

from web.database import init_db, list_jobs
from web.services.job_queue import worker_loop
from web.services.folder_scanner import scan_output_folders
from web.routers import jobs, folders, videos, settings
from web.config import MODES, TTS_VOICES

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
log = logging.getLogger("vidcreate.web")

WEB_DIR = Path(__file__).parent
import json as _json
templates = Jinja2Templates(directory=str(WEB_DIR / "templates"))
templates.env.filters["tojson"] = lambda v, **kw: _json.dumps(v, **kw)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    log.info("Database initialized")

    queue = asyncio.Queue()
    app.state.job_queue = queue

    worker_task = asyncio.create_task(worker_loop(queue))
    log.info("Job worker started")

    yield

    worker_task.cancel()
    try:
        await worker_task
    except asyncio.CancelledError:
        pass
    log.info("Shutting down")


app = FastAPI(title="vidcreate", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(WEB_DIR / "static")), name="static")

# Register API routers
app.include_router(jobs.router)
app.include_router(folders.router)
app.include_router(videos.router)
app.include_router(settings.router)


# ── HTML Pages ────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def page_dashboard(request: Request):
    running = list_jobs(status="running")
    queued = list_jobs(status="queued")
    recent = list_jobs(limit=10)
    output = scan_output_folders()
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "running": running,
        "queued": queued,
        "recent": recent,
        "output_folders": output,
    })


@app.get("/jobs", response_class=HTMLResponse)
async def page_jobs(request: Request):
    all_jobs = list_jobs(limit=100)
    return templates.TemplateResponse("jobs.html", {
        "request": request,
        "jobs": all_jobs,
    })


@app.get("/jobs/{job_id}", response_class=HTMLResponse)
async def page_job_detail(request: Request, job_id: str):
    from web.database import get_job, get_logs
    job = get_job(job_id)
    logs = get_logs(job_id) if job else []
    return templates.TemplateResponse("job_detail.html", {
        "request": request,
        "job": job,
        "logs": logs,
    })


@app.get("/create", response_class=HTMLResponse)
async def page_create_job(request: Request):
    return templates.TemplateResponse("create_job.html", {
        "request": request,
        "modes": MODES,
        "tts_voices": TTS_VOICES,
    })


@app.get("/videos", response_class=HTMLResponse)
async def page_videos(request: Request):
    output = scan_output_folders()
    return templates.TemplateResponse("videos.html", {
        "request": request,
        "output_folders": output,
    })


@app.get("/folders", response_class=HTMLResponse)
async def page_folders(request: Request):
    from web.services.folder_scanner import scan_local_inputs, scan_nas_folders
    local = scan_local_inputs()
    nas = scan_nas_folders()
    return templates.TemplateResponse("folders.html", {
        "request": request,
        "local_folders": local,
        "nas_folders": nas,
    })
