#!/usr/bin/env python3
"""
cartoon_create.py — Render a cartoon drama from still images + a JSON script.

Workflow:
  1. Read scripts/<slug>.json for shot list (images, dialogue, durations, speakers)
  2. For each shot: animate the image via RunPod img2vid (or Ken Burns fallback)
  3. Generate TTS audio per dialogue line via OpenAI gpt-4o-tts
  4. Mix TTS + background music (fal.ai stable-audio)
  5. FFmpeg concat all shots into final video
  6. Output to output/<slug>/<slug>.mp4 with matching .txt sidecar

Environment variables (from env.sh):
  OPENAI_API_KEY              — required for TTS
  RUNPOD_API_KEY              — required for img2vid animation
  RUNPOD_IMG2VID_ENDPOINT_ID  — RunPod endpoint for image-to-video (e.g. svd-xt)
  FAL_KEY                     — optional, for background music generation

Usage:
  python cartoon_create.py --script scripts/soldier.json [--render] [--dry-run]
  python cartoon_create.py --script scripts/soldier.json --render --landscape
"""

import argparse
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# ── Defaults ──────────────────────────────────────────────────────────────────

BASE_DIR = Path(__file__).parent
INPUT_IMAGES_DIR = BASE_DIR / "input_videos" / "african cartoon 1"
OUTPUT_DIR = BASE_DIR / "output"
TEMP_DIR = BASE_DIR / "temp" / "cartoon"
AUDIO_DIR = BASE_DIR / "audio" / "cartoon"

# Video dimensions — portrait (9:16) by default, landscape (16:9) with --landscape
PORTRAIT_W, PORTRAIT_H = 1080, 1920
LANDSCAPE_W, LANDSCAPE_H = 1920, 1080
DEFAULT_FPS = 24

# RunPod
RUNPOD_IMG2VID_ENDPOINT_ID = os.getenv("RUNPOD_IMG2VID_ENDPOINT_ID", "")
RUNPOD_API_KEY = os.getenv("RUNPOD_API_KEY", "")

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
TTS_MODEL = "gpt-4o-mini-tts"

# fal.ai music
FAL_KEY = os.getenv("FAL_KEY", "")
FAL_MUSIC_MODEL = "fal-ai/stable-audio"
FAL_MUSIC_CHUNK_MAX = 47

# ── Logging ───────────────────────────────────────────────────────────────────

def log(msg: str) -> None:
    print(msg, flush=True)


