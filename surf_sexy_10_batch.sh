#!/bin/bash
# Sexy Surfer Videos — 10 suggestive, clickbait-style surf videos
# Mode: cornish-surf-comedy with very suggestive voice direction
# Titles designed for TikTok virality — suggestive but the actual content is surfing
# Output: output/surf risque/
#
# Usage:
#   bash surf_sexy_10_batch.sh > logs/surf_sexy_10_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"
VEO="/mnt/veo"
SURF_FOLDER="surfing"

SEXY_VOICE="Breathy, flirty narrator who is absolutely obsessed with surfers. Every single thing about surfing sounds sexual and the narrator leans ALL the way into it — mounting the board, going down, getting on top, riding it hard, the wetsuit peeling off, getting soaking wet, the lip, the tube, going deep. The narrator delivers it completely straight-faced as if they genuinely think they are just talking about surfing. Maximum innuendo. Zero swearing. Think: the most suggestive ASMR narrator who happens to be commentating on surfing. Breathy pauses between the suggestive bits. Slow. Knowing."

mkdir -p "$BASE/output/surf risque"
mkdir -p "$BASE/logs"

run_sexy_video() {
  local SLUG="$1"
  local SEED="$2"
  local DISPLAY="$3"

  echo ""
  echo "=========================================="
  echo "  [$SLUG] — $DISPLAY"
  echo "=========================================="

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -e "TOWN_DISPLAY=$DISPLAY" \
    -e "VOICE_DIR=$SEXY_VOICE" \
    -v "$BASE:/opt/vidcreate" \
    -v "$VEO/$SURF_FOLDER:/opt/vidcreate/input_videos/$SLUG:ro" \
    vidcreate:latest \
    -c "python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $SLUG \
      --town-display \"\$TOWN_DISPLAY\" \
      --mode cornish-surf-comedy \
      --count-per-town 1 \
      --target-duration 120 \
      --audio-speed 1.0 \
      --generate-music \
      --music-volume 0.10 \
      --seed $SEED \
      --clip-max-duration 6 \
      --audio-instructions \"\$VOICE_DIR\" \
      --output-dir /opt/vidcreate/output/surf\ risque \
      --render"
}

# ── 10 SEXY SURF VIDEOS ──────────────────────────────────────────────────────
run_sexy_video  surfer-girls-do-this-in-bed           701  "Surfer Girls Do This In Bed"
run_sexy_video  things-surfers-do-with-their-hands     702  "Things Surfers Do With Their Hands"
run_sexy_video  surfer-boys-take-it-off               703  "Surfer Boys Take It Off"
run_sexy_video  what-surfers-really-do-in-the-water   704  "What Surfers Really Do In The Water"
run_sexy_video  surfer-girls-get-on-top               705  "Surfer Girls Get On Top"
run_sexy_video  how-surfers-like-it-wet               706  "How Surfers Like It Wet"
run_sexy_video  surfer-boys-go-deep                   707  "Surfer Boys Go Deep"
run_sexy_video  what-happens-inside-the-tube          708  "What Happens Inside The Tube"
run_sexy_video  surfer-girls-ride-it-hard             709  "Surfer Girls Ride It Hard"
run_sexy_video  the-sounds-surfers-make               710  "The Sounds Surfers Make"

echo ""
echo "=== ALL 10 SEXY SURF VIDEOS DONE ==="
