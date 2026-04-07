"""Async job queue — picks jobs from the queue, runs Docker containers, streams logs."""

import asyncio
import logging
from collections import defaultdict

from web.database import update_job, append_log, now_iso
from web.services.docker_runner import build_docker_command, run_container

log = logging.getLogger("vidcreate.queue")

# WebSocket subscribers per job_id
_ws_subscribers: dict[str, set] = defaultdict(set)


def subscribe(job_id: str, ws):
    _ws_subscribers[job_id].add(ws)


def unsubscribe(job_id: str, ws):
    _ws_subscribers[job_id].discard(ws)
    if not _ws_subscribers[job_id]:
        del _ws_subscribers[job_id]


async def broadcast(job_id: str, line: str):
    dead = set()
    for ws in _ws_subscribers.get(job_id, set()):
        try:
            await ws.send_text(line)
        except Exception:
            dead.add(ws)
    for ws in dead:
        _ws_subscribers[job_id].discard(ws)


async def worker_loop(queue: asyncio.Queue):
    """Main worker — processes one job at a time."""
    while True:
        job = await queue.get()
        job_id = job["id"]
        params = job["params"]

        log.info(f"Starting job {job_id}: {job['name']}")
        update_job(job_id, status="running", started_at=now_iso())

        try:
            cmd = build_docker_command(job_id, params)
            container_name = f"vc-{job_id[:8]}"
            update_job(job_id, container_id=container_name)

            log.info(f"Docker command: {' '.join(cmd[:10])}...")
            append_log(job_id, f"$ {' '.join(cmd)}")
            await broadcast(job_id, f"$ {' '.join(cmd)}")

            exit_code = 1
            async for line in run_container(cmd):
                if line.startswith("__EXIT_CODE__:"):
                    exit_code = int(line.split(":")[1])
                else:
                    append_log(job_id, line)
                    await broadcast(job_id, line)

            status = "completed" if exit_code == 0 else "failed"
            update_job(
                job_id,
                status=status,
                finished_at=now_iso(),
                exit_code=exit_code,
            )
            log.info(f"Job {job_id} {status} (exit code {exit_code})")
            await broadcast(job_id, f"\n=== Job {status} (exit code {exit_code}) ===")

        except asyncio.CancelledError:
            update_job(job_id, status="cancelled", finished_at=now_iso())
            log.info(f"Job {job_id} cancelled")
            await broadcast(job_id, "\n=== Job cancelled ===")
        except Exception as e:
            update_job(job_id, status="failed", finished_at=now_iso())
            log.error(f"Job {job_id} error: {e}")
            append_log(job_id, f"ERROR: {e}")
            await broadcast(job_id, f"ERROR: {e}")
        finally:
            queue.task_done()