def run_cmd(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(cmd, capture_output=False, text=True)
    if check and result.returncode != 0:
        raise RuntimeError(f"Command failed (exit {result.returncode}): {' '.join(cmd)}")
    return result


# ── RunPod helpers (reused from vidcreate.py pattern) ─────────────────────────

def submit_runpod_job(endpoint_id: str, api_key: str, payload: dict) -> str:
    import requests
    url = f"https://api.runpod.ai/v2/{endpoint_id}/run"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    response = requests.post(url, headers=headers, json=payload, timeout=60)
    response.raise_for_status()
    data = response.json()
    job_id = data.get("id")
    if not job_id:
        raise RuntimeError(f"RunPod did not return a job id: {data}")
    return job_id


def poll_runpod_job(endpoint_id: str, api_key: str, job_id: str, timeout_seconds: int = 600) -> dict:
    import requests
    url = f"https://api.runpod.ai/v2/{endpoint_id}/status/{job_id}"
    headers = {"Authorization": f"Bearer {api_key}"}
    started = time.time()
    while time.time() - started < timeout_seconds:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        status = data.get("status")
        if status == "COMPLETED":
            return data
        if status in {"FAILED", "TIMED_OUT", "CANCELLED"}:
            raise RuntimeError(f"RunPod job {job_id} failed: {json.dumps(data, indent=2)}")
        time.sleep(3)
    raise TimeoutError(f"Timed out waiting for RunPod job {job_id}")


def _decode_base64_to_file(data: str, out_path: Path) -> Path:
    if data.startswith("data:"):
        data = data.split(",", 1)[1]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(base64.b64decode(data))
    return out_path


def _download_url_to_file(url: str, out_path: Path) -> Path:
    import requests
    out_path.parent.mkdir(parents=True, exist_ok=True)
    r = requests.get(url, timeout=120, stream=True)
    r.raise_for_status()
    with open(out_path, "wb") as f:
        for chunk in r.iter_content(chunk_size=65536):
            f.write(chunk)
    return out_path


def save_runpod_video(output: Any, out_path: Path) -> Path | None:
    """Extract a video file from a RunPod result payload and save it."""
    candidates: list[Any] = []
    if isinstance(output, dict):
        for key in ("video", "video_url", "output", "result", "data"):
            if key in output:
                candidates.append(output[key])
    if isinstance(output, list):
        candidates = output

    for candidate in candidates:
        if isinstance(candidate, str):
            if candidate.startswith("http"):
                return _download_url_to_file(candidate, out_path)
            if len(candidate) > 200:  # likely base64
                return _decode_base64_to_file(candidate, out_path)
        if isinstance(candidate, dict):
            for key in ("url", "video_url", "signed_url"):
                if candidate.get(key):
                    return _download_url_to_file(str(candidate[key]), out_path)
            for key in ("base64", "b64_json", "video", "data"):
                if candidate.get(key):
                    return _decode_base64_to_file(str(candidate[key]), out_path)
    return None


# ── Image-to-video via RunPod ─────────────────────────────────────────────────

def animate_image_runpod(
    image_path: Path,
    output_path: Path,
    motion_hint: str,
    duration: float,
) -> Path | None:
    """Submit an image to RunPod img2vid endpoint. Returns output_path on success, None on failure."""
    if not RUNPOD_API_KEY or not RUNPOD_IMG2VID_ENDPOINT_ID:
        return None

    if output_path.exists():
        log(f"    [cache] {output_path.name}")
        return output_path

    log(f"    [runpod img2vid] {image_path.name} -> {output_path.name}")

    # Encode image as base64
    img_b64 = base64.b64encode(image_path.read_bytes()).decode()
    img_data_uri = f"data:image/jpeg;base64,{img_b64}"

    # Motion descriptions for Seedance conditioning
    motion_prompts = {
        "slow_zoom_in": "slow cinematic zoom in, camera moves gently forward, stable, dramatic",
        "push_in": "slow push in towards subject, camera drifts forward, cinematic",
        "pan_left": "slow cinematic pan left, smooth camera movement",
        "pan_right": "slow cinematic pan right, smooth camera movement",
        "zoom_out": "slow cinematic zoom out, camera pulls back to reveal",
    }
    motion_desc = motion_prompts.get(motion_hint, "slow cinematic camera movement, stable, dramatic")

    # Seedance v1.5 Pro i2v payload
    payload = {
        "input": {
            "image": img_data_uri,
            "prompt": motion_desc,
            "duration": min(int(duration), 10),  # Seedance max ~10s
            "resolution": "720p",
            "fps": DEFAULT_FPS,
            "seed": int(hashlib.md5(str(output_path).encode()).hexdigest()[:8], 16) % 999999,
        }
    }

    try:
        job_id = submit_runpod_job(RUNPOD_IMG2VID_ENDPOINT_ID, RUNPOD_API_KEY, payload)
        log(f"    [runpod] job {job_id} submitted, polling...")
        result = poll_runpod_job(RUNPOD_IMG2VID_ENDPOINT_ID, RUNPOD_API_KEY, job_id)
        saved = save_runpod_video(result.get("output", result), output_path)
        if saved:
            log(f"    [runpod] saved -> {output_path.name}")
            return saved
        log(f"    [runpod] could not extract video from result")
        return None
    except Exception as exc:
        log(f"    [runpod] img2vid failed: {exc} — falling back to Ken Burns")
        return None


# ── Ken Burns (zoompan) fallback ──────────────────────────────────────────────

def render_ken_burns(
    image_path: Path,
    output_path: Path,
    duration: float,
    motion_hint: str,
    width: int,
    height: int,
) -> Path:
    """Animate a still image with zoompan and output a silent video segment."""
    frames = max(1, int(duration * DEFAULT_FPS))

    motion_id = {
        "slow_zoom_in": 0,
        "push_in": 0,
        "zoom_out": 1,
        "pan_right": 2,
        "pan_left": 3,
        "pan_down": 4,
        "pan_up": 5,
    }.get(motion_hint, int(hashlib.md5(str(output_path).encode()).hexdigest()[:8], 16) % 6)

    if motion_id == 0:    # zoom in, center
        z = f"1+0.3*on/{frames}"
        x, y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif motion_id == 1:  # zoom out, center
        z = f"1.3-0.3*on/{frames}"
        x, y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif motion_id == 2:  # zoom in + pan right
        z = f"1+0.25*on/{frames}"
        x, y = f"(iw-iw/zoom)*on/{frames}", "ih/2-(ih/zoom/2)"
    elif motion_id == 3:  # zoom in + pan left
        z = f"1+0.25*on/{frames}"
        x, y = f"(iw-iw/zoom)*(1-on/{frames})", "ih/2-(ih/zoom/2)"
    elif motion_id == 4:  # zoom in + pan down
        z = f"1+0.25*on/{frames}"
        x, y = "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*on/{frames}"
    else:                 # zoom in + pan up
        z = f"1+0.25*on/{frames}"
        x, y = "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*(1-on/{frames})"

    # Scale 2x before zoompan for sub-pixel precision (same technique as vidcreate.py)
    vf = (
        f"scale={width * 2}:{height * 2}:"
        f"force_original_aspect_ratio=increase:flags=lanczos,"
        f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:"
        f"s={width}x{height}:fps={DEFAULT_FPS},"
        f"setsar=1"
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1",
        "-i", str(image_path),
        "-t", f"{duration:.3f}",
        "-vf", vf,
        "-an",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        str(output_path),
    ]
    run_cmd(cmd)
    return output_path


# ── Resize RunPod video to target dimensions ──────────────────────────────────

def resize_video_segment(src: Path, out: Path, width: int, height: int, duration: float) -> Path:
    """Resize and trim a video segment to exact dimensions and duration."""
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-i", str(src),
        "-t", f"{duration:.3f}",
        "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
               f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,setsar=1",
        "-an",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        str(out),
    ]
    run_cmd(cmd)
    return out


