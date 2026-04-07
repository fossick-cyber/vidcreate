#!/bin/bash
# Africa The Brave — 100 varied videos (batch 2)
# Host-side script: runs 100 separate Docker containers sequentially
#
# Prerequisites:
#   - In WSL2 terminal: mount -t drvfs '\\BigCheese\Printer\Video Dump\2026-03-00 - VEO generated videos' /mnt/veo
#   - Docker Desktop running
#
# Usage (from Windows Git Bash):
#   bash atb_100_batch.sh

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

# ── WILDLIFE (25) ─────────────────────────────────────────────────────────────
run_video  cheetah-is-built-different               africa-the-brave  "Africa safari 9-16"
run_video  why-elephants-run-the-savanna             africa-the-brave  "Africa safari 9-16"
run_video  hippo-most-dangerous-animal               africa-the-brave  "Africa safari 9-16"
run_video  lions-are-actually-lazy                   africa-the-brave  "Africa safari 9-16"
run_video  crocodile-hasnt-changed-200-million-years africa-the-brave  "Africa safari 9-16"
run_video  wildebeest-migration-one-million          africa-the-brave  "Africa safari 9-16"
run_video  giraffe-is-weirder-than-you-think         africa-the-brave  "Africa safari 9-16"
run_video  africa-has-wild-dogs-not-hyenas           africa-the-brave  "Africa safari 9-16"
run_video  leopard-is-the-shadow-hunter              africa-the-brave  "Africa safari 9-16"
run_video  gorilla-family-just-like-yours            africa-the-brave  "Africa safari 9-16"
run_video  africa-has-penguins                       africa-the-brave  "Africa safari 9-16"
run_video  bird-guides-humans-to-honey               africa-the-brave  "Africa safari 9-16"
run_video  rhino-horn-worth-more-than-gold           africa-the-brave  "Africa safari 9-16"
run_video  baboons-running-a-civilization            africa-the-brave  "Africa safari 9-16"
run_video  africa-night-shift-after-dark             africa-the-brave  "Africa safari 9-16"
run_video  zebra-stripes-nobody-agrees               africa-the-brave  "Africa safari 9-16"
run_video  cape-buffalo-will-never-forgive-you       africa-the-brave  "Africa safari 9-16"
run_video  chimpanzee-uses-tools-better-than-humans  africa-the-brave  "Africa safari 9-16"
run_video  snake-showdown-africa-top-5               africa-the-brave  "Africa safari 9-16"
run_video  smallest-hunters-africa                   africa-the-brave  "Africa safari 9-16"
run_video  elephant-grief-is-real                    africa-the-brave  "Africa safari 9-16"
run_video  hyena-not-what-disney-told-you            africa-the-brave  "Africa safari 9-16"
run_video  africa-ocean-life-they-never-show         africa-the-brave  "Africa safari 9-16"
run_video  great-white-shark-capital-is-africa       africa-the-brave  "Africa safari 9-16"
run_video  lion-vs-buffalo-who-actually-wins         africa-the-brave  "Africa safari 9-16"

# ── COUNTRY SPOTLIGHTS (20) ───────────────────────────────────────────────────
run_video  kenya-is-not-just-safari                  africa-the-brave  "africa by country 9-16"
run_video  ethiopia-oldest-country-on-earth          africa-the-brave  "africa by country 9-16"
run_video  tanzania-zanzibar-nobody-told-me          africa-the-brave  "africa by country 9-16"
run_video  senegal-coolest-country-never-visited     africa-the-brave  "africa by country 9-16"
run_video  south-africa-11-languages-one-country     africa-the-brave  "africa by country 9-16"
run_video  ivory-coast-richest-nobody-talks-about    africa-the-brave  "africa by country 9-16"
run_video  cameroon-africa-in-miniature              africa-the-brave  "africa by country 9-16"
run_video  botswana-done-everything-right            africa-the-brave  "africa by country 9-16"
run_video  zambia-victoria-falls-our-side-too        africa-the-brave  "africa by country 9-16"
run_video  angola-richest-country-never-googled      africa-the-brave  "africa by country 9-16"
run_video  benin-original-vodou-not-voodoo           africa-the-brave  "africa by country 9-16"
run_video  mali-empire-richer-than-europe            africa-the-brave  "africa by country 9-16"
run_video  zanzibar-was-a-sultanate                  africa-the-brave  "africa by country 9-16"
run_video  addis-ababa-highest-capital-africa        africa-the-brave  "africa by country 9-16"
run_video  cape-verde-nobody-expects-this            africa-the-brave  "africa by country 9-16"
run_video  djibouti-strategic-location-everyone-wants africa-the-brave "africa by country 9-16"
run_video  namibia-most-dramatic-landscapes          africa-the-brave  "africa by country 9-16"
run_video  uganda-pearl-of-africa-churchill-right    africa-the-brave  "africa by country 9-16"
run_video  zimbabwe-ruins-rewrote-history            africa-the-brave  "africa by country 9-16"
run_video  reunion-island-france-but-in-africa       africa-the-brave  "africa by country 9-16"

