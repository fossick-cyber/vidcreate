#!/bin/bash
# Safari YouTube Documentaries — 4 long-form landscape videos
# Mode: youtube-documentary (BBC-style, 60s scenes, chapter timestamps, YouTube description)
# Format: 1920x1080 landscape, gpt-4o-tts / marin voice
#
# Prerequisites:
#   - In WSL2: mount -t drvfs '\\BigCheese\Printer\Video Dump\2026-03-00 - VEO generated videos' /mnt/veo
#   - Docker Desktop running
#
# Usage:
#   bash safari_youtube_4_batch.sh > logs/safari_youtube_4_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"
VEO="/mnt/veo"
SAFARI_FOLDER="Africa safari 16-9"

mkdir -p "$BASE/output"
mkdir -p "$BASE/logs"

run_safari_video() {
  local TOWN="$1"
  local DURATION="$2"

  echo ""
  echo "=========================================="
  echo "  [$TOWN] — ${DURATION}s"
  echo "=========================================="

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -v "$BASE:/opt/vidcreate" \
    -v "$VEO/$SAFARI_FOLDER:/opt/vidcreate/input_videos/$TOWN:ro" \
    vidcreate:latest \
    -c "python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $TOWN \
      --mode youtube-documentary \
      --count-per-town 1 \
      --target-duration $DURATION \
      --landscape \
      --audio-speed 1.0 \
      --generate-music \
      --music-volume 0.10 \
      --clip-max-duration 8 \
      --render"
}

# ── 4 SAFARI YOUTUBE DOCUMENTARIES ───────────────────────────────────────────

# 1. The Great Migration — wildebeest, zebras, river crossings, predators
run_safari_video  africa-great-migration              420

# 2. Big Cats — lions, leopards, cheetahs, servals, caracals
run_safari_video  africa-big-cats-savanna             420

# 3. Elephants — social bonds, babies, charging bulls, grief, Tsavo reds
run_safari_video  africa-elephants-never-forget       480

# 4. Hidden World — aardvark, pangolin, painted wolves, shoebill, rare species
run_safari_video  africa-hidden-world-rare-animals    360

echo ""
echo "=== ALL 4 SAFARI YOUTUBE DOCS DONE ==="
