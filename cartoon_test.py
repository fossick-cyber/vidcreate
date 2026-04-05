#!/usr/bin/env python3
"""
cartoon_test.py
Cartoon comedy: Aunties Arguing in Lagos Market (with heartwarming end)

Pipeline per scene:
  1. Flux.1-dev  → cartoon still image (fal.ai)
  2. LTX-Video i2v → animated clip (fal.ai)
  3. OpenAI TTS  → narration audio
  4. ffmpeg      → scale/loop clip to audio length, concat, burn subs
"""

import os, io, math, subprocess, textwrap, urllib.request
from pathlib import Path
from openai import OpenAI
import fal_client

# ── Config ────────────────────────────────────────────────────────────────────
FAL_KEY        = os.environ["FAL_KEY"]
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
os.environ["FAL_KEY"] = FAL_KEY      # fal_client reads this

WIDTH, HEIGHT, FPS = 1080, 1920, 30
TTS_MODEL  = "gpt-4o-mini-tts"
TTS_VOICE  = "onyx"
TTS_INSTR  = (
    "Warm, amused Nigerian storyteller. Recounting a funny but touching "
    "story to friends over food. Conversational, affectionate, gentle humour."
)
OUTPUT_DIR = Path("/opt/vidcreate/output/cartoon-test")
TEMP_DIR   = Path("/opt/vidcreate/temp/cartoon-test")

# Portrait dimensions for Flux image gen (closest 9:16 Flux supports well)
IMG_W, IMG_H = 576, 1024

STYLE = (
    "bold 2D cartoon animation, thick black outlines, flat vivid colours, "
    "Nigerian animated TV series style, expressive cartoon faces, "
    "lively Lagos open-air market background, warm sunny daylight, "
    "cheerful and colourful scene"
)

# ── Scenes ────────────────────────────────────────────────────────────────────
SCENES = [
    {
        "narration": "In the heart of Lagos market, Auntie Blessing and Auntie Grace have sold yam side by side for fifteen years.",
        "image": (
            f"{STYLE}. Two cheerful plus-size Nigerian market women at adjacent "
            "colourful yam stalls, bright ankara wrappers and headscarves, morning light, big smiles."
        ),
        "motion": "market women cheerfully arranging yams on display, customers strolling past, fabric stall covers moving in breeze",
    },
    {
        "narration": "They greet each other every morning. They argue every afternoon. It is a system that works perfectly.",
        "image": (
            f"{STYLE}. Two Nigerian aunties waving cheerfully at each other "
            "across their market stalls, big cartoon smiles, colourful wares all around."
        ),
        "motion": "both women waving and laughing together, animated joyful expressions, busy market life behind them",
    },
    {
        "narration": "Today's argument began, as all great arguments do, over one customer.",
        "image": (
            f"{STYLE}. Confused cartoon customer standing between two yam stalls, "
            "two aunties on either side pointing dramatically at her and at their yams, crowd beginning to gather."
        ),
        "motion": "customer turning nervously left and right, aunties gesturing wildly at their produce, small crowd leaning in",
    },
    {
        "narration": "Auntie Blessing said her yam was fresher. Auntie Grace said hers had more flavour. The customer just wanted to go home.",
        "image": (
            f"{STYLE}. Two Nigerian aunties holding giant cartoon yams face to face, "
            "arguing loudly with exaggerated expressions, exhausted customer backing away in the background."
        ),
        "motion": "aunties waving giant yams at each other, exaggerated arguing expressions, customer slowly edging backwards",
    },
    {
        "narration": "Other market women took sides. Someone's goat got involved.",
        "image": (
            f"{STYLE}. Chaotic cartoon market scene, groups of women split into "
            "arguing factions, a confused cartoon goat wandering calmly through everyone's legs."
        ),
        "motion": "crowd splitting into factions, arms waving everywhere, goat walking peacefully through the chaos",
    },
    {
        "narration": "Then the rain came. Without warning. As Lagos rain does.",
        "image": (
            f"{STYLE}. Sudden heavy cartoon rainstorm hitting the market, thick blue "
            "rain lines, aunties and market women looking up in shock, goods getting soaked."
        ),
        "motion": "heavy rain falling suddenly, everyone scrambling to cover goods, umbrellas popping open in a panic",
    },
    {
        "narration": "Auntie Blessing's tarpaulin had blown away. Her yams were soaking. She stood there, quiet for once.",
        "image": (
            f"{STYLE}. One Nigerian auntie standing alone in cartoon rain, "
            "sad drooping expression, wet yams at her feet, heavy rain lines falling."
        ),
        "motion": "auntie standing still in the rain, looking down sadly at her wet yams, rain splashing around her feet",
    },
    {
        "narration": "Auntie Grace didn't say a word. She just walked over. And shared her tarpaulin.",
        "image": (
            f"{STYLE}. Two Nigerian aunties sharing one tarpaulin in the rain, "
            "arms gently around each other, warm smiles replacing earlier fury, rain falling all around."
        ),
        "motion": "two women huddling warmly under one tarpaulin, leaning on each other, soft smiling, rain falling peacefully around them",
    },
    {
        "narration": "The yams survived. The argument did not. Tomorrow they will argue again. But tonight, they share pepper soup.",
        "image": (
            f"{STYLE}. Two aunties laughing together at a small table at golden sunset, "
            "sharing a steaming bowl of pepper soup, warm golden light, market packing up peacefully behind them."
        ),
        "motion": "two women laughing and eating together, warm golden sunset glow, peaceful heartwarming end of market day",
    },
]

