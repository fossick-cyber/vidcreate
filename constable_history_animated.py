#!/usr/bin/env python3
"""
constable_history_animated.py
Generate 26 Constable-style paintings of English historical scenes via SeedDream,
animate all with Wan 2.2 i2v, loop each clip to fill duration, assemble 12-minute video.
Wan outputs cached permanently in WAN_CACHE_DIR.
"""

import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import requests

# ── Paths ────────────────────────────────────────────────────────────────────
IMAGES_DIR    = Path("/opt/vidcreate/images/constable-history")
MUSIC         = Path("/opt/vidcreate/input_videos/music/bach-air-on-g-string.mp3")
OUTPUT        = Path("/opt/vidcreate/output/constable-history/english-history-animated.mp4")
TEMP_DIR      = Path("/opt/vidcreate/temp/constable-history")
WAN_CACHE_DIR = Path("/opt/vidcreate/output/constable-history/wan_cache")

WIDTH, HEIGHT, FPS = 1920, 1080, 30
TOTAL_DURATION = 720  # 12 minutes

# ── RunPod ───────────────────────────────────────────────────────────────────
RUNPOD_API_KEY      = os.environ["RUNPOD_API_KEY"]
SEEDREAM_ENDPOINT   = "seedream-v4-t2i"
WAN_ENDPOINT        = "wan-2-2-i2v-720"
WAN_DURATION        = 5   # seconds per Wan clip

IMAGE_SUFFIX = (
    "Oil painting, John Constable style, romantic English landscape, "
    "dramatic clouds, dappled sunlight, rich earthy tones, warm golden light, "
    "masterwork quality, 4K detail, landscape format 16:9, 1820s era."
)

