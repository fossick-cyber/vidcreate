#!/usr/bin/env python3
"""
constable_animated.py
All 26 Constable paintings → Wan 2.2 i2v animated clips.
Assembled into one landscape video with classical music.
Wan outputs cached in WAN_CACHE_DIR (not deleted between runs).
"""

import base64
import hashlib
import os
import subprocess
import sys
import time
from pathlib import Path

import requests

IMAGES_DIR   = Path("/opt/vidcreate/images/constable-paintings")
MUSIC        = Path("/opt/vidcreate/input_videos/music/bach-air-on-g-string.mp3")
OUTPUT       = Path("/opt/vidcreate/output/constable-paintings/english-countryside-animated.mp4")
TEMP_DIR     = Path("/opt/vidcreate/temp/constable-animated")
WAN_CACHE_DIR = Path("/opt/vidcreate/output/constable-paintings/wan_cache")
WIDTH, HEIGHT, FPS = 1920, 1080, 30
TOTAL_DURATION = 600  # 10 minutes

RUNPOD_API_KEY   = os.environ["RUNPOD_API_KEY"]
WAN_ENDPOINT     = "wan-2-2-i2v-720"
WAN_DURATION     = 5      # seconds per animated clip

# One prompt per painting (0–25) — gentle natural motion, no camera shake
WAN_PROMPTS = [
    # 00
    "Romantic English countryside oil painting gently comes alive. Clouds drift slowly across the dramatic sky. Soft breeze stirs the golden meadow grass and hay. Distant trees sway very slightly. Painterly, serene, cinematic, no camera movement.",
    # 01
    "Peaceful English river scene oil painting animated. Water ripples softly and shimmers with dappled afternoon light. Reeds sway gently in a soft breeze. Reflections shimmer on the surface. Slow, serene, painterly.",
    # 02
    "Tranquil English mill pond oil painting comes to life. Water surface shimmers gently. Watermill wheel turns slowly. Willow branches sway in a soft breeze. Clouds move slowly overhead. Painterly, calm, cinematic.",
    # 03
    "English cathedral spires through ancient trees. Light shifts gently through canopy. Leaves rustle softly. Distant clouds drift past the spire. Birds circle slowly overhead. Warm, atmospheric, painterly.",
    # 04
    "Rolling English hayfield oil painting animated. Wheat and barley sway in a gentle summer breeze. Puffy white clouds drift across a bright blue sky. Distant hedgerows shimmer softly. Warm golden light, painterly, serene.",
    # 05
    "English country lane oil painting comes to life. Overhanging oak leaves flutter in a light breeze. Dappled sunlight moves across the dirt path. A distant church tower peeks through shifting clouds. Soft, pastoral, painterly.",
    # 06
    "Suffolk river estuary oil painting animated. Gentle tidal current ripples the water surface. Sailing barge sways very slightly at anchor. Reeds along the bank bend in the breeze. Silver light on water, atmospheric, painterly.",
    # 07
    "English farmyard morning oil painting comes to life. Smoke curls lazily from a farmhouse chimney. Chickens scratch gently in the yard. Soft morning light shifts through drifting mist. Warm, rural, painterly.",
    # 08
    "Ancient English oak tree oil painting animated. Heavy boughs sway very gently in a summer breeze. Sunlight filters through the canopy creating moving dappled shadows. A few leaves drift down slowly. Majestic, calm, painterly.",
    # 09
    "English village green oil painting comes to life. Tall elm trees sway softly in the breeze. Clouds cast slowly moving shadows across the grass. A weather vane turns slightly. Gentle, idyllic, painterly.",
    # 10
    "Constable-style stormy sky over flat English marshland. Dark clouds roll slowly overhead. Distant rain showers drift across the horizon. Marsh grasses ripple in the wind. Dramatic, moody, atmospheric, painterly.",
    # 11
    "English river with cattle watering oil painting animated. Cows stand still as water ripples around their legs. River surface shimmers with afternoon light. Willow branches trail gently in the current. Peaceful, pastoral, painterly.",
    # 12
    "English meadow with wildflowers oil painting comes to life. Poppies and cow parsley sway gently in a warm breeze. Butterflies drift lazily between flowers. Soft cumulus clouds drift across the sky. Bright, summery, painterly.",
    # 13
    "Old English stone bridge over a stream oil painting animated. Stream water tumbles softly beneath the arch. Ferns on the bridge walls sway in the breeze. Light dapples on the mossy stones. Gentle, timeless, painterly.",
    # 14
    "English hillside with sheep oil painting comes to life. Sheep graze slowly, shifting position slightly. Grasses ripple across the hillside in the breeze. Clouds cast moving shadows over the slopes. Serene, bucolic, painterly.",
    # 15
    "English coastal cliff path oil painting animated. Long grasses and wildflowers sway in a sea breeze. Waves shimmer distantly below the cliffs. Seagulls glide slowly overhead. Bright, breezy, coastal, painterly.",
    # 16
    "Constable-style golden harvest field oil painting comes to life. Sheaves of wheat sway in a warm harvest breeze. A horse-drawn cart stands still while trees move softly behind it. Rich amber light, pastoral, painterly.",
    # 17
    "English winding river at dusk oil painting animated. Water surface shimmers with pink and gold reflected light. Mist rises gently from the river. Willows trail in the slow current. Ethereal, tranquil, painterly.",
    # 18
    "Old English watermill in a wooded valley oil painting comes to life. Millrace water flows and churns softly. Mill wheel turns slowly. Surrounding trees sway gently. Birch leaves shimmer in filtered light. Peaceful, painterly.",
    # 19
    "English country estate parkland oil painting animated. Grand elms sway in a stately breeze. Deer stand still on the distant lawn. Clouds drift past reflecting in the ornamental lake. Majestic, serene, painterly.",
    # 20
    "Constable-style thunderstorm approaching over English farmland. Dark storm clouds build and roll slowly overhead. Wind bends the trees and long grasses dramatically. A shaft of light breaks through the clouds. Dramatic, powerful, painterly.",
    # 21
    "English autumn woodland path oil painting comes to life. Golden and russet leaves drift slowly from the canopy. A soft breeze stirs the fallen leaves on the path. Warm autumn light filters through the trees. Rich, atmospheric, painterly.",
    # 22
    "English river lock and towpath oil painting animated. Lock water froths gently. Towpath trees sway in a light breeze. Reflections of clouds move slowly on the still water above the lock. Calm, pastoral, painterly.",
    # 23
    "Rolling English downland oil painting comes to life. Chalk hillsides glow in warm afternoon light. Grasses and wildflowers ripple in a gentle breeze. Cumulus clouds cast slow-moving shadows. Expansive, serene, painterly.",
    # 24
    "English manor house with walled garden oil painting animated. Rose climbers sway gently against the old stone walls. Garden trees rustle softly. Smoke from the chimneys drifts lazily upward. Warm, timeless, painterly.",
    # 25
    "Constable-style evening sky over the River Stour. Brilliant sunset colours slowly deepen — amber, rose and violet. Clouds drift and shift across the glowing horizon. River reflects the fading light. Majestic, poetic, painterly.",
]


