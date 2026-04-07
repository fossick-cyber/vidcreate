#!/bin/bash
# Surfer Girls & Surfer Boys — 20 slightly risque surf commentary videos
# Mode: surf-rude — crude, bawdy, cheeky, adult comedy
# 10 x "Surfer Girls" + 10 x "Surfer Boys"
# All footage from V: drive surfing folder (129 clips)
# Output: output/surf risque/
#
# Prerequisites:
#   - In WSL2: mount -t drvfs '\\BigCheese\Printer\Video Dump\2026-03-00 - VEO generated videos' /mnt/veo
#   - Docker Desktop running
#
# Usage:
#   bash surf_risque_20_batch.sh > logs/surf_risque_20_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"
VEO="/mnt/veo"
SURF_FOLDER="surfing"

mkdir -p "$BASE/output/surf risque"
mkdir -p "$BASE/logs"

run_risque_video() {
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
    -v "$BASE:/opt/vidcreate" \
    -v "$VEO/$SURF_FOLDER:/opt/vidcreate/input_videos/$SLUG:ro" \
    vidcreate:latest \
    -c "python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $SLUG \
      --town-display \"\$TOWN_DISPLAY\" \
      --mode surf-rude \
      --count-per-town 1 \
      --target-duration 90 \
      --audio-speed 1.0 \
      --generate-music \
      --music-volume 0.12 \
      --seed $SEED \
      --output-dir /opt/vidcreate/output/surf\ risque \
      --render"
}

# ── SURFER GIRLS (10) ────────────────────────────────────────────────────────
run_risque_video  surfer-girls-wetsuit-struggle          501  "Surfer Girls — The Wetsuit Struggle"
run_risque_video  surfer-girls-paddle-out                502  "Surfer Girls Paddling Out"
run_risque_video  surfer-girls-barrel-queens             503  "Surfer Girls — Barrel Queens"
run_risque_video  surfer-girls-wipeout-compilation       504  "Surfer Girls Spectacular Wipeouts"
run_risque_video  surfer-girls-beach-walk                505  "Surfer Girls — The Beach Walk"
run_risque_video  surfer-girls-sunset-session            506  "Surfer Girls Sunset Session"
run_risque_video  surfer-girls-competition-day           507  "Surfer Girls Competition Day"
run_risque_video  surfer-girls-longboard-style           508  "Surfer Girls — Longboard Style"
run_risque_video  surfer-girls-cold-water-cornwall       509  "Surfer Girls in Freezing Cornwall"
run_risque_video  surfer-girls-best-tricks               510  "Surfer Girls — Best Tricks"

# ── SURFER BOYS (10) ─────────────────────────────────────────────────────────
run_risque_video  surfer-boys-showing-off                521  "Surfer Boys Showing Off"
run_risque_video  surfer-boys-wipeout-hall-of-shame      522  "Surfer Boys Wipeout Hall of Shame"
run_risque_video  surfer-boys-wetsuit-drama              523  "Surfer Boys — The Wetsuit Drama"
run_risque_video  surfer-boys-big-wave-ego               524  "Surfer Boys Big Wave Ego"
run_risque_video  surfer-boys-beach-strut                525  "Surfer Boys — The Beach Strut"
run_risque_video  surfer-boys-paddle-battle              526  "Surfer Boys Paddle Battle"
run_risque_video  surfer-boys-aerial-attempts            527  "Surfer Boys Aerial Attempts"
run_risque_video  surfer-boys-dawn-patrol                528  "Surfer Boys Dawn Patrol"
run_risque_video  surfer-boys-after-surf-car-park        529  "Surfer Boys — The Car Park Scene"
run_risque_video  surfer-boys-legends-in-their-own-minds 530  "Surfer Boys — Legends In Their Own Minds"

echo ""
echo "=== ALL 20 RISQUE SURF VIDEOS DONE ==="