# ── 26 scenes ────────────────────────────────────────────────────────────────
SCENES = [
    {
        "slug": "01-village-fete",
        "image_prompt": "A joyful English village fête on a sunny summer afternoon. Villagers in Georgian dress gather on a lush green. Bunting, stalls, and a maypole. Church steeple in the background. Constable oil painting style.",
        "wan_prompt": "Joyful English village fête scene gently animated. Bunting sways in a light summer breeze. Figures move softly. Trees behind the green rustle. Clouds drift slowly across the bright sky. Warm, painterly, pastoral.",
    },
    {
        "slug": "02-harvest-festival",
        "image_prompt": "Golden English harvest festival. Workers loading hay onto a wagon in a vast golden field at dusk. Storm clouds loom dramatically on the horizon. Rich amber light. Constable oil painting.",
        "wan_prompt": "Golden harvest scene animated gently. Hay sways in a warm breeze. Workers stand still as the sky animates overhead. Dark clouds roll slowly on the horizon. Amber harvest light shifts. Painterly, atmospheric.",
    },
    {
        "slug": "03-oxford-college",
        "image_prompt": "A grand Oxford college courtyard seen through ancient stone arches, morning mist rising from the grass. Students in gowns walking. Gargoyles, ivy-clad walls, bell tower. Constable oil painting style.",
        "wan_prompt": "Oxford college courtyard gently animated. Morning mist drifts softly across the grass. Ivy sways slightly. A bell tower stands still as clouds move behind it. Light shifts through stone arches. Quiet, atmospheric, painterly.",
    },
    {
        "slug": "04-cathedral-interior",
        "image_prompt": "Magnificent English cathedral interior, shafts of golden light through tall stained-glass windows. Stone columns soaring to vaulted ceiling. Dust motes in the light. Constable oil painting style.",
        "wan_prompt": "Cathedral interior gently animated. Shafts of golden light shift slowly through stained-glass windows. Dust motes float in the beams. Candle flames flicker softly. Profound, sacred, atmospheric, painterly.",
    },
    {
        "slug": "05-thames-boatmen",
        "image_prompt": "Thames boatmen on the river at sunrise. Wherries and barges on calm water. London Bridge in soft morning haze. Reflections shimmer. Constable oil painting style, warm golden dawn.",
        "wan_prompt": "Thames river scene gently animated. Water ripples softly in the morning light. Boat sways very slightly at anchor. Reflections shimmer on the calm surface. Mist drifts above the water. Golden, peaceful, painterly.",
    },
    {
        "slug": "06-castle-ruins",
        "image_prompt": "Dramatic English castle ruins on a hilltop at sunset. Crumbling towers silhouetted against a spectacular fiery sky. Wildflowers grow from the old stones. Constable oil painting.",
        "wan_prompt": "Castle ruins on hilltop gently animated. Fiery sunset clouds drift and glow behind the silhouetted towers. Wildflowers and grasses sway in a warm evening breeze. Ravens circle slowly overhead. Dramatic, painterly.",
    },
    {
        "slug": "07-coaching-inn",
        "image_prompt": "A busy English coaching inn yard in winter. Coaches arriving, horses steaming, ostlers rushing. Warm light spilling from windows. Snow on the rooftops. Constable oil painting.",
        "wan_prompt": "Coaching inn yard gently animated. Smoke curls from chimneys into cold air. Warm golden light flickers in windows. Snow falls very softly. Trees and rooftops dusted white. Lanterns glow warmly. Cosy, atmospheric, painterly.",
    },
    {
        "slug": "08-village-cricket",
        "image_prompt": "A village cricket match on a quintessential English village green on a perfect summer's day. White-clad players, pavilion, ancient elm trees, church beyond. Constable oil painting.",
        "wan_prompt": "Village cricket match gently animated. Tall elm trees sway softly in a summer breeze. Clouds cast drifting shadows on the green. Players stand still as the sky and trees move gently. Sunlit, idyllic, painterly.",
    },
    {
        "slug": "09-royal-garden-party",
        "image_prompt": "A Georgian royal garden party at a great English country house. Ladies in fine dresses, parasols, formal gardens in bloom. Fountains, topiary, peacocks. Constable oil painting.",
        "wan_prompt": "Garden party scene gently animated. Rose bushes sway lightly in a warm breeze. Fountain water shimmers. Topiary trees move very softly. Parasols tilt slightly in the breeze. Elegant, warm, painterly.",
    },
    {
        "slug": "10-market-town",
        "image_prompt": "A bustling Georgian English market town. Market square full of stalls, merchants, townsfolk. Timber-framed buildings, cobblestones, church clock tower. Constable oil painting.",
        "wan_prompt": "Market town square gently animated. Banners and pennants flutter in a light breeze. Smoke rises from a forge. A weathervane turns slightly. Clouds drift past the clock tower overhead. Lively, warm, painterly.",
    },
    {
        "slug": "11-roman-ruins",
        "image_prompt": "Ancient Roman ruins in the English countryside. Crumbling columns and mossy stone arches in a green meadow. Sheep grazing among the ruins. Romantic afternoon light. Constable oil painting.",
        "wan_prompt": "Roman ruins in countryside gently animated. Meadow grasses sway in a gentle breeze. Sheep shift position slowly. Clouds drift overhead casting moving shadows. Romantic golden afternoon light shifts. Timeless, painterly.",
    },
    {
        "slug": "12-may-day",
        "image_prompt": "May Day celebrations in an English village. Children dancing around a maypole. Flower garlands, ribbons, a brass band. Apple blossom trees in full bloom. Constable oil painting.",
        "wan_prompt": "May Day celebrations gently animated. Apple blossom petals drift slowly on the breeze. Maypole ribbons flutter. Trees sway softly. Clouds drift across a bright spring sky. Joyful, fresh, painterly.",
    },
    {
        "slug": "13-river-punt",
        "image_prompt": "Elegant punting on a calm English river in summer. Willow trees trailing in the water. Young gentlemen and ladies in a punt. Soft afternoon light on the water. Constable oil painting.",
        "wan_prompt": "Punting on a calm river gently animated. Willow branches trail slowly in the current. Water ripples softly around the punt. Reflections shimmer. A light breeze moves through the willows. Languid, summery, painterly.",
    },
    {
        "slug": "14-lighthouse-cliff",
        "image_prompt": "A tall English lighthouse on dramatic white chalk cliffs. Waves crashing below. Sea birds wheeling in a stormy sky. Lighthouse beam cuts through dramatic clouds. Constable oil painting.",
        "wan_prompt": "Lighthouse on cliffs gently animated. Dramatic clouds roll slowly overhead. Waves shimmer and break distantly below. Seabirds glide slowly past. Cliff grasses and wildflowers blow in the sea wind. Atmospheric, painterly.",
    },
    {
        "slug": "15-country-house-library",
        "image_prompt": "A magnificent English country house library. Floor-to-ceiling bookshelves, leather armchairs, a roaring fireplace. Afternoon light through tall windows. A globe, a writing desk. Constable oil painting.",
        "wan_prompt": "Country house library gently animated. Firelight flickers warmly on leather spines. Dust motes drift in shafts of afternoon light from tall windows. Candle flames sway very softly. Rich, warm, painterly.",
    },
    {
        "slug": "16-steam-fair",
        "image_prompt": "A Victorian English steam fair in a field. Traction engines, carousel horses, fairground stalls, bunting. Smoke and steam in the golden evening light. Constable oil painting.",
        "wan_prompt": "Steam fair gently animated. Smoke and steam drift lazily upward. Bunting flutters in a light evening breeze. Golden evening light shifts across the field. Trees beyond the fairground sway softly. Warm, nostalgic, painterly.",
    },
    {
        "slug": "17-abbey-ruins",
        "image_prompt": "Romantic English abbey ruins in winter. Gothic stone arches open to a dramatic grey sky. Snow dusts the old stones. Leafless ivy. Rooks circling. Constable oil painting.",
        "wan_prompt": "Abbey ruins in winter gently animated. Snow falls very softly through the open arches. Rooks circle slowly in the grey sky above. Bare ivy sways in a cold breeze. Light shifts through the gothic stonework. Haunting, painterly.",
    },
    {
        "slug": "18-shire-horses",
        "image_prompt": "Magnificent Shire horses ploughing an English autumn field. Great dark horses, a ploughman, rich turned earth furrows. Rolling hills, a farm in the distance. Constable oil painting.",
        "wan_prompt": "Shire horses in autumn field gently animated. Autumn trees beyond the field sway in a breeze. Rooks land and rise from the fresh ploughed earth. Clouds cast moving shadows. Rich warm autumn light. Painterly, pastoral.",
    },
    {
        "slug": "19-hop-picking",
        "image_prompt": "Hop picking in a Kent garden. Women and children working among tall green hop bines on a warm autumn day. Baskets overflowing. Oast house in the distance. Constable oil painting.",
        "wan_prompt": "Hop picking in Kent gently animated. Hop bines sway gently in a warm autumn breeze. Leaves catch the dappled light. Clouds drift past the oast house. Soft golden afternoon light shifts. Warm, pastoral, painterly.",
    },
    {
        "slug": "20-grand-tour-italy",
        "image_prompt": "English gentlemen on the Grand Tour, painted in English Romantic style. Overlooking classical Italian ruins, but painted in the lush Constable manner with English sky and light.",
        "wan_prompt": "Grand Tour scene gently animated. Dramatic clouds drift across the wide sky. Ancient ruins stand still as trees around them move softly. A distant waterfall shimmers. Wind stirs the long grasses. Romantic, atmospheric, painterly.",
    },
    {
        "slug": "21-church-bells",
        "image_prompt": "English village church seen through a lychgate, bells ringing for Sunday service. Congregation in Georgian dress entering the churchyard. Yew trees, lichen-covered gravestones. Constable oil painting.",
        "wan_prompt": "Village church scene gently animated. Yew trees sway slightly in a light breeze. Clouds drift past the church tower. Dappled light shifts through the lychgate. A few leaves drift down from the yews. Peaceful, painterly.",
    },
    {
        "slug": "22-blacksmith-forge",
        "image_prompt": "A busy village blacksmith's forge in Georgian England. Glowing coals, sparks flying, a smithy at his anvil. Horses waiting outside. Smoke and firelight. Constable oil painting.",
        "wan_prompt": "Blacksmith forge gently animated. Smoke curls lazily from the chimney. Firelight glows and flickers through the open forge door. Horses outside shift weight slightly. Sparks drift upward in the air. Warm, artisan, painterly.",
    },
    {
        "slug": "23-frost-fair",
        "image_prompt": "A historic Thames Frost Fair on a frozen river. Booths, fires, skaters, entertainers on the ice. London cityscape in background. Constable oil painting style, winter scene.",
        "wan_prompt": "Thames Frost Fair gently animated. Smoke from braziers and fires drifts slowly. Snowflakes drift very softly in the cold air. Lanterns flicker in the evening light. The frozen river surface shimmers faintly. Magical, wintry, painterly.",
    },
    {
        "slug": "24-windmill",
        "image_prompt": "A traditional English post mill windmill turning against dramatic Constable skies. Golden flatlands stretching away. Storm clouds building. A farmer's cart on a track below. Constable oil painting.",
        "wan_prompt": "Windmill gently animated. Mill sails turn very slowly in a steady wind. Dramatic storm clouds roll slowly overhead. Long grasses and wheat ripple in the wind below. Shafts of light break through the clouds. Atmospheric, painterly.",
    },
    {
        "slug": "25-regatta",
        "image_prompt": "A Georgian English river regatta. Rowing eights, spectators on the banks, decorated punts, bunting reflected in the water. A perfect summer's day. Constable oil painting.",
        "wan_prompt": "Regatta scene gently animated. River water ripples softly with boat wakes. Bunting flutters in a light summer breeze. Willows on the bank sway gently. Reflections of colour shimmer on the water. Festive, summery, painterly.",
    },
    {
        "slug": "26-moonlit-ruin",
        "image_prompt": "A romantic English ruin by moonlight. Crumbling castle tower reflected in a still lake. Full moon through drifting clouds. Owls, mist on the water. Constable oil painting, nocturne.",
        "wan_prompt": "Moonlit ruin gently animated. Clouds drift slowly past the moon creating shifting light on the ruined tower. Moonlight ripples on the still lake. Mist rises gently from the water. Otherworldly, romantic, painterly.",
    },
]


