#!/bin/bash
# Africa by Country — 9 x 3-5 minute landscape vlogger videos
# Mode: africa-vlogger | TTS: OpenAI gpt-4o-tts | Voice: fable | 16:9 landscape
# Nigeria already rendered separately — excluded here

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
    --mode africa-vlogger \
    --render \
    --landscape \
    --target-duration 300 \
    --tts-provider openai \
    --tts-voice fable \
    --generate-music \
    --music-volume 0.12 \
    --primary-clip "$BG/$primary" \
    --background-dir "$BG" \
    --town-display "$display" \
    --town "$town" \
    --count-per-town 1 \
    --batch-size 1 \
  && echo "✓ Done: $title" \
  || echo "✗ FAILED: $title — continuing to next video"
}

# 1. Egypt
run_video "Egypt — Land of Pharaohs" \
  "Pyramid_sphinx_sunrise_nile_72bf036539.mp4" \
  "Egypt" \
  "egypt-vlogger"

# 2. Morocco
run_video "Morocco — Kingdom of Wonders" \
  "Chefchaouen_blue_city_staircases_fd1517c0a4.mp4" \
  "Morocco" \
  "morocco-vlogger"

# 3. Algeria and Sudan
run_video "Algeria and Sudan — Hidden Kingdoms" \
  "Meroe_pyramids_at_sunrise_bd3d43614c.mp4" \
  "Algeria and Sudan" \
  "algeria-sudan-vlogger"

# 4. Ethiopia
run_video "Ethiopia — Land of Origins" \
  "Ethiopia__beauty__surprise_danakil_depression_at_s_b6523bb38c.mp4" \
  "Ethiopia" \
  "ethiopia-vlogger"

# 5. West Africa (Ghana + Cameroon)
run_video "West Africa — Gold Coast to Gulf of Guinea" \
  "Ghana__beauty__surprise_kente_cloth_weavers_of_bon_99a3e167ad.mp4" \
  "West Africa" \
  "west-africa-vlogger"

# 6. Kenya and Tanzania
run_video "Kenya and Tanzania — Safari Heartland" \
  "Kenya__beauty__surprise_hot_air_balloon_over_the_m_4f7ae0451c.mp4" \
  "Kenya and Tanzania" \
  "kenya-tanzania-vlogger"

# 7. Uganda and Zanzibar
run_video "Uganda and Zanzibar — Gorillas, Islands and Lakes" \
  "Gorilla_trekking_in_bwindi_forest_087a6316c1.mp4" \
  "Uganda and Zanzibar" \
  "uganda-zanzibar-vlogger"

# 8. Congo Basin
run_video "Congo Basin — Heart of Africa" \
  "Nyiragongo_volcano_crater_at_night_8b4428dd57.mp4" \
  "Congo Basin" \
  "congo-vlogger"

# 9. Angola and Mozambique
run_video "Angola and Mozambique — Southern Africa Revealed" \
  "Mozambique__beauty__surprise_bazaruto_archipelago__ef85546033.mp4" \
  "Angola and Mozambique" \
  "angola-mozambique-vlogger"

echo "========================================="
echo "All 9 videos complete!"
echo "========================================="