# ── Helpers ───────────────────────────────────────────────────────────────────
oclient = OpenAI()

def ff(*args, check=True):
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + list(args)
    subprocess.run(cmd, check=check)

def probe_duration(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())

def download(url: str, dest: Path):
    urllib.request.urlretrieve(url, dest)
    print(f"      → saved {dest.name} ({dest.stat().st_size // 1024} KB)")

def generate_tts(text: str, path: Path):
    print(f"    TTS: {text[:70]}...")
    resp = oclient.audio.speech.create(
        model=TTS_MODEL, voice=TTS_VOICE, input=text, response_format="mp3",
        extra_body={"instructions": TTS_INSTR},
    )
    path.write_bytes(resp.content)

def generate_image(prompt: str, img_path: Path) -> str:
    """Generate cartoon image via Flux. Returns the fal CDN URL."""
    print("    Generating image (Flux)...")
    result = fal_client.subscribe(
        "fal-ai/flux/dev",
        arguments={
            "prompt": prompt,
            "image_size": {"width": IMG_W, "height": IMG_H},
            "num_inference_steps": 28,
            "guidance_scale": 3.5,
            "num_images": 1,
            "enable_safety_checker": False,
        },
    )
    url = result["images"][0]["url"]
    download(url, img_path)
    return url

def animate_image(image_url: str, motion_prompt: str, raw_clip: Path):
    """Animate image with LTX-Video i2v. Downloads result mp4."""
    print("    Animating (LTX-Video i2v)...")
    result = fal_client.subscribe(
        "fal-ai/ltx-video/image-to-video",
        arguments={
            "image_url": image_url,
            "prompt": motion_prompt,
            "negative_prompt": "blurry, low quality, static, no movement, distorted, watermark",
            "num_inference_steps": 30,
            "guidance_scale": 3.0,
            # LTX-Video generates ~5s at 25fps = 121 frames (its native default)
        },
    )
    video_url = result["video"]["url"]
    download(video_url, raw_clip)

def scale_and_loop(raw_clip: Path, duration: float, out: Path):
    """Scale raw clip to 1080×1920, loop to cover duration, no audio."""
    ff(
        "-stream_loop", "-1", "-i", str(raw_clip),
        "-t", str(duration + 0.3),          # tiny buffer
        "-vf", (
            f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
            f"crop={WIDTH}:{HEIGHT},"
            f"fps={FPS}"
        ),
        "-an",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        str(out),
    )

