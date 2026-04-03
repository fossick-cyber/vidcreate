#!/usr/bin/env python3
"""
veo_create.py

Given a topic, use OpenAI to generate ~20 Google Veo video prompts,
then submit each to Google Veo via the Gemini API and download the results.

Environment variables (set in env.sh or export before running):
    OPENAI_API_KEY=...        required
    GOOGLE_API_KEY=...        required
    OPENAI_TEXT_MODEL=...     optional, defaults to gpt-4.1-mini

Example:
    python3 veo_create.py --topic "sunrise over Lagos harbour" --count 20 --output-dir ./veo_output
    python3 veo_create.py --topic "Cornwall fishing villages" --count 5 --duration 8
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from pathlib import Path

def load_env_sh(path: str) -> None:
    env_path = Path(path)
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)

load_env_sh("/opt/vidcreate/env.sh")
load_env_sh(str(Path(__file__).parent / "env.sh"))

try:
    from openai import OpenAI
except ImportError as exc:
    raise SystemExit("Install openai: pip install openai") from exc

try:
    from google import genai
    from google.genai import types as gentypes
except ImportError as exc:
    raise SystemExit("Install google-genai: pip install google-genai") from exc


DEFAULT_TEXT_MODEL = os.getenv("OPENAI_TEXT_MODEL", "gpt-4.1-mini")
VEO_MODEL = "veo-3.0-generate-001"


def log(msg: str) -> None:
    print(msg, flush=True)


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-{2,}", "-", value).strip("-")
    return value or "untitled"


def generate_prompts(
    client: OpenAI,
    *,
    topic: str,
    count: int,
    aspect_ratio: str,
    duration: int,
    model: str,
) -> list[dict]:
    orientation = "vertical portrait (9:16)" if aspect_ratio == "9:16" else "horizontal landscape (16:9)"
    system = """You are an expert at writing short-form video generation prompts for Google Veo.
Write prompts that are vivid, cinematic, and specific.
Each prompt should describe exactly what the camera sees: subject, motion, lighting, mood, shot type.
Return JSON only."""

    user = f"""Create {count} distinct Google Veo video prompts on this topic: "{topic}"

Each video will be {duration} seconds long, {orientation}.

Return a JSON object:
{{
  "prompts": [
    {{
      "title": "short descriptive title",
      "slug": "kebab-case-slug",
      "prompt": "Full Veo prompt — describe the scene, camera movement, lighting, mood, and any motion in detail. Be cinematic and specific. Aim for 2-4 sentences."
    }}
  ]
}}