def run(cmd: list[str], label: str = "") -> None:
    if label:
        print(f"  [{label}]", flush=True)
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        print(f"ERROR: {' '.join(cmd[:5])}", flush=True)
        print(result.stderr.decode(errors="replace")[-2000:], flush=True)
        sys.exit(1)


def image_to_base64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode()


def wan_animate(image_path: Path, prompt: str, out_path: Path) -> None:
    if out_path.exists():
        print(f"    cached: {out_path.name}", flush=True)
        return

    print(f"    Submitting to Wan 2.2 i2v...", flush=True)
    b64 = image_to_base64(image_path)
    data_uri = f"data:image/png;base64,{b64}"

    resp = requests.post(
        f"https://api.runpod.ai/v2/{WAN_ENDPOINT}/run",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {RUNPOD_API_KEY}",
        },
        json={"input": {
            "prompt": prompt,
            "image": data_uri,
            "num_inference_steps": 30,
            "guidance": 5,
            "negative_prompt": "camera shake, zoom, pan, text, watermark, people",
            "size": "1280*720",
            "duration": WAN_DURATION,
            "flow_shift": 5,
            "seed": -1,
            "enable_prompt_optimization": False,
            "enable_safety_checker": True,
        }},
        timeout=30,
    )
    resp.raise_for_status()
    job = resp.json()
    job_id = job["id"]
    print(f"    Job ID: {job_id} — polling...", flush=True)

    for attempt in range(240):  # up to 20 mins
        time.sleep(5)
        status_resp = requests.get(
            f"https://api.runpod.ai/v2/{WAN_ENDPOINT}/status/{job_id}",
            headers={"Authorization": f"Bearer {RUNPOD_API_KEY}"},
            timeout=15,
        )
        status_resp.raise_for_status()
        status = status_resp.json()
        state = status.get("status", "")
        print(f"    [{attempt*5}s] {state}", flush=True)

        if state == "COMPLETED":
            output = status.get("output", {})
            video_url = None
            if isinstance(output, str):
                video_url = output
            elif isinstance(output, dict):
                video_url = (output.get("video_url") or output.get("url")
                             or output.get("video") or output.get("result"))
            elif isinstance(output, list) and output:
                item = output[0]
                video_url = item if isinstance(item, str) else (item.get("url") or item.get("video_url"))

            if not video_url:
                print(f"    ERROR: No video URL in output: {output}", flush=True)
                sys.exit(1)

            print(f"    Downloading: {video_url[:80]}...", flush=True)
            raw = out_path.with_suffix(".raw.mp4")
            video_data = requests.get(video_url, timeout=120).content
            raw.write_bytes(video_data)

            # Convert to 1920x1080 30fps
            run([
                "ffmpeg", "-y", "-i", str(raw),
                "-vf", f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase:flags=lanczos,crop={WIDTH}:{HEIGHT},setsar=1",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
                "-an", str(out_path),
            ], label="convert 720→1080p")
            raw.unlink(missing_ok=True)
            return

        elif state in ("FAILED", "CANCELLED"):
            print(f"    RunPod job {state}: {status}", flush=True)
            sys.exit(1)

    print(f"    ERROR: Job {job_id} timed out after 20 mins", flush=True)
    sys.exit(1)