def resize_and_loop_video(src: Path, out: Path, width: int, height: int, duration: float) -> Path:
    """Resize a RunPod video to target dimensions, looping if needed to fill duration."""
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-stream_loop", "-1",  # loop input indefinitely
        "-i", str(src),
        "-t", f"{duration:.3f}",
        "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
               f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,setsar=1",
        "-an",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        str(out),
    ]
    run_cmd(cmd)
    return out


# ── TTS generation ────────────────────────────────────────────────────────────

def generate_tts(
    text: str,
    voice: str,
    instructions: str,
    output_path: Path,
) -> Path:
    """Generate TTS audio via OpenAI gpt-4o-tts and save as MP3."""
    if output_path.exists():
        log(f"    [cache tts] {output_path.name}")
        return output_path

    from openai import OpenAI
    client = OpenAI(api_key=OPENAI_API_KEY)

    log(f"    [tts] {voice}: {text[:60]}...")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    response = client.audio.speech.create(
        model=TTS_MODEL,
        voice=voice,
        input=text,
        instructions=instructions,
    )
    response.stream_to_file(str(output_path))
    return output_path


def get_audio_duration(path: Path) -> float:
    """Return duration in seconds using ffprobe."""
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    return float(result.stdout.strip() or "0")


# ── Music generation (fal.ai) ─────────────────────────────────────────────────

