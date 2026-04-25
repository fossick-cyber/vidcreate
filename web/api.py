#!/usr/bin/env python3
"""VidCreate Web API — upload clips, manage library, trigger video generation."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

BASE_DIR = Path("/opt/vidcreate")
INPUT_DIR = BASE_DIR / "input_videos"
OUTPUT_DIR = BASE_DIR / "output"
JOBS_DIR = BASE_DIR / "web" / "jobs"

_venv_python = BASE_DIR / "venv" / "bin" / "python3"
VENV_PYTHON = os.environ.get("VIDCREATE_PYTHON") or (str(_venv_python) if _venv_python.exists() else "/usr/local/bin/python3")
VIDCREATE_PY = str(BASE_DIR / "vidcreate.py")

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}

app = Flask(__name__)

# Ensure dirs exist
INPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
JOBS_DIR.mkdir(parents=True, exist_ok=True)


def slugify(value: str) -> str:
    import re
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-{2,}", "-", value).strip("-")
    return value or "untitled"


# ─── Library ────────────────────────────────────────────────────────────────────

@app.route("/api/library")
def list_library():
    """List all subjects and their clips."""
    subjects = []
    if INPUT_DIR.exists():
        for folder in sorted(INPUT_DIR.iterdir()):
            if folder.is_dir():
                clips = []
                for f in sorted(folder.iterdir()):
                    if f.is_file() and f.suffix.lower() in VIDEO_EXTS:
                        clips.append({
                            "name": f.name,
                            "size": f.stat().st_size,
                            "modified": f.stat().st_mtime,
                        })
                subjects.append({
                    "name": folder.name,
                    "clip_count": len(clips),
                    "clips": clips,
                    "total_size": sum(c["size"] for c in clips),
                })
    return jsonify(subjects)


@app.route("/api/library/<subject>", methods=["DELETE"])
def delete_subject(subject):
    """Delete an entire subject folder."""
    folder = INPUT_DIR / subject
    if not folder.exists():
        return jsonify({"error": "Subject not found"}), 404
    shutil.rmtree(folder)
    return jsonify({"ok": True})


@app.route("/api/library/<subject>/<filename>", methods=["DELETE"])
def delete_clip(subject, filename):
    """Delete a single clip."""
    clip = INPUT_DIR / subject / filename
    if not clip.exists():
        return jsonify({"error": "Clip not found"}), 404
    clip.unlink()
    # Remove empty folder
    folder = INPUT_DIR / subject
    if folder.exists() and not any(folder.iterdir()):
        folder.rmdir()
    return jsonify({"ok": True})


# ─── Upload ─────────────────────────────────────────────────────────────────────

@app.route("/api/upload", methods=["POST"])
def upload_clips():
    """Upload video clips to a subject folder."""
    subject = request.form.get("subject", "").strip()
    if not subject:
        return jsonify({"error": "subject is required"}), 400

    subject_slug = slugify(subject)
    dest = INPUT_DIR / subject_slug
    dest.mkdir(parents=True, exist_ok=True)

    files = request.files.getlist("files")
    if not files:
        return jsonify({"error": "No files uploaded"}), 400

    saved = []
    for f in files:
        if not f.filename:
            continue
        ext = Path(f.filename).suffix.lower()
        if ext not in VIDEO_EXTS:
            continue
        safe_name = Path(f.filename).name
        save_path = dest / safe_name
        # Avoid overwrites — append counter
        counter = 1
        while save_path.exists():
            stem = Path(f.filename).stem
            save_path = dest / f"{stem}_{counter}{ext}"
            counter += 1
        f.save(str(save_path))
        saved.append(save_path.name)

    return jsonify({"subject": subject_slug, "uploaded": saved, "count": len(saved)})


# ─── Chunked Upload ─────────────────────────────────────────────────────────────

_chunk_sessions: dict[str, dict] = {}

@app.route("/api/upload/init", methods=["POST"])
def upload_init():
    """Initialise a chunked upload session."""
    data = request.get_json(force=True)
    subject = slugify(data.get("subject", ""))
    filename = data.get("filename", "")
    total_chunks = data.get("totalChunks", 1)
    if not subject or not filename:
        return jsonify({"error": "subject and filename required"}), 400

    session_id = uuid.uuid4().hex[:12]
    dest = INPUT_DIR / subject
    dest.mkdir(parents=True, exist_ok=True)

    ext = Path(filename).suffix.lower()
    safe_name = Path(filename).name
    save_path = dest / safe_name
    counter = 1
    while save_path.exists():
        stem = Path(filename).stem
        save_path = dest / f"{stem}_{counter}{ext}"
        counter += 1

    _chunk_sessions[session_id] = {
        "subject": subject,
        "path": str(save_path),
        "total": total_chunks,
        "received": set(),
    }
    return jsonify({"sessionId": session_id, "targetPath": save_path.name})


@app.route("/api/upload/chunk", methods=["POST"])
def upload_chunk():
    """Receive one chunk of a file."""
    session_id = request.form.get("sessionId", "")
    chunk_index = int(request.form.get("chunkIndex", "0"))
    session = _chunk_sessions.get(session_id)
    if not session:
        return jsonify({"error": "Invalid session"}), 400

    chunk = request.files.get("chunk")
    if not chunk:
        return jsonify({"error": "No chunk data"}), 400

    mode = "ab" if chunk_index > 0 else "wb"
    with open(session["path"], mode) as f:
        f.write(chunk.read())
    session["received"].add(chunk_index)

    done = len(session["received"]) >= session["total"]
    if done:
        del _chunk_sessions[session_id]

    return jsonify({"ok": True, "done": done, "received": len(session.get("received", set()))})


# ─── Jobs (generate videos) ────────────────────────────────────────────────────

def _load_jobs() -> list[dict]:
    jobs = []
    for f in sorted(JOBS_DIR.glob("*.json"), reverse=True):
        try:
            jobs.append(json.loads(f.read_text()))
        except Exception:
            pass
    return jobs


def _save_job(job: dict) -> None:
    path = JOBS_DIR / f"{job['id']}.json"
    path.write_text(json.dumps(job, default=str))


def _run_job(job: dict) -> None:
    """Run vidcreate in a subprocess and track output."""
    log_path = JOBS_DIR / f"{job['id']}.log"
    try:
        job["status"] = "running"
        job["started_at"] = datetime.now(timezone.utc).isoformat()
        _save_job(job)

        cmd = job["command"]
        with open(log_path, "w") as log_f:
            proc = subprocess.Popen(
                cmd,
                stdout=log_f,
                stderr=subprocess.STDOUT,
                cwd=str(BASE_DIR),
            )
            job["pid"] = proc.pid
            _save_job(job)
            proc.wait()

        job["exit_code"] = proc.returncode
        job["status"] = "completed" if proc.returncode == 0 else "failed"
        job["finished_at"] = datetime.now(timezone.utc).isoformat()

        # Collect output videos created after job start
        start_ts = datetime.fromisoformat(job["started_at"]).timestamp()
        output_subject = OUTPUT_DIR / job.get("subject", "")
        outputs = []
        for search_dir in [output_subject, OUTPUT_DIR]:
            if search_dir.exists():
                for f in search_dir.rglob("*.mp4"):
                    if f.stat().st_mtime >= start_ts:
                        try:
                            rel = f.relative_to(OUTPUT_DIR)
                        except ValueError:
                            rel = f.name
                        outputs.append(str(rel))
        job["outputs"] = sorted(set(outputs))
        _save_job(job)
    except Exception as exc:
        job["status"] = "failed"
        job["error"] = str(exc)
        job["finished_at"] = datetime.now(timezone.utc).isoformat()
        _save_job(job)


@app.route("/api/generate", methods=["POST"])
def generate():
    """Start a vidcreate job."""
    data = request.get_json(force=True)
    mode = data.get("mode", "uk-comedy")
    subject = data.get("subject", "")
    count = int(data.get("count", 2))
    render = data.get("render", True)
    generate_images = data.get("generateImages", False)
    generate_music = data.get("generateMusic", False)
    text_provider = data.get("textProvider", "openai")
    landscape = data.get("landscape", False)
    long_form = data.get("longForm", False)
    target_duration = int(data.get("targetDuration", 0))
    extra_args = data.get("extraArgs", [])

    # Build command
    cmd = [VENV_PYTHON, VIDCREATE_PY, "--mode", mode]
    if subject:
        cmd += ["--town", subject]
    cmd += ["--count-per-town", str(count)]
    if render:
        cmd.append("--render")
    if generate_images:
        cmd.append("--generate-images")
    if generate_music:
        cmd.append("--generate-music")
    if text_provider == "claude":
        cmd += ["--text-provider", "claude"]
    if landscape:
        cmd.append("--landscape")
    if long_form:
        cmd.append("--long-form")
    if target_duration > 0:
        cmd += ["--target-duration", str(target_duration)]
    if extra_args:
        cmd += extra_args

    job_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
    job = {
        "id": job_id,
        "mode": mode,
        "subject": subject,
        "count": count,
        "command": cmd,
        "status": "queued",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "outputs": [],
    }
    _save_job(job)

    thread = threading.Thread(target=_run_job, args=(job,), daemon=True)
    thread.start()

    return jsonify({"id": job_id, "status": "queued"})


@app.route("/api/jobs")
def list_jobs():
    return jsonify(_load_jobs()[:50])


@app.route("/api/jobs/<job_id>")
def get_job(job_id):
    path = JOBS_DIR / f"{job_id}.json"
    if not path.exists():
        return jsonify({"error": "Job not found"}), 404
    return jsonify(json.loads(path.read_text()))


@app.route("/api/jobs/<job_id>/log")
def get_job_log(job_id):
    log_path = JOBS_DIR / f"{job_id}.log"
    if not log_path.exists():
        return "", 204
    # Return last 200 lines
    lines = log_path.read_text(errors="replace").splitlines()
    tail = lines[-200:] if len(lines) > 200 else lines
    return "\n".join(tail), 200, {"Content-Type": "text/plain; charset=utf-8"}


# ─── Output videos ──────────────────────────────────────────────────────────────

@app.route("/api/outputs")
def list_outputs():
    """List all output videos recursively."""
    videos = []
    if OUTPUT_DIR.exists():
        for f in sorted(OUTPUT_DIR.rglob("*")):
            if f.is_file() and f.suffix.lower() in VIDEO_EXTS:
                try:
                    rel = str(f.relative_to(OUTPUT_DIR))
                except ValueError:
                    rel = f.name
                videos.append({
                    "path": rel,
                    "name": f.name,
                    "size": f.stat().st_size,
                    "modified": f.stat().st_mtime,
                    "subject": f.parent.name if f.parent != OUTPUT_DIR else "",
                })
    return jsonify(videos)


@app.route("/api/outputs/<path:filepath>", methods=["DELETE"])
def delete_output(filepath):
    """Delete an output video."""
    target = OUTPUT_DIR / filepath
    if not target.exists():
        return jsonify({"error": "Not found"}), 404
    target.unlink()
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5060, debug=True)
