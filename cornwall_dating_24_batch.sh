#!/bin/bash
# Cornwall Dating Series — 24 cheeky videos
# 8 x "Girls of XXX" + 8 x "Boys from XXX" + 8 x "Dating in XXX"
# Mode: penzance-rude with custom risque voice — no swearing, maximum innuendo
# Output: output/cornwall dating/
#
# Usage:
#   bash cornwall_dating_24_batch.sh > logs/cornwall_dating_24_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"

GIRLS_VOICE="Extremely flirty, breathy narrator — a local lad who is absolutely obsessed with the girls from this town. Every single girl is apparently gorgeous and incredibly welcoming. They are always inviting people in, opening up, going down, getting wet, showing visitors around, letting people come and go as they please. The whole town is full of easy-going girls who love company, especially at night. The narrator delivers ALL of this as innocent descriptions of friendly village life — completely straight-faced. The sexual tension is in every single line but never acknowledged. ABSOLUTELY NO SWEAR WORDS — not even mild ones like bloody or damn. The comedy is pure innuendo, double entendre, and suggestive phrasing only. Warm breathy Cornish accent, slow on the suggestive bits, like whispering gossip."

BOYS_VOICE="Extremely flirty female narrator who has personally experienced every boy in this town and has very detailed opinions. The boys are always getting it out, showing off how big theirs is, going at it for hours, finishing too quickly, not lasting the distance, getting it up, going down, pulling hard, thrusting into waves. They love handling their equipment. Some have impressive stamina, others are all done in thirty seconds. The narrator describes all of this as if talking about fishing and surfing, completely innocent. ABSOLUTELY NO SWEAR WORDS — not even mild ones. Pure innuendo and double entendre only. Warm, knowing, slightly breathless Cornish female accent."

DATING_VOICE="David Attenborough narrating a wildlife mating documentary set in a Cornish town. The narrator observes the local mating rituals with complete scientific sincerity. The males display their plumage in the car park. The females select mates based on chip portion size. Courtship begins with prolonged eye contact across the pub. The mounting ritual involves climbing into a Range Rover. The pair bond is sealed by sharing a pasty. Territorial disputes are settled by who can reverse down the narrowest lane. ABSOLUTELY NO SWEAR WORDS. Deadpan BBC documentary delivery. The narrator genuinely believes they are narrating Planet Earth. Every line drips with accidental sexual meaning that the narrator is completely oblivious to."

mkdir -p "$BASE/output/cornwall dating"
mkdir -p "$BASE/logs"

run_dating() {
  local SLUG="$1"
  local SEED="$2"
  local DISPLAY="$3"
  local VOICE="$4"
  local MUSIC="$5"

  echo ""
  echo "=========================================="
  echo "  [$SLUG] — $DISPLAY"
  echo "=========================================="

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -e "TOWN_DISPLAY=$DISPLAY" \
    -e "VOICE_DIR=$VOICE" \
    -e "MUSIC_PROMPT=$MUSIC" \
    -v "$BASE:/opt/vidcreate" \
    vidcreate:latest \
    -c "python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $SLUG \
      --town-display \"\$TOWN_DISPLAY\" \
      --mode cheeky \
      --count-per-town 1 \
      --target-duration 120 \
      --audio-speed 1.0 \
      --generate-music \
      --music-volume 0.06 \
      --seed $SEED \
      --clip-max-duration 8 \
      --audio-instructions \"\$VOICE_DIR\" \
      --music-prompt \"\$MUSIC_PROMPT\" \
      --output-dir /opt/vidcreate/output/cornwall\ dating \
      --render"
}

