#!/bin/bash
# Africa The Brave — 50 Comedy & Character videos
# Host-side script: runs 50 separate Docker containers sequentially
# All videos use african-stories mode for punchy character-driven narration
#
# Prerequisites:
#   - In WSL2 terminal: mount -t drvfs '\\BigCheese\Printer\Video Dump\2026-03-00 - VEO generated videos' /mnt/veo
#   - Docker Desktop running
#
# Usage (from Windows Git Bash):
#   bash atb_comedy_50_batch.sh

BASE="D:/video outs/auto/vidcreate"
VEO="/mnt/veo"
mkdir -p "$BASE/output"

run_video() {
  local TOWN="$1"
  local MODE="$2"
  local SRC_FOLDER="$3"

  echo ""
  echo "=========================================="
  echo "  [$TOWN]"
  echo "=========================================="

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

# ── STREET LIFE & HUSTLE ──────────────────────────────────────────────────────
run_video  danfo-driver-having-his-day               african-stories  "lagos"
run_video  okada-rider-no-helmet-no-fear             african-stories  "lagos"
run_video  balogun-market-survival-guide             african-stories  "lagos"
run_video  yellow-bus-lagos-rush-hour-chaos          african-stories  "lagos"
run_video  the-man-who-sells-everything-on-his-head  african-stories  "african markets"
run_video  agbero-park-tout-runs-the-show            african-stories  "lagos"
run_video  generator-repair-man-never-wrong          african-stories  "african stories"
run_video  the-fixer-who-fixes-nothing               african-stories  "african stories"
run_video  market-price-doubles-when-you-speak-english african-stories "african markets"
run_video  suya-man-closes-when-he-feels-like        african-stories  "african markets"

# ── FAMILY & HOME ─────────────────────────────────────────────────────────────
run_video  african-mum-cooking-no-recipe-needed      african-stories  "african stories"
run_video  dad-comes-home-everyone-behaves           african-stories  "african stories"
run_video  first-born-child-is-basically-a-parent    african-stories  "african stories"
run_video  african-home-visitor-stays-for-a-week     african-stories  "african stories"
run_video  the-cousin-who-stays-forever              african-stories  "african stories"
run_video  african-family-photo-nobody-smiles        african-stories  "african stories"
run_video  bringing-boyfriend-home-to-meet-the-family african-stories "african stories"
run_video  aunties-ask-when-are-you-marrying         african-stories  "african stories"
run_video  african-grandmother-wins-every-argument   african-stories  "african stories"
run_video  the-house-that-never-finishes-building    african-stories  "african stories"

# ── SCHOOL & GROWING UP ───────────────────────────────────────────────────────
run_video  the-class-prefect-took-their-job-too-far  african-stories  "african stories"
run_video  school-assembly-is-its-own-workout        african-stories  "african stories"
run_video  every-african-school-report-card-ever     african-stories  "african stories"
run_video  the-teacher-who-knew-your-parents         african-stories  "african stories"
run_video  african-tuckshop-economics-explained      african-stories  "african markets"
run_video  homework-excuse-olympics-africa-edition   african-stories  "african stories"
run_video  school-uniform-inspection-every-morning   african-stories  "african stories"

# ── RELIGION & CEREMONY ───────────────────────────────────────────────────────
run_video  african-pastor-drives-the-best-car        african-stories  "african stories"
run_video  church-announcement-section-takes-an-hour african-stories  "african stories"
run_video  when-the-prophet-calls-your-name          african-stories  "african stories"
run_video  african-funeral-has-the-best-food         african-stories  "african stories"
run_video  traditional-ceremony-dress-code-everyone-fails african-stories "african stories"
run_video  prayer-before-eating-goes-on-forever      african-stories  "african stories"

# ── TRANSPORT & GETTING AROUND ────────────────────────────────────────────────
run_video  matatu-driver-thinks-hes-in-formula-one   african-stories  "african comedy"
run_video  trotro-mate-never-has-change              african-stories  "african comedy"
run_video  african-road-trip-nothing-goes-to-plan    african-stories  "african stories"
run_video  motorcycle-taxi-negotiation-is-an-art     african-stories  "african stories"
run_video  pot-holes-so-big-they-have-names          african-stories  "african stories"

# ── ANIMALS & NATURE ──────────────────────────────────────────────────────────
run_video  goat-ate-my-homework-not-a-metaphor       african-stories  "african comedy"
run_video  the-chicken-that-escaped-before-christmas african-stories  "african comedy"
run_video  mosquito-the-real-apex-predator-africa    african-stories  "african stories"
run_video  cockroach-in-africa-different-species     african-stories  "african stories"
run_video  the-dog-that-belongs-to-everyone          african-stories  "african stories"

# ── MODERN AFRICA COMEDY ──────────────────────────────────────────────────────
run_video  african-whatsapp-group-nobody-asked-for   african-stories  "lagos"
run_video  mobile-data-runs-out-at-worst-moment      african-stories  "african stories"
run_video  african-nollywood-plot-makes-no-sense     african-stories  "nigeria"
run_video  when-the-wifi-goes-off-during-load-shedding african-stories "african stories"
run_video  african-customer-service-experience       african-stories  "lagos"
run_video  african-man-directions-are-never-direct   african-stories  "african stories"
run_video  grocery-shopping-with-an-african-parent   african-stories  "african markets"
run_video  the-african-response-to-any-illness       african-stories  "african stories"
run_video  african-time-is-a-different-timezone      african-stories  "african stories"
run_video  african-neighbour-knows-your-business     african-stories  "african stories"

echo ""
echo "=== ALL 50 COMEDY DONE ==="
