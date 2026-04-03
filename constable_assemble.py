#!/usr/bin/env python3
"""
constable_assemble.py
Assembles existing Constable painting PNGs into a 10-minute landscape video
with Ken Burns animation and Bach classical music. No API calls needed.
"""

import hashlib
import subprocess
import sys
from pathlib import Path

IMAGES_DIR = Path("/opt/vidcreate/images/constable-paintings")
MUSIC      = Path("/opt/vidcreate/input_videos/music/bach-air-on-g-string.mp3")
OUTPUT     = Path("/opt/vidcreate/output/constable-paintings/english-countryside-constable-style.mp4")
TEMP_DIR   = Path("/opt/vidcreate/temp/constable-assembly")
WIDTH, HEIGHT, FPS = 1920, 1080, 30
TOTAL_DURATION = 600  # 10 minutes


def run(cmd: list[str], label: str = "") -> None:
    if label:
        print(f"  [{label}]", flush=True)
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        print(f"ERROR running: {' '.join(cmd[:4])}", flush=True)
        print(result.stderr.decode(errors="replace")[-2000:], flush=True)
        sys.exit(1)


def ken_burns_filter(seg_path: Path, frames: int) -> str:
    motion_id = int(hashlib.md5(str(seg_path).encode()).hexdigest()[:8], 16) % 6
    f = frames
    if motion_id == 0:
        z, x, y = f"1+0.3*on/{f}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif motion_id == 1:
        z, x, y = f"1.3-0.3*on/{f}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif motion_id == 2:
        z, x, y = f"1+0.25*on/{f}", f"(iw-iw/zoom)*on/{f}", "ih/2-(ih/zoom/2)"
    elif motion_id == 3:
        z, x, y = f"1+0.25*on/{f}", f"(iw-iw/zoom)*(1-on/{f})", "ih/2-(ih/zoom/2)"
    elif motion_id == 4:
        z, x, y = f"1+0.25*on/{f}", "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*on/{f}"
    else:
        z, x, y = f"1+0.25*on/{f}", "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*(1-on/{f})"

    return (
        f"scale={WIDTH*2}:{HEIGHT*2}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"zoompan=z='{z}':x='{x}':y='{y}':d={f}:s={WIDTH}x{HEIGHT}:fps={FPS},"
        f"setsar=1"
    )


def main():
    images = sorted(IMAGES_DIR.glob("english-countryside-constable-style_*.png"))
    if not images:
        print(f"ERROR: No images found in {IMAGES_DIR}")
        sys.exit(1)

    n = len(images)
    dur_each = TOTAL_DURATION / n
    frames_each = int(dur_each * FPS)

    print(f"=== Constable Assembly ===")
    print(f"Images: {n}")
    print(f"Duration each: {dur_each:.2f}s  ({frames_each} frames)")
    print(f"Output: {OUTPUT}")
    print()

    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    # --- Render each image segment ---
    segments = []
    for i, img in enumerate(images):
        seg = TEMP_DIR / f"seg_{i+1:03}.mp4"
        if seg.exists():
            print(f"  Segment {i+1}/{n}: cached {seg.name}")
        else:
            vf = ken_burns_filter(seg, frames_each)
            print(f"  Rendering {i+1}/{n}: {img.name}", flush=True)
            run([
                "ffmpeg", "-y", "-loop", "1", "-i", str(img),
                "-vf", vf,
                "-t", str(dur_each),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
                "-an", str(seg),
            ], label=f"seg {i+1}")
        segments.append(seg)

    # --- Concat segments ---
    print("\nConcatenating segments...", flush=True)
    concat_list = TEMP_DIR / "concat.txt"
    concat_list.write_text("\n".join(f"file '{s}'" for s in segments), encoding="utf-8")

    visual_track = TEMP_DIR / "visual_track.mp4"
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_list), "-c", "copy", str(visual_track),
    ], label="concat")

    # --- Loop music ---
    print("Looping music...", flush=True)
    music_looped = TEMP_DIR / "music_looped.mp3"
    run([
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(MUSIC),
        "-t", str(TOTAL_DURATION),
        "-c:a", "libmp3lame", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        str(music_looped),
    ], label="music loop")

    # --- Mux ---
    print("Muxing video + music...", flush=True)
    run([
        "ffmpeg", "-y",
        "-i", str(visual_track), "-i", str(music_looped),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-c:a", "aac", "-shortest",
        str(OUTPUT),
    ], label="mux")

    # --- TikTok description ---
    desc = OUTPUT.with_suffix(".txt")
    desc.write_text(
        "English Countryside in Constable's Style\n\n"
        "10 minutes of AI-generated landscape paintings in the style of John Constable. "
        "Hay wains, river bends, storm clouds, golden meadows. Pure pastoral peace.\n\n"
        "#constable #englishart #landscapepainting #aiart #classicalmusic "
        "#countryside #pastoral #johnConstable #bach #relaxing",
        encoding="utf-8",
    )

    # --- Cleanup temp ---
    print("\nCleaning up temp files...", flush=True)
    import shutil
    shutil.rmtree(TEMP_DIR)

    size_mb = OUTPUT.stat().st_size / 1024 / 1024
    print(f"\n=== DONE ===")
    print(f"Output: {OUTPUT} ({size_mb:.1f} MB)")


if __name__ == "__main__":
    main()
