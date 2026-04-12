#!/bin/bash
# Girls of XXX — 8 pre-scripted cheeky videos
# Uses pre-written manifests in manifests/girls-of-XXX/
# Mode: cheeky (but manifest overrides script generation)
# Output: output/girls of cornwall/
#
# Usage:
#   bash girls_of_8_batch.sh > logs/girls_of_8_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"

mkdir -p "$BASE/output/girls of cornwall"
mkdir -p "$BASE/logs"

run_girls() {
  local SLUG="$1"
  local MUSIC="$2"

  echo ""
  echo "=========================================="
  echo "  [$SLUG]"
  echo "=========================================="

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -e "MUSIC_PROMPT=$MUSIC" \
    -v "$BASE:/opt/vidcreate" \
    vidcreate:latest \
    -c "python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $SLUG \
      --mode cheeky \
      --count-per-town 1 \
      --target-duration 120 \
      --audio-speed 1.0 \
      --generate-music \
      --music-volume 0.06 \
      --clip-max-duration 8 \
      --music-prompt \"\$MUSIC_PROMPT\" \
      --output-dir /opt/vidcreate/output/girls\ of\ cornwall \
      --render"
}

run_girls girls-of-penzance   "cheeky ukulele pop, flirty and bouncy, Love Island vibes, playful, no vocals"
run_girls girls-of-newlyn     "warm bossa nova guitar, seductive harbour vibes, late night, no vocals"
run_girls girls-of-mousehole  "playful jazz piano, cocktail lounge, cheeky wink, no vocals"
run_girls girls-of-st-just    "moody indie folk guitar, windswept romance, remote and intimate, no vocals"
run_girls girls-of-redruth    "cheeky 90s R&B beat, smooth bass, confident slow jam, no vocals"
run_girls girls-of-hayle      "tropical pop guitar, breezy laid-back summer, no vocals"
run_girls girls-of-st-ives    "French cafe accordion, romantic and charming, Amelie vibes, no vocals"
run_girls girls-of-camborne   "honky tonk piano, saloon bar energy, rowdy and cheeky, no vocals"

echo ""
echo "=== ALL 8 GIRLS OF CORNWALL DONE ==="
