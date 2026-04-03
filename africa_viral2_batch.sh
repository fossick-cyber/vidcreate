#!/bin/bash
# Africa Viral Series 2 — 10 x 3-4 minute landscape videos
# Mode: africa-viral | TTS: OpenAI | Voice: fable | 16:9 landscape
# Different topics from batch 1 — all unique incredible African things

BG="input_videos/africa by country"

run_video() {
  local title="$1"
  local primary="$2"
  local display="$3"
  local town="$4"
  echo "========================================="
  echo "Rendering: $title"
  echo "========================================="
  MSYS_NO_PATHCONV=1 docker run --rm \
    -v "C:/tom/code/vidcreate:/opt/vidcreate" \
    vidcreate:latest \
    --mode africa-viral \
    --render \
    --landscape \
    --target-duration 210 \
    --tts-provider openai \
    --tts-voice fable \
    --generate-music \
    --music-volume 0.08 \
    --primary-clip "$BG/$primary" \
    --background-dir "$BG" \
    --town-display "$display" \
    --town "$town" \
    --count-per-town 1 \
    --batch-size 1 \
  && echo "✓ Done: $title" \
  || echo "✗ FAILED: $title — continuing"
}

# 1. Lalibela — Churches Carved Entirely Underground
run_video "Ethiopia's Underground Churches" \
  "Churches_carved_from_rock_c6aecf717f.mp4" \
  "Lalibela, Ethiopia" \
  "lalibela-churches-viral2"

# 2. Kilimanjaro — You Can Walk to the Roof of Africa
run_video "Walking to the Roof of Africa" \
  "Kilimanjaro_summit_at_dawn_18d7f66da2.mp4" \
  "Kilimanjaro, Tanzania" \
  "kilimanjaro-viral2"

# 3. Gorilla Trekking in Bwindi
run_video "The Last Mountain Gorillas on Earth" \
  "Gorilla_trekking_in_bwindi_forest_087a6316c1.mp4" \
  "Bwindi Forest, Uganda" \
  "gorilla-trekking-viral2"

# 4. Ethiopian Coffee Ceremony
run_video "Coffee Was Invented Here" \
  "Ethiopian_coffee_ceremony_in_home_f688ce5205.mp4" \
  "Ethiopia" \
  "coffee-ceremony-viral2"

# 5. Cape Coast Castle — The Door of No Return
run_video "The Most Heartbreaking Door in the World" \
  "Cape_coast_castle_slave_fort_69b77c7633.mp4" \
  "Cape Coast, Ghana" \
  "cape-coast-castle-viral2"

# 6. Afar Salt Miners — The Hottest Job on Earth
run_video "The Hottest Job on Earth" \
  "Afar_salt_miners_cut_salt_6131c9d6b3.mp4" \
  "Afar Region, Ethiopia" \
  "afar-salt-miners-viral2"

# 7. Camel Caravans Crossing the Sahara
run_video "The Ancient Sahara Camel Caravans Still Run" \
  "Camel_caravan_trekking_dune_crest_594a1f92e4.mp4" \
  "The Sahara" \
  "sahara-caravans-viral2"

# 8. Congolese Soukous — Africa's Most Joyful Music
run_video "The Most Joyful Music You've Never Heard" \
  "Congolese_musicians_playing_soukous_e15049b956.mp4" \
  "Kinshasa, Congo" \
  "soukous-viral2"

# 9. Abu Simbel — Temples That Were Moved Entire
run_video "The Temples That Were Moved Entire" \
  "Abu_simbel_temple_facade_statues_d08e85f705.mp4" \
  "Abu Simbel, Egypt" \
  "abu-simbel-viral2"

# 10. Blue Nile Falls — Africa's Niagara
run_video "Africa's Most Spectacular Waterfall" \
  "Blue_nile_falls_thundering_gorge_b24e8e1246.mp4" \
  "Blue Nile Falls, Ethiopia" \
  "blue-nile-falls-viral2"

echo "========================================="
echo "All 10 viral series 2 videos complete!"
echo "========================================="
