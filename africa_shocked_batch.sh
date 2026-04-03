#!/bin/bash
# Africa — "Things That Shocked Me" series — 9 x 4-5 minute landscape videos
# Mode: africa-shocked | TTS: OpenAI | Voice: fable | 16:9 landscape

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
    --mode africa-shocked \
    --render \
    --landscape \
    --target-duration 270 \
    --tts-provider openai \
    --tts-voice fable \
    --generate-music \
    --music-volume 0.10 \
    --primary-clip "$BG/$primary" \
    --background-dir "$BG" \
    --town-display "$display" \
    --town "$town" \
    --count-per-town 1 \
    --batch-size 1 \
  && echo "✓ Done: $title" \
  || echo "✗ FAILED: $title — continuing"
}

# 1. Egypt
run_video "Things That Shocked Me About Egypt" \
  "Pyramid_sphinx_sunrise_nile_72bf036539.mp4" \
  "Egypt" \
  "egypt-shocked"

# 2. Morocco
run_video "Things That Shocked Me About Morocco" \
  "Chefchaouen_blue_city_staircases_fd1517c0a4.mp4" \
  "Morocco" \
  "morocco-shocked"

# 3. Algeria and Sudan
run_video "Things That Shocked Me About Algeria and Sudan" \
  "Meroe_pyramids_at_sunrise_bd3d43614c.mp4" \
  "Algeria and Sudan" \
  "algeria-sudan-shocked"

# 4. Ethiopia
run_video "Things That Shocked Me About Ethiopia" \
  "Ethiopia__beauty__surprise_danakil_depression_at_s_b6523bb38c.mp4" \
  "Ethiopia" \
  "ethiopia-shocked"

# 5. Nigeria
run_video "Things That Shocked Me About Nigeria" \
  "Nigeria__broll__lagos_third_mainland_bridge_aerial_93fceb6aa2.mp4" \
  "Nigeria" \
  "nigeria-shocked"

# 6. West Africa
run_video "Things That Shocked Me About West Africa" \
  "Ghana__beauty__surprise_kente_cloth_weavers_of_bon_99a3e167ad.mp4" \
  "West Africa" \
  "west-africa-shocked"

# 7. Kenya and Tanzania
run_video "Things That Shocked Me About Kenya and Tanzania" \
  "Kenya__beauty__surprise_hot_air_balloon_over_the_m_4f7ae0451c.mp4" \
  "Kenya and Tanzania" \
  "kenya-tanzania-shocked"

# 8. Uganda and Zanzibar
run_video "Things That Shocked Me About Uganda and Zanzibar" \
  "Gorilla_trekking_in_bwindi_forest_087a6316c1.mp4" \
  "Uganda and Zanzibar" \
  "uganda-zanzibar-shocked"

# 9. Congo Basin
run_video "Things That Shocked Me About the Congo" \
  "Nyiragongo_volcano_crater_at_night_8b4428dd57.mp4" \
  "Congo Basin" \
  "congo-shocked"

# 10. Angola and Mozambique
run_video "Things That Shocked Me About Angola and Mozambique" \
  "Mozambique__beauty__surprise_bazaruto_archipelago__ef85546033.mp4" \
  "Angola and Mozambique" \
  "angola-mozambique-shocked"

echo "========================================="
echo "All 10 Shocked videos complete!"
echo "========================================="
