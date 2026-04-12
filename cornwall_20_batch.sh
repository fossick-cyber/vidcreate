#!/bin/bash
# Cornwall Comedy — 20 cheeky Cornish videos, 2 mins each
# Mode: penzance-rude with custom no-swearing risque voice
# Each video gets a different music style
# Output: output/cornwall/
#
# Usage:
#   bash cornwall_20_batch.sh > logs/cornwall_20_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"

CHEEKY_VOICE="Warm, cheeky Cornish narrator — flirty, suggestive, and absolutely riddled with double entendres. Everything in Cornwall sounds a bit naughty when you say it right — the narrow lanes, the tight gaps, getting wet, going down to the beach, the cream on top. The narrator knows exactly what they are doing. Never swears — not even mild words — but the innuendo is constant and deliberate. Sounds like a Cornish local who flirts with everyone and everything including the scenery. Pacing: playful and knowing, slow on the suggestive bits, quick when excited."

mkdir -p "$BASE/output/cornwall"
mkdir -p "$BASE/logs"

run_cornwall_video() {
  local SLUG="$1"
  local SEED="$2"
  local DISPLAY="$3"
  local MUSIC="$4"

  echo ""
  echo "=========================================="
  echo "  [$SLUG] — $DISPLAY"
  echo "=========================================="

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -e "TOWN_DISPLAY=$DISPLAY" \
    -e "VOICE_DIR=$CHEEKY_VOICE" \
    -e "MUSIC_PROMPT=$MUSIC" \
    -v "$BASE:/opt/vidcreate" \
    vidcreate:latest \
    -c "python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $SLUG \
      --town-display \"\$TOWN_DISPLAY\" \
      --mode penzance-rude \
      --count-per-town 1 \
      --target-duration 120 \
      --audio-speed 1.0 \
      --generate-music \
      --music-volume 0.08 \
      --seed $SEED \
      --clip-max-duration 8 \
      --audio-instructions \"\$VOICE_DIR\" \
      --music-prompt \"\$MUSIC_PROMPT\" \
      --output-dir /opt/vidcreate/output/cornwall \
      --render"
}

# ── DRIVING ───────────────────────────────────────────────────────────────────
run_cornwall_video  cornwall-roundabouts-explained   601  "Every Cornish Roundabout Is A Near Death Experience"  "laid-back indie rock, warm guitar, easy rhythm, British vibes, no vocals"
run_cornwall_video  cornwall-a30-slowest-road        602  "The A30: Britain's Slowest Motorway"                 "chill lo-fi beats, mellow bass, relaxed driving music, no vocals"
run_cornwall_video  cornwall-roads-drunk-horse        603  "Cornish Roads Were Designed By A Drunk Horse"         "quirky jazz guitar, playful rhythm, light and bouncy, no vocals"

# ── PENZANCE & TOWNS ─────────────────────────────────────────────────────────
run_cornwall_video  penzance-in-the-rain             604  "Penzance In The Rain (So Just Penzance)"             "melancholy acoustic guitar, gentle rain vibes, warm and wistful, no vocals"
run_cornwall_video  penzance-mcdonalds-review        605  "The Most Remote McDonalds In England"                "funky bass groove, 100 BPM, slightly silly, warm, no vocals"
run_cornwall_video  redruth-best-kept-secret         606  "Redruth: Cornwall's Best Kept Secret (For A Reason)" "dry minimal piano, sparse and deadpan, gentle percussion, no vocals"
run_cornwall_video  camborne-vs-redruth              607  "Camborne vs Redruth: A Feud Nobody Asked About"      "dramatic orchestral strings, mock-epic, building tension, no vocals"

# ── NEWLYN & HARBOUR ─────────────────────────────────────────────────────────
run_cornwall_video  newlyn-fish-personality           608  "Newlyn: Where Fish Is A Personality Trait"           "sea shanty instrumental, warm accordion, gentle sway, no vocals"
run_cornwall_video  newlyn-through-the-gaps           609  "Coming Through The Gaps"                             "cinematic ambient, oceanic pads, slow build, atmospheric, no vocals"
run_cornwall_video  gig-rowers-crossfit               610  "Gig Rowers: Cornwall's Answer To CrossFit"           "energetic drum pattern, motivational workout beat, 120 BPM, no vocals"

# ── COAST & NATURE ───────────────────────────────────────────────────────────
run_cornwall_video  cornish-coast-path-regret         611  "The Coast Path: Beautiful Views, Broken Ankles"      "warm folk guitar, gentle fingerpicking, walking pace, no vocals"
run_cornwall_video  cornwall-drone-shots-lie          612  "Cornwall Looks Amazing From A Drone (Don't Zoom In)" "ethereal synth pads, cinematic drone shot music, soaring, no vocals"
run_cornwall_video  swimming-cornwall-hypothermia     613  "Swimming In Cornwall: It's Not Refreshing, It's Hypothermia"  "tense thriller underscore, cold and ominous, building dread, no vocals"
run_cornwall_video  sennen-beach-instagram-reality    614  "Sennen Beach: Instagram vs Reality"                  "upbeat tropical house, 110 BPM, summer holiday vibes, no vocals"

# ── CULTURE & CHAOS ──────────────────────────────────────────────────────────
run_cornwall_video  mazey-day-go-mental               615  "Mazey Day: Cornwall's Annual Excuse To Go Mental"    "carnival brass band, festive and chaotic, New Orleans energy, no vocals"
run_cornwall_video  cornish-buses-adventure            616  "Cornish Buses: They'll Get There When They Get There" "slow reggae groove, unhurried island time, warm bass, no vocals"
run_cornwall_video  lidl-penzance-dreams-die          617  "Lidl Penzance: Where Dreams Come To Die"             "elevator muzak, deliberately bland, soulless soft jazz, no vocals"
run_cornwall_video  mousehole-spell-pronounce-park    618  "Mousehole: Spell It, Pronounce It, Find Parking"     "cute ukulele, charming and quirky, village fete vibes, no vocals"
run_cornwall_video  cycling-cornwall-puppy            619  "Cycling In Cornwall With A Puppy (As You Do)"        "happy acoustic pop, bouncy and warm, feel-good rhythm, no vocals"
run_cornwall_video  cornwall-sunsets-apologising      620  "Cornwall Sunsets: Nature's Way Of Apologising For The Weather"  "warm ambient guitar, golden hour vibes, beautiful and spacious, no vocals"

echo ""
echo "=== ALL 20 CORNWALL VIDEOS DONE ==="
