#!/bin/bash
# Surfer Girls & Boys — 10 cheeky, sexually charged surf commentary videos
# Mode: cornish-surf-comedy with custom cheeky voice direction
# No swearing — just innuendo, double entendres, and suggestive observations
# 5 x girls + 5 x boys
# Output: output/surf risque/
#
# Usage:
#   bash surf_risque_10_batch.sh > logs/surf_risque_10_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"
VEO="/mnt/veo"
SURF_FOLDER="surfing"

CHEEKY_VOICE="Warm, cheeky narrator who finds surfers incredibly attractive and cannot stop noticing. Playful innuendo on every line — the wetsuit, the paddling, the riding, the wipeouts — everything sounds suggestive and the narrator knows it. Flirty and admiring, never crude or sweary. Think Love Island narrator meets surf documentary. Pacing: slow and suggestive on the good bits, quick and breathless when impressed. Absolutely no swearing — just raised eyebrows and knowing smiles you can hear."

mkdir -p "$BASE/output/surf risque"
mkdir -p "$BASE/logs"

run_cheeky_video() {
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
    -e "VOICE_DIR=$CHEEKY_VOICE" \
    -v "$BASE:/opt/vidcreate" \
    -v "$VEO/$SURF_FOLDER:/opt/vidcreate/input_videos/$SLUG:ro" \
    vidcreate:latest \
    -c "python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $SLUG \
      --town-display \"\$TOWN_DISPLAY\" \
      --mode cornish-surf-comedy \
      --count-per-town 1 \
      --target-duration 90 \
      --audio-speed 1.0 \
      --generate-music \
      --music-volume 0.12 \
      --seed $SEED \
      --audio-instructions \"\$VOICE_DIR\" \
      --output-dir /opt/vidcreate/output/surf\ risque \
      --render"
}

# ── SURFER GIRLS (5) ─────────────────────────────────────────────────────────
run_cheeky_video  surfer-girls-wetsuit-struggle      501  "Surfer Girls Getting Into Wetsuits"
run_cheeky_video  surfer-girls-paddle-out            502  "Surfer Girls Paddling Out"
run_cheeky_video  surfer-girls-riding-waves          503  "Surfer Girls Riding Waves"
run_cheeky_video  surfer-girls-wipeout-compilation   504  "Surfer Girls Spectacular Wipeouts"
run_cheeky_video  surfer-girls-sunset-session        505  "Surfer Girls At Sunset"

# ── SURFER BOYS (5) ──────────────────────────────────────────────────────────
run_cheeky_video  surfer-boys-showing-off            521  "Surfer Boys Showing Off"
run_cheeky_video  surfer-boys-wetsuit-drama          522  "Surfer Boys And The Wetsuit Situation"
run_cheeky_video  surfer-boys-paddle-battle          523  "Surfer Boys Paddling Hard"
run_cheeky_video  surfer-boys-wipeout-hall-of-shame  524  "Surfer Boys Wipeout Hall of Shame"
run_cheeky_video  surfer-boys-beach-strut            525  "Surfer Boys Walking The Beach"

echo ""
echo "=== ALL 10 CHEEKY SURF VIDEOS DONE ==="
