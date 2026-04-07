#!/bin/bash
# Mozambique Road Trip — 6 x 3-minute cheeky driving videos
# Uses africa-road-trip mode — specific, funny, slightly risqué dashcam narration
# Each video uses a different overlapping 200s segment of the drive footage
#
# Prerequisites:
#   - Segment folders must exist: input_videos/mozdrv-01 through mozdrv-06
#   - Docker Desktop running
#
# Usage:
#   bash mozambique_roadtrip_6_batch.sh

BASE="D:/video outs/auto/vidcreate"

run_drive_video() {
  local TOWN="$1"
  local SEGMENT="$2"

  echo ""
  echo "=========================================="
  echo "  [$TOWN] using $SEGMENT"
  echo "=========================================="

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -v "$BASE:/opt/vidcreate" \
    vidcreate:latest \
    -c "python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $TOWN \
      --mode africa-road-trip \
      --count-per-town 1 \
      --target-duration 180 \
      --audio-speed 1.0 \
      --generate-music \
      --music-volume 0.10 \
      --render"
}

# Segments are pre-mounted in input_videos — each run picks up its own folder
# because the town name matches the input_videos subfolder name

run_drive_video  mozdrv-01  "0-200s   — opening of the drive"
run_drive_video  mozdrv-02  "80-280s  — early road chaos"
run_drive_video  mozdrv-03  "180-380s — mid drive"
run_drive_video  mozdrv-04  "300-500s — deeper into Mozambique"
run_drive_video  mozdrv-05  "420-620s — late drive"
run_drive_video  mozdrv-06  "486-686s — final stretch"

echo ""
echo "=== ALL 6 MOZ ROAD TRIP VIDEOS DONE ==="