def main():
    images = sorted(IMAGES_DIR.glob("english-countryside-constable-style_*.png"))
    if not images:
        print(f"ERROR: No images found in {IMAGES_DIR}")
        sys.exit(1)

    n = len(images)
    dur_each = TOTAL_DURATION / n
    frames_each = int(dur_each * FPS)

    print(f"=== Constable Fully Animated Assembly ===")
    print(f"Images: {n}  (all {n} animated via Wan 2.2)")
    print(f"Duration each: {dur_each:.2f}s")
    print(f"Output: {OUTPUT}")
    print()

    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    WAN_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    segments = []

    for i, img in enumerate(images):
        seg = TEMP_DIR / f"seg_{i+1:03}.mp4"
        print(f"Segment {i+1}/{n}: {img.name}", flush=True)

        if seg.exists():
            print(f"  cached", flush=True)
            segments.append(seg)
            continue

        # Wan 2.2 animated clip — cached in permanent WAN_CACHE_DIR
        wan_out = WAN_CACHE_DIR / f"wan_{i:02}.mp4"
        prompt = WAN_PROMPTS[i]
        print(f"  → Wan 2.2: {prompt[:80]}...", flush=True)
        wan_animate(img, prompt, wan_out)

        # Copy wan clip as the segment (it's already 1920x1080 30fps)
        run([
            "ffmpeg", "-y", "-i", str(wan_out),
            "-t", str(WAN_DURATION),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-an", str(seg),
        ], label="trim to duration")

        segments.append(seg)

    print(f"\nConcatenating {len(segments)} segments...", flush=True)
    concat_list = TEMP_DIR / "concat.txt"
    concat_list.write_text("\n".join(f"file '{s}'" for s in segments), encoding="utf-8")

    visual_track = TEMP_DIR / "visual_track.mp4"
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_list), "-c", "copy", str(visual_track),
    ], label="concat")

    probe = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(visual_track),
    ], capture_output=True, text=True)
    actual_duration = float(probe.stdout.strip())
    print(f"Visual track duration: {actual_duration:.1f}s", flush=True)

    print("Looping music...", flush=True)
    music_looped = TEMP_DIR / "music_looped.mp3"
    run([
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(MUSIC),
        "-t", str(actual_duration),
        "-c:a", "libmp3lame", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        str(music_looped),
    ], label="music loop")

    print("Muxing video + music...", flush=True)
    run([
        "ffmpeg", "-y",
        "-i", str(visual_track), "-i", str(music_looped),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-c:a", "aac", "-shortest",
        str(OUTPUT),
    ], label="mux")

    import shutil
    shutil.rmtree(TEMP_DIR)

    size_mb = OUTPUT.stat().st_size / 1024 / 1024
    print(f"\n=== DONE ===")
    print(f"Output: {OUTPUT} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()
