"""Build and run Docker commands for vidcreate jobs."""

import asyncio
import os
from typing import AsyncIterator

from web.config import DOCKER_IMAGE, DOCKER_BASE_MOUNT, CONTAINER_BASE, NAS_ROOT


def build_docker_command(job_id: str, params: dict) -> list[str]:
    """Translate job params into a docker run command list."""
    container_name = f"vc-{job_id[:8]}"
    town = params["town"]

    cmd = [
        "docker", "run", "--rm",
        "--name", container_name,
        "--entrypoint", "bash",
        "-v", f"{DOCKER_BASE_MOUNT}:{CONTAINER_BASE}",
    ]

    # Mount NAS source folder if specified
    source_folder = params.get("source_folder", "")
    if source_folder:
        nas_path = str(NAS_ROOT / source_folder).replace("\\", "/")
        cmd.extend(["-v", f"{nas_path}:{CONTAINER_BASE}/input_videos/{town}:ro"])

    # Pass music prompt via env var to avoid quoting issues
    music_prompt = params.get("music_prompt", "")
    if music_prompt:
        cmd.extend(["-e", f"MUSIC_PROMPT={music_prompt}"])

    # Build the inner python command
    inner_parts = [f"python3 {CONTAINER_BASE}/vidcreate.py"]
    inner_parts.append(f"--base-dir {CONTAINER_BASE}")
    inner_parts.append(f"--town {town}")
    inner_parts.append(f"--mode {params['mode']}")
    inner_parts.append(f"--count-per-town {params.get('count_per_town', 1)}")
    inner_parts.append(f"--target-duration {params.get('target_duration', 90)}")
    inner_parts.append(f"--audio-speed {params.get('audio_speed', 1.0)}")
    inner_parts.append(f"--seed {params.get('seed', 42)}")
    inner_parts.append(f"--music-volume {params.get('music_volume', 0.12)}")

    if params.get("render"):
        inner_parts.append("--render")
    if params.get("generate_music"):
        inner_parts.append("--generate-music")
    if params.get("music_only"):
        inner_parts.append("--music-only")
    if params.get("landscape"):
        inner_parts.append("--landscape")
    if params.get("long_form"):
        inner_parts.append("--long-form")
    if params.get("cut_to_beat"):
        inner_parts.append("--cut-to-beat")
        inner_parts.append(f"--beats-per-cut {params.get('beats_per_cut', 4)}")

    clip_max = params.get("clip_max_duration", 0)
    if clip_max > 0:
        inner_parts.append(f"--clip-max-duration {clip_max}")

    tts_voice = params.get("tts_voice", "")
    if tts_voice:
        inner_parts.append(f"--tts-voice {tts_voice}")

    audio_instructions = params.get("audio_instructions", "")
    if audio_instructions:
        inner_parts.append(f'--audio-instructions "{audio_instructions}"')

    town_display = params.get("town_display", "")
    if town_display:
        inner_parts.append(f'--town-display "{town_display}"')

    clip_filter = params.get("clip_filter", "")
    if clip_filter:
        inner_parts.append(f"--clip-filter {clip_filter}")

    output_dir = params.get("output_dir", "")
    if output_dir:
        inner_parts.append(f"--output-dir {output_dir}")

    if music_prompt:
        inner_parts.append('--music-prompt "$MUSIC_PROMPT"')

    # Handle librosa for beat-sync mode
    prefix = ""
    if params.get("cut_to_beat"):
        prefix = "pip install librosa -q && "

    inner_cmd = prefix + " ".join(inner_parts)
    cmd.extend([DOCKER_IMAGE, "-c", inner_cmd])

    return cmd


async def run_container(cmd: list[str]) -> AsyncIterator[str]:
    """Run a Docker container and yield stdout/stderr lines."""
    env = os.environ.copy()
    env["MSYS_NO_PATHCONV"] = "1"

    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        env=env,
    )

    async for line in process.stdout:
        yield line.decode("utf-8", errors="replace").rstrip("\n")

    exit_code = await process.wait()
    yield f"__EXIT_CODE__:{exit_code}"


async def stop_container(job_id: str):
    """Stop a running container by job ID."""
    container_name = f"vc-{job_id[:8]}"
    process = await asyncio.create_subprocess_exec(
        "docker", "stop", container_name,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    await process.wait()
