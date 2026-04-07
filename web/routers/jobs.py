"""Job management routes — create, list, monitor, cancel."""

import uuid
import asyncio
from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.responses import HTMLResponse

from web.models import CreateJobRequest, BatchJobRequest
from web.database import create_job, get_job, list_jobs, delete_job, get_logs, update_job
from web.services.job_queue import subscribe, unsubscribe, broadcast
from web.services.docker_runner import stop_container

router = APIRouter()


@router.post("/api/jobs")
async def api_create_job(req: CreateJobRequest, request: Request):
    job_id = str(uuid.uuid4())
    params = req.params.model_dump()
    job = create_job(job_id, req.name, params)

    # Add to the async queue
    queue: asyncio.Queue = request.app.state.job_queue
    await queue.put(job)

    return {"id": job_id, "status": "queued", "name": req.name}


@router.post("/api/jobs/batch")
async def api_create_batch(req: BatchJobRequest, request: Request):
    queue: asyncio.Queue = request.app.state.job_queue
    created = []
    for i, params in enumerate(req.jobs):
        job_id = str(uuid.uuid4())
        name = f"{req.name_prefix} [{i+1}/{len(req.jobs)}] {params.town}"
        job = create_job(job_id, name, params.model_dump())
        await queue.put(job)
        created.append({"id": job_id, "name": name})
    return {"queued": len(created), "jobs": created}


@router.get("/api/jobs")
async def api_list_jobs(status: str | None = None, limit: int = 50):
    return list_jobs(status=status, limit=limit)


@router.get("/api/jobs/{job_id}")
async def api_get_job(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return job


@router.get("/api/jobs/{job_id}/logs")
async def api_get_logs(job_id: str, after_id: int = 0):
    return get_logs(job_id, after_id=after_id)


@router.delete("/api/jobs/{job_id}")
async def api_cancel_job(job_id: str):
    job = get_job(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    if job["status"] == "running":
        await stop_container(job_id)
        update_job(job_id, status="cancelled")
    elif job["status"] == "queued":
        update_job(job_id, status="cancelled")
    return {"id": job_id, "status": "cancelled"}


@router.websocket("/ws/jobs/{job_id}/logs")
async def ws_job_logs(websocket: WebSocket, job_id: str):
    await websocket.accept()
    subscribe(job_id, websocket)

    # Send existing logs first
    logs = get_logs(job_id)
    for entry in logs:
        await websocket.send_text(entry["line"])

    try:
        while True:
            # Keep connection alive, client can send pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        unsubscribe(job_id, websocket)