# ── NIGERIAN DEEP DIVES (10) ──────────────────────────────────────────────────
run_video  nollywood-third-largest-film-industry     africa-the-brave  "nigeria"
run_video  lagos-traffic-its-own-ecosystem           africa-the-brave  "lagos"
run_video  afrobeats-conquered-the-world             africa-the-brave  "nigeria"
run_video  nigerian-food-ranked-by-a-nigerian        africa-the-brave  "lagos"
run_video  lagos-island-vs-mainland-real-divide      africa-the-brave  "lagos"
run_video  yoruba-igbo-hausa-different-universe      africa-the-brave  "nigeria"
run_video  eyo-festival-lagos-streets-go-white       african-stories   "lagos"
run_video  nigerian-entrepreneur-spirit              africa-the-brave  "lagos"
run_video  lagos-at-3am-different-city               african-stories   "lagos"
run_video  benin-bronzes-britain-owes-africa         africa-the-brave  "nigeria"

# ── FOOD & DRINK (10) ─────────────────────────────────────────────────────────
run_video  african-breakfast-nobody-talks-about      africa-the-brave  "african food"
run_video  fermented-foods-of-africa-that-slap       africa-the-brave  "african food"
run_video  suya-greatest-street-food-on-earth        africa-the-brave  "african markets"
run_video  african-tea-culture-underrated            africa-the-brave  "african food"
run_video  african-street-food-you-cant-get-anywhere africa-the-brave  "african markets"
run_video  market-women-running-africas-economy      africa-the-brave  "african markets"
run_video  african-spices-rest-of-world-behind       africa-the-brave  "african food"
run_video  palm-oil-everything-you-think-is-wrong    africa-the-brave  "african food"
run_video  ugali-sadza-fufu-pap-same-argument        africa-the-brave  "african markets"
run_video  african-spirits-you-didnt-know-existed    africa-the-brave  "african food"

# ── HISTORY & HERITAGE (10) ───────────────────────────────────────────────────
run_video  mansa-musa-richest-human-who-ever-lived   africa-the-brave  "africa by country 9-16"
run_video  great-zimbabwe-built-without-mortar       africa-the-brave  "africa by country 9-16"
run_video  slave-castles-ghana-everyone-should-visit africa-the-brave  "africa-the-brave"
run_video  africa-invented-writing-before-europe     africa-the-brave  "africa-the-brave"
run_video  battle-of-adwa-africa-beat-europe-1896    africa-the-brave  "africa by country 9-16"
run_video  great-sphinx-older-than-egypt-maybe       africa-the-brave  "africa-the-brave"
run_video  timbuktu-had-university-before-oxford     africa-the-brave  "africa by country 9-16"
run_video  dahomey-amazons-real-female-warriors      africa-the-brave  "africa-the-brave"
run_video  ghana-empire-controlled-gold-500-years    africa-the-brave  "africa-the-brave"
run_video  scramble-for-africa-borders-still-there   africa-the-brave  "africa by country 9-16"

# ── COMEDY & RELATABLE (10) ───────────────────────────────────────────────────
run_video  african-parent-apology-tour               african-stories   "african stories"
run_video  every-african-at-the-airport              african-stories   "african stories"
run_video  african-church-is-different-dimension     african-stories   "african stories"
run_video  african-school-punishment-was-a-sport     african-stories   "african stories"
run_video  goat-on-roof-normal-tuesday               african-stories   "african comedy"
run_video  african-uncle-who-knows-everything        african-stories   "african stories"
run_video  african-wedding-is-not-one-day            african-stories   "african stories"
run_video  light-off-generator-on-full-story         african-stories   "african stories"
run_video  african-shop-that-sells-everything        african-stories   "african markets"
run_video  overloaded-matatu-still-fits-one-more     african-stories   "african comedy"

# ── CULTURE & PEOPLE (10) ─────────────────────────────────────────────────────
run_video  african-fashion-took-over-world-quietly   africa-the-brave  "africa hero"
run_video  languages-of-africa-2000-of-them          africa-the-brave  "africa by country 9-16"
run_video  african-architecture-never-in-docs        africa-the-brave  "africa by country 9-16"
run_video  africa-youngest-population-on-earth       africa-the-brave  "africa hero"
run_video  african-music-genres-not-afrobeats        africa-the-brave  "africa hero"
run_video  how-lobola-bride-price-works              african-stories   "african stories"
run_video  african-proverbs-that-are-just-facts      africa-the-brave  "africa hero"
run_video  african-handshake-takes-45-seconds        african-stories   "african stories"
run_video  african-hair-culture-5000-years-old       africa-the-brave  "africa hero"
run_video  ubuntu-i-am-because-we-are                africa-the-brave  "africa hero"

# ── LANDSCAPE & NATURE (5) ────────────────────────────────────────────────────
run_video  africa-most-dramatic-landscapes-on-earth  africa-the-brave  "africa hero"
run_video  nile-not-where-you-think-it-starts        africa-the-brave  "africa by country 9-16"
run_video  africa-largest-desert-and-jungle          africa-the-brave  "africa hero"
run_video  lake-victoria-basically-inland-sea        africa-the-brave  "africa hero"
run_video  african-night-sky-no-light-pollution      africa-the-brave  "rural africa"

echo ""
echo "=== ALL 100 DONE ==="