def generate_fal_music(prompt: str, duration: int, output_path: Path) -> Path | None:
    """Generate background music via fal.ai stable-audio."""
    if not FAL_KEY:
        log("  [music] FAL_KEY not set — skipping music")
        return None
    if output_path.exists():
        log(f"  [cache music] {output_path.name}")
        return output_path

    try:
        import fal_client
    except ImportError:
        log("  [music] fal-client not installed — skipping")
        return None

    os.environ["FAL_KEY"] = FAL_KEY
    output_path.parent.mkdir(parents=True, exist_ok=True)

    chunk_sec = FAL_MUSIC_CHUNK_MAX
    chunks_needed = max(1, -(-duration // chunk_sec))  # ceil division
    chunk_paths: list[Path] = []

    for i in range(int(chunks_needed)):
        chunk_path = output_path.with_stem(f"{output_path.stem}_chunk{i}")
        if chunk_path.exists():
            chunk_paths.append(chunk_path)
            continue
        log(f"  [music] generating chunk {i+1}/{int(chunks_needed)} ({chunk_sec}s)...")
        try:
            result = fal_client.subscribe(
                FAL_MUSIC_MODEL,
                arguments={"prompt": prompt, "seconds_total": chunk_sec, "steps": 100},
            )
            audio_url = result.get("audio_file", {}).get("url") or result.get("url")
            if audio_url:
                _download_url_to_file(audio_url, chunk_path)
                chunk_paths.append(chunk_path)
        except Exception as exc:
            log(f"  [music] chunk {i} failed: {exc}")

    if not chunk_paths:
        return None

    # Re-encode chunks to proper MP3 (fal.ai returns WAV despite .mp3 extension)
    encoded_chunks: list[Path] = []
    for i, chunk_path in enumerate(chunk_paths):
        enc_path = output_path.with_stem(f"{output_path.stem}_enc{i}")
        if not enc_path.exists():
            cmd = ["ffmpeg", "-y", "-i", str(chunk_path),
                   "-c:a", "libmp3lame", "-q:a", "4", str(enc_path)]
            run_cmd(cmd)
        encoded_chunks.append(enc_path)

    if len(encoded_chunks) == 1:
        shutil.copy(encoded_chunks[0], output_path)
    else:
        list_path = output_path.with_stem(f"{output_path.stem}_chunks")
        list_path.write_text("\n".join(f"file '{p}'" for p in encoded_chunks))
        cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
               "-i", str(list_path), "-c", "copy", str(output_path)]
        run_cmd(cmd)

    return output_path


# ── Assemble a single shot ────────────────────────────────────────────────────

def render_shot(
    shot: dict,
    scene_id: int,
    shot_idx: int,
    characters: dict,
    temp_dir: Path,
    audio_dir: Path,
    width: int,
    height: int,
    dry_run: bool = False,
) -> tuple[Path, float]:
    """
    Render one shot: animate image + generate TTS.
    Returns (silent_video_path, actual_duration).
    """
    image_name = shot["image"]
    image_path = INPUT_IMAGES_DIR / image_name
    if not image_path.exists():
        # Try with spaces normalised
        candidates = list(INPUT_IMAGES_DIR.glob("*"))
        match = next((p for p in candidates if p.name.lower() == image_name.lower()), None)
        if match:
            image_path = match
        else:
            raise FileNotFoundError(f"Image not found: {image_path}")

    duration = float(shot.get("duration", 4.0))
    motion = shot.get("motion", "slow_zoom_in")
    speaker = shot.get("speaker")
    dialogue = shot.get("dialogue")

    shot_slug = f"s{scene_id:02d}_sh{shot_idx:02d}"

    # ── Generate TTS first so we can adjust duration to match ──────────────
    tts_path: Path | None = None
    if dialogue and speaker and not dry_run:
        char = characters.get(speaker, {})
        voice = char.get("voice", "onyx")
        instructions = char.get("instructions", "Nigerian English, natural delivery")
        tts_filename = f"{shot_slug}_{hashlib.md5(dialogue.encode()).hexdigest()[:8]}.mp3"
        tts_path = audio_dir / tts_filename
        tts_path = generate_tts(dialogue, voice, instructions, tts_path)
        # Use TTS duration + 0.5s padding, but not less than the specified duration
        tts_dur = get_audio_duration(tts_path)
        duration = max(duration, tts_dur + 0.5)

    if dry_run:
        log(f"  [dry-run] scene {scene_id} shot {shot_idx}: {image_name} ({duration:.1f}s)"
            + (f" | {speaker}: {dialogue[:50]}" if dialogue else ""))
        return temp_dir / f"{shot_slug}_silent.mp4", duration

    # ── Animate image ──────────────────────────────────────────────────────
    raw_anim_path = temp_dir / f"{shot_slug}_raw.mp4"
    silent_path = temp_dir / f"{shot_slug}_silent.mp4"

    if silent_path.exists():
        log(f"  [cache] {silent_path.name}")
        return silent_path, duration

    # Try RunPod img2vid first
    runpod_path = temp_dir / f"{shot_slug}_runpod.mp4"
    anim_result = animate_image_runpod(image_path, runpod_path, motion, duration)

    if anim_result and anim_result.exists():
        # Resize + loop to exact dimensions and duration
        resize_and_loop_video(anim_result, silent_path, width, height, duration)
    else:
        # Ken Burns fallback
        log(f"  [ken burns] {image_name}")
        render_ken_burns(image_path, silent_path, duration, motion, width, height)

    return silent_path, duration


# ── Mix audio onto a silent video segment ─────────────────────────────────────

def mix_audio_on_shot(
    video_path: Path,
    tts_path: Path | None,
    music_path: Path | None,
    output_path: Path,
    duration: float,
    tts_start: float = 0.0,
    music_volume: float = 0.12,
) -> Path:
    """Mix TTS + ducked music onto a silent video segment."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if not tts_path and not music_path:
        return video_path

    inputs = ["-i", str(video_path)]
    filter_parts = []
    audio_labels = []

    if tts_path:
        inputs += ["-i", str(tts_path)]
        tts_idx = len(audio_labels) + 1
        filter_parts.append(f"[{tts_idx}:a]adelay={int(tts_start*1000)}|{int(tts_start*1000)},volume=1.5[tts]")
        audio_labels.append("[tts]")

    if music_path:
        inputs += ["-i", str(music_path)]
        mus_idx = len(audio_labels) + 1
        filter_parts.append(f"[{mus_idx}:a]volume={music_volume}[bgm]")
        audio_labels.append("[bgm]")

    if len(audio_labels) > 1:
        filter_parts.append(f"{''.join(audio_labels)}amix=inputs={len(audio_labels)}:duration=first[aout]")
        audio_map = "[aout]"
    else:
        audio_map = audio_labels[0]

    cmd = (
        ["ffmpeg", "-y"]
        + inputs
        + ["-filter_complex", ";".join(filter_parts)]
        + ["-map", "0:v", "-map", audio_map]
        + ["-t", f"{duration:.3f}"]
        + ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k"]
        + [str(output_path)]
    )
    run_cmd(cmd)
    return output_path


# ── Concatenate all shots into final video ───────────────────────────────────

def concat_shots(shot_paths: list[Path], output_path: Path) -> Path:
    """FFmpeg concat all shot video files into one final video."""
    list_path = output_path.with_stem(f"{output_path.stem}_concat_list")
    list_path.write_text("\n".join(f"file '{p.resolve()}'" for p in shot_paths))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(list_path),
        "-c:v", "libx264", "-c:a", "aac",
        "-pix_fmt", "yuv420p",
        str(output_path),
    ]
    run_cmd(cmd)
    list_path.unlink(missing_ok=True)
    return output_path


# ── Write .txt sidecar ────────────────────────────────────────────────────────

def write_sidecar(output_path: Path, script: dict) -> None:
    title = script.get("title", "Nigerian Drama")
    scene_names = [s.get("name", f"Scene {s['id']}") for s in script.get("scenes", [])]

    chapters = []
    t = 0
    for scene in script.get("scenes", []):
        mm = int(t) // 60
        ss = int(t) % 60
        scene_name = scene.get('name', f"Scene {scene['id']}")
        chapters.append(f"{mm:02d}:{ss:02d} - {scene_name}")
        t += sum(shot.get("duration", 4.0) for shot in scene.get("shots", []))

    tags = "#NigerianDrama #AfricanStory #NigerianEnglish #Drama #ShortFilm #Cartoon #Animation"
    description = (
        f"A Nigerian drama cartoon — {title}\n\n"
        f"An animated short film about love, loss, and a soldier who came home too late.\n\n"
        + "\n".join(chapters)
    )

    txt_path = output_path.with_suffix(".txt")
    txt_path.write_text(f"{title}\n\n{description}\n\n{tags}\n", encoding="utf-8")
    log(f"  Wrote sidecar: {txt_path.name}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    # Load env files — .env_docker (KEY=VALUE) and env.sh (export KEY=VALUE)
    for env_file, prefix in [(BASE_DIR / ".env_docker", ""), (BASE_DIR / "env.sh", "export ")]:
        if env_file.exists():
            for line in env_file.read_text().splitlines():
                line = line.strip()
                if prefix:
                    if not line.startswith(prefix):
                        continue
                    line = line[len(prefix):]
                if "=" not in line or line.startswith("#"):
                    continue
                k, v = line.split("=", 1)
                v = v.strip().strip('"').strip("'")
                os.environ.setdefault(k.strip(), v)

    global OPENAI_API_KEY, RUNPOD_API_KEY, RUNPOD_IMG2VID_ENDPOINT_ID, FAL_KEY
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    RUNPOD_API_KEY = os.getenv("RUNPOD_API_KEY", "")
    RUNPOD_IMG2VID_ENDPOINT_ID = os.getenv("RUNPOD_IMG2VID_ENDPOINT_ID", "")
    FAL_KEY = os.getenv("FAL_KEY", "")

    parser = argparse.ArgumentParser(description="Render a cartoon drama from still images")
    parser.add_argument("--script", default="scripts/soldier.json",
                        help="Path to JSON script file (default: scripts/soldier.json)")
    parser.add_argument("--render", action="store_true",
                        help="Render the final video (default: dry run)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Show shot list without rendering")
    parser.add_argument("--landscape", action="store_true",
                        help="Render in landscape 1920x1080 instead of portrait 1080x1920")
    parser.add_argument("--no-music", action="store_true",
                        help="Skip background music generation")
    parser.add_argument("--music-volume", type=float, default=0.12,
                        help="Background music volume relative to TTS (default: 0.12)")
    parser.add_argument("--output-dir", default=None,
                        help="Override output directory")
    parser.add_argument("--scene", type=int, default=None,
                        help="Render only this scene number (for testing)")
    args = parser.parse_args()

    dry_run = args.dry_run or not args.render

    # Dimensions
    width = LANDSCAPE_W if args.landscape else PORTRAIT_W
    height = LANDSCAPE_H if args.landscape else PORTRAIT_H

    # Load script
    script_path = Path(args.script)
    if not script_path.is_absolute():
        script_path = BASE_DIR / script_path
    script = json.loads(script_path.read_text(encoding="utf-8"))

    output_slug = script.get("output_slug", script_path.stem)
    title = script.get("title", output_slug)
    characters = script.get("characters", {})
    music_prompt = script.get("music_prompt", "dramatic cinematic soundtrack")

    out_dir = Path(args.output_dir) if args.output_dir else OUTPUT_DIR / output_slug
    temp_dir = TEMP_DIR / output_slug
    audio_dir = AUDIO_DIR / output_slug
    final_output = out_dir / f"{output_slug}.mp4"

    if not dry_run:
        temp_dir.mkdir(parents=True, exist_ok=True)
        audio_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)

    log("=" * 60)
    log(f"  CARTOON CREATE — {title}")
    log(f"  {width}x{height}  |  {'DRY RUN' if dry_run else 'RENDERING'}")
    log(f"  RunPod img2vid: {'YES - ' + RUNPOD_IMG2VID_ENDPOINT_ID if RUNPOD_IMG2VID_ENDPOINT_ID else 'NO - using Ken Burns fallback'}")
    log("=" * 60)

    scenes = script.get("scenes", [])
    if args.scene is not None:
        scenes = [s for s in scenes if s["id"] == args.scene]
        if not scenes:
            log(f"ERROR: Scene {args.scene} not found in script")
            sys.exit(1)

    # Count total shots
    total_shots = sum(len(s.get("shots", [])) for s in scenes)
    total_duration = sum(
        shot.get("duration", 4.0)
        for scene in scenes
        for shot in scene.get("shots", [])
    )
    log(f"  {len(scenes)} scenes, {total_shots} shots, ~{total_duration:.0f}s estimated")
    log("")

    if dry_run:
        for scene in scenes:
            log(f"Scene {scene['id']}: {scene.get('name', '')}")
            for i, shot in enumerate(scene.get("shots", [])):
                speaker = shot.get("speaker", "")
                dialogue = shot.get("dialogue", "")
                log(f"  [{i+1}] {shot['image']} ({shot.get('duration', 4.0)}s) "
                    f"[{shot.get('motion', 'slow_zoom_in')}]"
                    + (f"\n       {speaker}: {dialogue}" if dialogue else ""))
        log("")
        log(f"Total: ~{total_duration:.0f}s  |  Run with --render to produce video")
        return

    # ── Generate background music ──────────────────────────────────────────
    music_path: Path | None = None
    if not args.no_music:
        music_path = audio_dir / f"{output_slug}_music.mp3"
        music_path = generate_fal_music(music_prompt, int(total_duration + 10), music_path)

    # ── Render all shots ───────────────────────────────────────────────────
    all_shot_paths: list[Path] = []
    shot_num = 0

    for scene in scenes:
        scene_id = scene["id"]
        scene_name = scene.get("name", f"Scene {scene_id}")
        log(f"\n[Scene {scene_id}] {scene_name}")

        for i, shot in enumerate(scene.get("shots", [])):
            shot_num += 1
            shot_slug = f"s{scene_id:02d}_sh{i:02d}"
            speaker = shot.get("speaker")
            dialogue = shot.get("dialogue")

            log(f"  [{shot_num}/{total_shots}] {shot['image']}")

            # Generate TTS
            tts_path: Path | None = None
            if dialogue and speaker:
                char = characters.get(speaker, {})
                voice = char.get("voice", "onyx")
                instructions = char.get("instructions", "Nigerian English, natural")
                tts_filename = f"{shot_slug}_{hashlib.md5(dialogue.encode()).hexdigest()[:8]}.mp3"
                tts_path = audio_dir / tts_filename
                tts_path = generate_tts(dialogue, voice, instructions, tts_path)
                tts_dur = get_audio_duration(tts_path)
                shot["duration"] = max(float(shot.get("duration", 4.0)), tts_dur + 0.5)

            duration = float(shot.get("duration", 4.0))

            # Animate image
            image_path = INPUT_IMAGES_DIR / shot["image"]
            if not image_path.exists():
                candidates = list(INPUT_IMAGES_DIR.glob("*"))
                match = next((p for p in candidates if p.name.lower() == shot["image"].lower()), None)
                if match:
                    image_path = match
                else:
                    raise FileNotFoundError(f"Image not found: {shot['image']}")

            silent_path = temp_dir / f"{shot_slug}_silent.mp4"
            if not silent_path.exists():
                runpod_path = temp_dir / f"{shot_slug}_runpod.mp4"
                anim = animate_image_runpod(image_path, runpod_path, shot.get("motion", "slow_zoom_in"), duration)
                if anim and anim.exists():
                    resize_and_loop_video(anim, silent_path, width, height, duration)
                else:
                    render_ken_burns(image_path, silent_path, duration, shot.get("motion", "slow_zoom_in"), width, height)

            # Determine music offset for this shot
            elapsed = sum(
                s2.get("duration", 4.0)
                for s in scenes for j, s2 in enumerate(s.get("shots", []))
                if s["id"] < scene_id or (s["id"] == scene_id and j < i)
            )

            # Mix audio
            final_shot_path = temp_dir / f"{shot_slug}_final.mp4"
            if not final_shot_path.exists():
                # Trim music to this shot's window
                shot_music_path: Path | None = None
                if music_path and music_path.exists():
                    shot_music_path = temp_dir / f"{shot_slug}_music_trim.mp3"
                    if not shot_music_path.exists():
                        cmd = [
                            "ffmpeg", "-y",
                            "-ss", f"{elapsed:.3f}",
                            "-i", str(music_path),
                            "-t", f"{duration:.3f}",
                            "-c:a", "libmp3lame", "-q:a", "4",
                            str(shot_music_path),
                        ]
                        run_cmd(cmd)

                mix_audio_on_shot(
                    silent_path, tts_path, shot_music_path,
                    final_shot_path, duration,
                    music_volume=args.music_volume,
                )
            else:
                log(f"    [cache] {final_shot_path.name}")

            all_shot_paths.append(final_shot_path)

    # ── Concatenate ────────────────────────────────────────────────────────
    log(f"\nConcatenating {len(all_shot_paths)} shots...")
    concat_shots(all_shot_paths, final_output)

    # ── Sidecar ────────────────────────────────────────────────────────────
    write_sidecar(final_output, script)

    log("")
    log("=" * 60)
    log(f"  DONE: {final_output}")
    log("=" * 60)


if __name__ == "__main__":
    main()