Rules:
- exactly {count} prompts in the array
- vary the shot types: wide, close-up, aerial, tracking, slow-motion, time-lapse etc.
- vary mood: dramatic, peaceful, energetic, intimate, epic etc.
- make each prompt feel distinctly different from the others
- prompts should work well as standalone short clips
- slugs must be unique kebab-case, no topic name needed
- return JSON only, no markdown fences"""

    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            response = client.responses.create(
                model=model,
                input=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                max_output_tokens=8000,
            )
            text = response.output_text.strip()
            if text.startswith("```"):
                text = re.sub(r"^```(?:json)?", "", text).strip()
                text = re.sub(r"```$", "", text).strip()
            parsed = json.loads(text)
            prompts = parsed.get("prompts", [])
            if not isinstance(prompts, list) or len(prompts) == 0:
                raise ValueError(f"Unexpected response shape: {parsed}")
            return prompts
        except Exception as exc:
            last_err = exc
            time.sleep(attempt * 2)
    raise SystemExit(f"Failed to generate prompts after retries: {last_err}")


def generate_video(
    client: genai.Client,
    *,
    prompt: str,
    aspect_ratio: str,
    duration: int,
    output_path: Path,
    poll_interval: int = 15,
    timeout: int = 600,
) -> Path:
    log(f"  Submitting to Veo: {prompt[:80]}...")

    # Submit with retry on rate limit
    operation = None
    for attempt in range(1, 6):
        try:
            operation = client.models.generate_videos(
                model=VEO_MODEL,
                prompt=prompt,
                config=gentypes.GenerateVideosConfig(
                    aspect_ratio=aspect_ratio,
                    number_of_videos=1,
                    duration_seconds=duration,
                ),
            )
            break
        except Exception as exc:
            err = str(exc)
            if "429" in err or "RESOURCE_EXHAUSTED" in err:
                wait = 60 * attempt
                log(f"  Rate limited — waiting {wait}s before retry ({attempt}/5)...")
                time.sleep(wait)
            else:
                raise

    if operation is None:
        raise RuntimeError("Failed to submit Veo job after retries")

    started = time.time()
    while not operation.done:
        if time.time() - started > timeout:
            raise TimeoutError(f"Veo job timed out after {timeout}s")
        log(f"  Waiting for Veo... ({int(time.time() - started)}s)")
        time.sleep(poll_interval)
        operation = client.operations.get(operation)

    if not operation.response or not operation.response.generated_videos:
        raise RuntimeError(f"Veo returned no videos. Response: {operation}")

    video = operation.response.generated_videos[0]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    video_bytes = client.files.download(file=video.video)
    output_path.write_bytes(video_bytes)
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate videos with Google Veo from a topic")
    parser.add_argument("--topic", required=True, help="Topic for video generation")
    parser.add_argument("--count", type=int, default=20, help="Number of videos to generate (default: 20)")
    parser.add_argument("--output-dir", default="./veo_output", help="Output folder (default: ./veo_output)")
    parser.add_argument("--aspect-ratio", default="9:16", choices=["9:16", "16:9"], help="Aspect ratio (default: 9:16 portrait)")
    parser.add_argument("--duration", type=int, default=8, choices=[5, 6, 7, 8], help="Video duration in seconds (default: 8)")
    parser.add_argument("--prompts-only", action="store_true", help="Generate and save prompts only, do not call Veo")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    openai_key = os.getenv("OPENAI_API_KEY")
    if not openai_key:
        raise SystemExit("OPENAI_API_KEY is required")

    google_key = os.getenv("GOOGLE_API_KEY")
    if not google_key and not args.prompts_only:
        raise SystemExit("GOOGLE_API_KEY is required (add it to env.sh)")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    topic_slug = slugify(args.topic)

    log(f"Topic: {args.topic}")
    log(f"Generating {args.count} prompts with OpenAI...")

    openai_client = OpenAI(api_key=openai_key)
    prompts = generate_prompts(
        openai_client,
        topic=args.topic,
        count=args.count,
        aspect_ratio=args.aspect_ratio,
        duration=args.duration,
        model=DEFAULT_TEXT_MODEL,
    )

    log(f"Generated {len(prompts)} prompts.")

    # Save prompts to JSON for reference
    prompts_file = output_dir / f"{topic_slug}_prompts.json"
    prompts_file.write_text(json.dumps({"topic": args.topic, "prompts": prompts}, indent=2, ensure_ascii=False), encoding="utf-8")
    log(f"Prompts saved to: {prompts_file}")

    if args.prompts_only:
        for i, p in enumerate(prompts, 1):
            log(f"\n{i}. {p.get('title', '')}")
            log(f"   {p.get('prompt', '')}")
        return 0

    google_client = genai.Client(api_key=google_key)

    for idx, item in enumerate(prompts, start=1):
        title = item.get("title", f"video-{idx:02}")
        slug = slugify(item.get("slug") or item.get("title") or f"clip-{idx:02}")
        prompt = item.get("prompt", "")

        if not prompt:
            log(f"[{idx}/{len(prompts)}] Skipping '{title}' — empty prompt")
            continue

        output_path = output_dir / f"{idx:02}_{slug}.mp4"

        if output_path.exists():
            log(f"[{idx}/{len(prompts)}] Already exists, skipping: {output_path.name}")
            continue

        log(f"\n[{idx}/{len(prompts)}] {title}")

        try:
            generate_video(
                google_client,
                prompt=prompt,
                aspect_ratio=args.aspect_ratio,
                duration=args.duration,
                output_path=output_path,
            )
            log(f"  Saved: {output_path}")
        except Exception as exc:
            log(f"  ERROR for '{title}': {exc}")
            continue

    log("\nDone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