def make_srt(entries: list[tuple[str, float, float]]) -> str:
    lines = []
    for i, (text, start, end) in enumerate(entries, 1):
        def ts(s):
            h = int(s // 3600)
            m = int((s % 3600) // 60)
            sec = int(s % 60)
            ms = int((s % 1) * 1000)
            return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"
        wrapped = "\n".join(textwrap.wrap(text, 38))
        lines.append(f"{i}\n{ts(start)} --> {ts(end)}\n{wrapped}\n")
    return "\n".join(lines)

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)

    out_path = OUTPUT_DIR / "auntie_market_argument.mp4"
    if out_path.exists():
        print(f"Already exists: {out_path.name} — delete to re-run")
        return

    print("=== Auntie Market Argument — Cartoon ===")
    print(f"  {len(SCENES)} scenes  |  Flux + LTX-Video + TTS\n")

    clips, audios, durations, texts = [], [], [], []

    for i, scene in enumerate(SCENES):
        print(f"── Scene {i+1}/{len(SCENES)} ──────────────────────────────")
        img_path  = TEMP_DIR / f"s{i:02d}_image.jpg"
        raw_clip  = TEMP_DIR / f"s{i:02d}_raw.mp4"
        clip_path = TEMP_DIR / f"s{i:02d}_clip.mp4"
        audio_path = TEMP_DIR / f"s{i:02d}_tts.mp3"

        # 1. TTS
        generate_tts(scene["narration"], audio_path)
        dur = probe_duration(audio_path)
        print(f"    Audio: {dur:.1f}s")

        # 2. Flux image → LTX-Video i2v
        image_url = generate_image(scene["image"], img_path)
        animate_image(image_url, scene["motion"], raw_clip)

        # 3. Scale + loop clip to audio length
        scale_and_loop(raw_clip, dur, clip_path)

        clips.append(clip_path)
        audios.append(audio_path)
        durations.append(dur)
        texts.append(scene["narration"])
        print(f"    Scene {i+1} complete ({dur:.1f}s)")

    print("\n── Assembling final video ────────────────────────────────")

    # Concat video
    concat_txt = TEMP_DIR / "concat_vid.txt"
    concat_txt.write_text("\n".join(f"file '{p}'" for p in clips))
    concat_vid = TEMP_DIR / "concat_vid.mp4"
    ff("-f", "concat", "-safe", "0", "-i", str(concat_txt),
       "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-an",
       str(concat_vid))

    # Concat audio
    audio_txt = TEMP_DIR / "concat_aud.txt"
    audio_txt.write_text("\n".join(f"file '{p}'" for p in audios))
    concat_aud = TEMP_DIR / "concat_aud.mp3"
    ff("-f", "concat", "-safe", "0", "-i", str(audio_txt),
       "-c:a", "libmp3lame", "-q:a", "2",
       str(concat_aud))

    # SRT
    entries, t = [], 0.0
    for text, dur in zip(texts, durations):
        entries.append((text, t, t + dur))
        t += dur
    srt_path = TEMP_DIR / "subs.srt"
    srt_path.write_text(make_srt(entries))

    # Mux + burn subs
    srt_escaped = str(srt_path).replace("\\", "/")
    ff(
        "-i", str(concat_vid),
        "-i", str(concat_aud),
        "-vf", (
            f"subtitles={srt_escaped}:"
            "force_style='FontName=Noto Sans,FontSize=18,Bold=1,"
            "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
            "Outline=2,Alignment=2,MarginV=60'"
        ),
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        str(out_path),
    )

    total = sum(durations)
    print(f"\n✓ Done: {out_path}")
    print(f"  Total: {total:.1f}s  |  {out_path.stat().st_size // (1024*1024)} MB")


if __name__ == "__main__":
    main()
