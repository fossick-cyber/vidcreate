#!/bin/bash
# Mozambique Drive — 10 x 3-minute cheeky driving videos
# Mode: africa-road-trip — dashcam narrator, road-specific, cheeky and funny
# 10 different story angles mapped across 6 pre-cut drive segments
# Output goes to output/mozambique drive/
#
# Prerequisites:
#   - input_videos/mozdrv-01 through mozdrv-06 must exist (pre-cut segments)
#   - Docker Desktop running
#
# Usage:
#   bash mozambique_drive_10_batch.sh > logs/mozambique_drive_10_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"
OUT="$BASE/output/mozambique drive"

mkdir -p "$OUT"
mkdir -p "$BASE/logs"

run_moz_video() {
  local TOWN="$1"
  local SEGMENT="$2"   # which mozdrv-XX folder to use as input

  echo ""
  echo "=========================================="
  echo "  [$TOWN] — segment: $SEGMENT"
  echo "=========================================="

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -v "$BASE:/opt/vidcreate" \
    -v "$BASE/input_videos/$SEGMENT:/opt/vidcreate/input_videos/$TOWN:ro" \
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
      --output-dir /opt/vidcreate/output/mozambique\ drive \
      --render"
}

# ── 10 MOZAMBIQUE DRIVE STORIES ───────────────────────────────────────────────
# Each video gets a different story angle + a different (or recycled) footage window

run_moz_video  moz-the-road-that-fights-back              mozdrv-01
run_moz_video  moz-trusting-strangers-mozambique          mozdrv-02
run_moz_video  moz-roadside-economy                       mozdrv-03
run_moz_video  moz-why-im-never-renting-this-car-again    mozdrv-04
run_moz_video  moz-mozambique-speed-limits-are-suggestions mozdrv-05
run_moz_video  moz-the-landscape-nobody-warned-me-about   mozdrv-06
run_moz_video  moz-fuel-stops-and-other-adventures        mozdrv-02
run_moz_video  moz-animals-own-this-road                  mozdrv-04
run_moz_video  moz-radio-is-broken-and-im-okay-with-it    mozdrv-03
run_moz_video  moz-i-would-absolutely-do-this-again       mozdrv-06

echo ""
echo "=== ALL 10 MOZAMBIQUE DRIVE VIDEOS DONE ==="