# ── Helpers ───────────────────────────────────────────────────────────────────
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


def runpod_submit(endpoint: str, payload: dict) -> str:
    resp = requests.post(
        f"https://api.runpod.ai/v2/{endpoint}/run",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {RUNPOD_API_KEY}"},
        json=payload,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["id"]


def runpod_poll(endpoint: str, job_id: str, timeout_s: int = 1200) -> dict:
    for attempt in range(timeout_s // 5):
        time.sleep(5)
        r = requests.get(
            f"https://api.runpod.ai/v2/{endpoint}/status/{job_id}",
            headers={"Authorization": f"Bearer {RUNPOD_API_KEY}"},
            timeout=15,
        )
        r.raise_for_status()
        data = r.json()
        state = data.get("status", "")
        print(f"    [{attempt*5}s] {state}", flush=True)
        if state == "COMPLETED":
            return data
        if state in ("FAILED", "CANCELLED"):
            print(f"    RunPod {state}: {data}", flush=True)
            sys.exit(1)
    print(f"    ERROR: job {job_id} timed out", flush=True)
    sys.exit(1)


def generate_image(prompt: str, out_path: Path) -> None:
    if out_path.exists():
        print(f"    cached image: {out_path.name}", flush=True)
        return
    print(f"    Generating image via SeedDream...", flush=True)
    full_prompt = f"{prompt} {IMAGE_SUFFIX}"
    job_id = runpod_submit(SEEDREAM_ENDPOINT, {"input": {
        "prompt": full_prompt,
        "negative_prompt": "",
        "size": "1920*1080",
        "seed": -1,
        "enable_safety_checker": True,
    }})
    print(f"    Job ID: {job_id} — polling...", flush=True)
    result = runpod_poll(SEEDREAM_ENDPOINT, job_id)
    output = result.get("output", result)

    # Extract URL from result
    url = None
    if isinstance(output, dict):
        url = output.get("result") or output.get("url") or output.get("image_url")
    elif isinstance(output, str):
        url = output

    if not url:
        print(f"    ERROR: no image URL in output: {output}", flush=True)
        sys.exit(1)

    print(f"    Downloading image...", flush=True)
    img_data = requests.get(url, timeout=60).content
    # SeedDream may return jpg or png — save as png via ffmpeg convert
    raw = out_path.with_suffix(".raw" + Path(url).suffix if "." in url else ".raw.jpg")
    raw.write_bytes(img_data)
    # Convert to PNG 1920x1080
    run([
        "ffmpeg", "-y", "-i", str(raw),
        "-vf", f"scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080",
        str(out_path),
    ], label="img→png")
    raw.unlink(missing_ok=True)


def wan_animate(image_path: Path, prompt: str, out_path: Path) -> None:
    if out_path.exists():
        print(f"    cached wan: {out_path.name}", flush=True)
        return
    print(f"    Submitting to Wan 2.2 i2v...", flush=True)
    data_uri = f"data:image/png;base64,{image_to_base64(image_path)}"
    job_id = runpod_submit(WAN_ENDPOINT, {"input": {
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
    }})
    print(f"    Job ID: {job_id} — polling...", flush=True)
    result = runpod_poll(WAN_ENDPOINT, job_id)
    output = result.get("output", {})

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
    raw.write_bytes(requests.get(video_url, timeout=120).content)
    run([
        "ffmpeg", "-y", "-i", str(raw),
        "-vf", f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase:flags=lanczos,crop={WIDTH}:{HEIGHT},setsar=1",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-an", str(out_path),
    ], label="convert 720→1080p")
    raw.unlink(missing_ok=True)


def loop_to_duration(wan_path: Path, seg_path: Path, dur_each: float) -> None:
    """Loop the Wan clip (ping-pong forward+reverse) to fill dur_each seconds."""
    # Build a seamless ping-pong loop then trim to exact duration
    run([
        "ffmpeg", "-y",
        "-stream_loop", "-1", "-i", str(wan_path),
        "-t", str(dur_each),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-an", str(seg_path),
    ], label="loop to duration")


def main():
    n = len(SCENES)
    dur_each = TOTAL_DURATION / n

    print(f"=== Constable History — Fully Animated ===")
    print(f"Scenes: {n}  |  Duration each: {dur_each:.2f}s  |  Total: {TOTAL_DURATION}s ({TOTAL_DURATION//60}min)")
    print(f"Output: {OUTPUT}")
    print()

    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    WAN_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    segments = []

    for i, scene in enumerate(SCENES):
        slug = scene["slug"]
        img_path  = IMAGES_DIR / f"{slug}.png"
        wan_path  = WAN_CACHE_DIR / f"{slug}.mp4"
        seg_path  = TEMP_DIR / f"seg_{i+1:03}.mp4"

        print(f"\nScene {i+1}/{n}: {slug}", flush=True)

        if seg_path.exists():
            print(f"  segment cached", flush=True)
            segments.append(seg_path)
            continue

        # Step 1: generate image if needed
        generate_image(scene["image_prompt"], img_path)

        # Step 2: animate with Wan
        wan_animate(img_path, scene["wan_prompt"], wan_path)

        # Step 3: loop Wan clip to fill dur_each
        loop_to_duration(wan_path, seg_path, dur_each)

        segments.append(seg_path)

    # Concatenate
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
