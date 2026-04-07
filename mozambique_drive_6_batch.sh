#!/bin/bash
# Mozambique Drive — 6 x 3-minute road trip vlog videos
# All 6 use the full DJI drive footage — different story angles, natural overlap
# Mode: africa-vlogger (confessional, funny, cheeky travel vlog)
#
# Prerequisites:
#   - In WSL2: mount -t drvfs '\\BigCheese\Printer\Video Dump\2026-03-00 - VEO generated videos' /mnt/veo
#   - Docker Desktop running
#
# Usage:
#   bash mozambique_drive_6_batch.sh

BASE="D:/video outs/auto/vidcreate"
VEO="/mnt/veo"
DRIVE_FOLDER="MOZAMBIQUE LONG DRIVE"

CHEEKY_VOICE="Warm, cheeky, slightly unhinged road trip narrator — sounds like someone who has been driving for three days straight and is absolutely loving every terrible moment of it. Confessional and direct, like voice-noting your group chat from the middle of nowhere. Comic timing is everything: speed up when rambling, slow right down before the punchline. Slightly sweary when it lands — not gratuitous, just honest. Self-deprecating to the point of absurdity. Occasional <laugh> and <groan> mid-sentence where the absurdity genuinely gets to them. Sounds real, not polished."

mkdir -p "$BASE/output"

run_drive_video() {
  local TOWN="$1"

  echo ""
  echo "=========================================="
  echo "  [$TOWN]"
  echo "=========================================="

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -v "$BASE:/opt/vidcreate" \
    -v "$VEO/$DRIVE_FOLDER:/opt/vidcreate/input_videos/$TOWN:ro" \
    vidcreate:latest \
    -c "python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $TOWN \
      --mode africa-vlogger \
      --count-per-town 1 \
      --target-duration 180 \
      --audio-speed 1.0 \
      --generate-music \
      --music-volume 0.10 \
      --audio-instructions \"$CHEEKY_VOICE\" \
      --render"
}

# ── 6 DRIVING STORIES — same footage, different narrative angle ───────────────
run_drive_video  mozambique-drive-nothing-prepared-me
run_drive_video  mozambique-potholes-are-just-road-suggestions
run_drive_video  mozambique-i-stopped-i-shouldnt-have-stopped
run_drive_video  mozambique-google-maps-is-a-complete-lie
run_drive_video  mozambique-roadside-vendors-are-winning-at-life
run_drive_video  mozambique-why-you-should-drive-not-fly

echo ""
echo "=== ALL 6 MOZAMBIQUE DRIVE VIDEOS DONE ==="
