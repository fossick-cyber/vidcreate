#!/bin/bash
# Africa The Brave — 20 varied videos
# Host-side script: runs 20 separate Docker containers
# Each mounts the right VEO folder directly from the network — no copying
#
# Prerequisites:
#   - In WSL2 terminal: mount -t drvfs '\\BigCheese\Printer\Video Dump\2026-03-00 - VEO generated videos' /mnt/veo
#   - Docker Desktop running
#
# Usage (from Windows Git Bash):
#   bash atb_20_batch.sh

BASE="D:/video outs/auto/vidcreate"
VEO="/mnt/veo"
OUT="$BASE/output/africa-the-brave"
mkdir -p "$OUT"

run_video() {
  local TOWN="$1"
  local MODE="$2"
  local SRC_FOLDER="$3"

  echo ""
  echo "=========================================="
  echo "  [$TOWN]"
  echo "=========================================="
  mkdir -p "$OUT"

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -v "$BASE:/opt/vidcreate" \
    -v "$VEO/$SRC_FOLDER:/opt/vidcreate/input_videos/$TOWN:ro" \
    vidcreate:latest \
    -c "python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $TOWN \
      --mode $MODE \
      --count-per-town 1 \
      --target-duration 90 \
      --audio-speed 1.0 \
      --generate-music \
      --music-volume 0.12 \
      --render"
}

# ── COUNTRY SPOTLIGHTS ──────────────────────────────────────────────────────────
run_video  lagos-not-what-cnn-told-you      africa-the-brave  "africa-the-brave"
run_video  ghana-most-extra-country          africa-the-brave  "africa-the-brave"
run_video  morocco-will-break-your-brain     africa-the-brave  "africa-the-brave"
run_video  rwanda-did-what-in-30-years       africa-the-brave  "africa-the-brave"
run_video  mozambique-most-underrated        africa-the-brave  "africa-the-brave"

# ── COMEDY CHARACTER STUDIES ────────────────────────────────────────────────────
run_video  man-pounds-fufu-regrets-it        african-stories   "african stories"
run_video  nigerian-auntie-runs-wedding      african-stories   "african stories"
run_video  generator-king-nigeria            african-stories   "african stories"
run_video  barber-said-trust-me              african-stories   "african stories"
run_video  city-girl-visits-the-village      african-stories   "african stories"
run_video  market-woman-vs-customer          african-stories   "african stories"

# ── FOOD ────────────────────────────────────────────────────────────────────────
run_video  jollof-war-ghana-is-wrong         africa-the-brave  "african food"
run_video  african-street-food-tier-list     africa-the-brave  "african food"
run_video  african-food-west-never-heard-of  africa-the-brave  "african markets"

# ── WILDLIFE ────────────────────────────────────────────────────────────────────
run_video  africas-wildlife-will-floor-you   africa-the-brave  "Africa safari 9-16"
run_video  africas-most-dangerous-animals    africa-the-brave  "Africa safari 9-16"

# ── CULTURE ─────────────────────────────────────────────────────────────────────
run_video  matatu-art-kenyas-moving-galleries  africa-the-brave  "africa hero"
run_video  argungu-80000-people-bare-hands     africa-the-brave  "africa-the-brave"

# ── WARM / ATMOSPHERIC ──────────────────────────────────────────────────────────
run_video  african-village-life-hits-different  africa-stories  "rural africa"
run_video  africa-at-night-different-planet     africa-stories  "rural africa"

echo ""
echo "=== ALL 20 DONE ==="