# ── GIRLS OF... (8) ──────────────────────────────────────────────────────────
run_dating girls-of-penzance          801 "Girls of Penzance"   "$GIRLS_VOICE" "cheeky ukulele pop, flirty and bouncy, Love Island vibes, no vocals"
run_dating girls-of-newlyn            802 "Girls of Newlyn"     "$GIRLS_VOICE" "warm bossa nova guitar, seductive and smooth, late night bar, no vocals"
run_dating girls-of-mousehole         803 "Girls of Mousehole"  "$GIRLS_VOICE" "playful jazz piano, cocktail lounge, wink and a smile, no vocals"
run_dating girls-of-st-just           804 "Girls of St Just"    "$GIRLS_VOICE" "indie folk guitar, warm and inviting, campfire energy, no vocals"
run_dating girls-of-redruth           805 "Girls of Redruth"    "$GIRLS_VOICE" "cheeky 90s R&B beat, smooth bass, slow jam energy, no vocals"
run_dating girls-of-hayle             806 "Girls of Hayle"      "$GIRLS_VOICE" "tropical pop guitar, breezy summer holiday, no vocals"
run_dating girls-of-st-ives           807 "Girls of St Ives"    "$GIRLS_VOICE" "French cafe accordion, romantic and charming, Amelie vibes, no vocals"
run_dating girls-of-camborne          808 "Girls of Camborne"   "$GIRLS_VOICE" "honky tonk piano, saloon bar energy, cheeky and rowdy, no vocals"

# ── BOYS FROM... (8) ─────────────────────────────────────────────────────────
run_dating boys-from-penzance         811 "Boys from Penzance"  "$BOYS_VOICE" "cocky strutting bass groove, 100 BPM, pimp walk energy, no vocals"
run_dating boys-from-newlyn           812 "Boys from Newlyn"    "$BOYS_VOICE" "sea shanty accordion, salty and rough, maritime swagger, no vocals"
run_dating boys-from-mousehole        813 "Boys from Mousehole" "$BOYS_VOICE" "gentle acoustic guitar, soft and sweet, nice boy energy, no vocals"
run_dating boys-from-st-just          814 "Boys from St Just"   "$BOYS_VOICE" "moody post-punk bass, brooding and mysterious, Joy Division, no vocals"
run_dating boys-from-redruth          815 "Boys from Redruth"   "$BOYS_VOICE" "grime beat, 140 BPM, cocky energy, UK garage bass, no vocals"
run_dating boys-from-hayle            816 "Boys from Hayle"     "$BOYS_VOICE" "lazy surf rock guitar, laid-back and unbothered, no vocals"
run_dating boys-from-st-ives          817 "Boys from St Ives"   "$BOYS_VOICE" "smooth jazz sax, think they are classy, resort lobby energy, no vocals"
run_dating boys-from-camborne         818 "Boys from Camborne"  "$BOYS_VOICE" "heavy rock riff, tough guy energy, AC/DC swagger, no vocals"

# ── DATING IN... (8) ─────────────────────────────────────────────────────────
run_dating dating-in-penzance         821 "Dating in Penzance"  "$DATING_VOICE" "BBC nature documentary strings, David Attenborough underscore, observational, no vocals"
run_dating dating-in-newlyn           822 "Dating in Newlyn"    "$DATING_VOICE" "mysterious ambient piano, courtship ritual, gentle and curious, no vocals"
run_dating dating-in-mousehole        823 "Dating in Mousehole" "$DATING_VOICE" "whimsical music box, fairy tale romance, quaint and charming, no vocals"
run_dating dating-in-st-just          824 "Dating in St Just"   "$DATING_VOICE" "sparse desert western guitar, lonely and windswept, Ennio Morricone, no vocals"
run_dating dating-in-redruth          825 "Dating in Redruth"   "$DATING_VOICE" "reality TV dramatic strings, Love Island recoupling tension, no vocals"
run_dating dating-in-hayle            826 "Dating in Hayle"     "$DATING_VOICE" "cheap dating show theme, game show synths, deliberately tacky, no vocals"
run_dating dating-in-st-ives          827 "Dating in St Ives"   "$DATING_VOICE" "romantic string quartet, candlelit dinner, posh and aspirational, no vocals"
run_dating dating-in-camborne         828 "Dating in Camborne"  "$DATING_VOICE" "karaoke backing track energy, Friday night out, cheesy pop, no vocals"

echo ""
echo "=== ALL 24 CORNWALL DATING VIDEOS DONE ==="
