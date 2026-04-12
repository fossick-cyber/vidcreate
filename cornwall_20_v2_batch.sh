#!/bin/bash
# Cornwall Comedy V2 — 20 cheeky Cornish videos, better music
# Each video runs with its own explicit music prompt via env var
# Output: output/cornwall v2/
#
# Usage:
#   bash cornwall_20_v2_batch.sh > logs/cornwall_20_v2_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"

CHEEKY_VOICE="Warm, cheeky Cornish narrator — flirty, suggestive, and absolutely riddled with double entendres. Everything in Cornwall sounds a bit naughty when you say it right — the narrow lanes, the tight gaps, getting wet, going down to the beach, the cream on top. The narrator knows exactly what they are doing. Never swears — not even mild words — but the innuendo is constant and deliberate. Sounds like a Cornish local who flirts with everyone and everything including the scenery. Pacing: playful and knowing, slow on the suggestive bits, quick when excited."

mkdir -p "$BASE/output/cornwall v2"
mkdir -p "$BASE/logs"

run_cv() {
  local SLUG="$1"
  local SEED="$2"
  local DISPLAY="$3"
  local MUSIC="$4"

  echo ""
  echo "=========================================="
  echo "  [$SLUG] — $DISPLAY"
  echo "  music: $MUSIC"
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
      --music-volume 0.07 \
      --seed $SEED \
      --clip-max-duration 8 \
      --audio-instructions \"\$VOICE_DIR\" \
      --music-prompt \"\$MUSIC_PROMPT\" \
      --output-dir /opt/vidcreate/output/cornwall\ v2 \
      --render"
}

# Each video gets a genuinely different genre of music

run_cv cornwall-roundabouts-explained   601 "Every Cornish Roundabout Is A Near Death Experience" \
  "80s synthwave driving music, retro neon bass, pulsing arpeggios, 110 BPM, no vocals"

run_cv cornwall-a30-slowest-road        602 "The A30: Britain's Slowest Motorway" \
  "slow country blues slide guitar, lazy dusty road feel, harmonica, 70 BPM, no vocals"

run_cv cornwall-roads-drunk-horse       603 "Cornish Roads Were Designed By A Drunk Horse" \
  "frantic gypsy jazz, fast acoustic guitar, Django Reinhardt energy, 160 BPM, no vocals"

run_cv penzance-in-the-rain             604 "Penzance In The Rain (So Just Penzance)" \
  "soft piano with rain sounds, Bill Evans style jazz piano, melancholy and beautiful, no vocals"

run_cv penzance-mcdonalds-review        605 "The Most Remote McDonalds In England" \
  "cheap corporate hold music, deliberately terrible elevator jazz, cheesy sax, no vocals"

run_cv redruth-best-kept-secret         606 "Redruth: Cornwall's Best Kept Secret (For A Reason)" \
  "lo-fi hip hop beat, vinyl crackle, dusty sampled piano, chill and understated, no vocals"

run_cv camborne-vs-redruth              607 "Camborne vs Redruth: A Feud Nobody Asked About" \
  "epic movie trailer percussion, huge timpani hits, dramatic strings, Hans Zimmer, no vocals"

run_cv newlyn-fish-personality           608 "Newlyn: Where Fish Is A Personality Trait" \
  "traditional Celtic instrumental, tin whistle and bodhran, 100 BPM, warm and maritime, no vocals"

run_cv newlyn-through-the-gaps           609 "Coming Through The Gaps" \
  "deep ambient ocean sounds with subtle bass, atmospheric and vast, cinematic, no vocals"

run_cv gig-rowers-crossfit               610 "Gig Rowers: Cornwall's Answer To CrossFit" \
  "aggressive workout EDM, 140 BPM, heavy bass drop, gym motivation energy, no vocals"

run_cv cornish-coast-path-regret         611 "The Coast Path: Beautiful Views, Broken Ankles" \
  "gentle fingerpicked folk guitar, Nick Drake style, intimate and warm, no vocals"

run_cv cornwall-drone-shots-lie          612 "Cornwall Looks Amazing From A Drone (Don't Zoom In)" \
  "soaring post-rock, Sigur Ros style, big reverb guitars, crescendo build, no vocals"

run_cv swimming-cornwall-hypothermia     613 "Swimming In Cornwall: It's Not Refreshing, It's Hypothermia" \
  "Jaws theme style suspense, creeping cello, ominous two-note bass, building dread, no vocals"

run_cv sennen-beach-instagram-reality    614 "Sennen Beach: Instagram vs Reality" \
  "tropical reggaeton, 95 BPM, summery and fake-perfect, holiday advert energy, no vocals"

run_cv mazey-day-go-mental               615 "Mazey Day: Cornwall's Annual Excuse To Go Mental" \
  "New Orleans brass band second line, tuba and trumpet, party chaos, 130 BPM, no vocals"

run_cv cornish-buses-adventure           616 "Cornish Buses: They'll Get There When They Get There" \
  "lazy reggae dub, deep echo bass, half-speed drums, maximum chill, no vocals"

run_cv lidl-penzance-dreams-die          617 "Lidl Penzance: Where Dreams Come To Die" \
  "depressing supermarket muzak, painfully bland smooth jazz, deliberately awful, no vocals"

run_cv mousehole-spell-pronounce-park    618 "Mousehole: Spell It, Pronounce It, Find Parking" \
  "whimsical music box melody, charming and quaint, village fete, toy piano, no vocals"

run_cv cycling-cornwall-puppy            619 "Cycling In Cornwall With A Puppy (As You Do)" \
  "bouncy Wes Anderson style acoustic, quirky plucked strings, playful xylophone, no vocals"

run_cv cornwall-sunsets-apologising      620 "Cornwall Sunsets: Nature's Way Of Apologising For The Weather" \
  "warm Balearic sunset chill, deep house pads, golden hour synths, 100 BPM, no vocals"

echo ""
echo "=== ALL 20 CORNWALL V2 VIDEOS DONE ==="
