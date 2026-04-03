#!/bin/bash
# Africa — "Africa vs Your Expectations" series — 10 x 3-4 minute landscape videos
# Mode: africa-expectations | TTS: OpenAI | Voice: fable | 16:9 landscape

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
    --mode africa-expectations \
    --render \
    --landscape \
    --target-duration 210 \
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
run_video "Egypt vs Your Expectations" \
  "Pyramid_sphinx_sunrise_nile_72bf036539.mp4" \
  "Egypt" \
  "egypt-expectations"

# 2. Morocco
run_video "Morocco vs Your Expectations" \
  "Chefchaouen_blue_city_staircases_fd1517c0a4.mp4" \
  "Morocco" \
  "morocco-expectations"

# 3. Algeria and Sudan
run_video "Algeria and Sudan vs Your Expectations" \
  "Meroe_pyramids_at_sunrise_bd3d43614c.mp4" \
  "Algeria and Sudan" \
  "algeria-sudan-expectations"

# 4. Ethiopia
run_video "Ethiopia vs Your Expectations" \
  "Ethiopia__beauty__surprise_danakil_depression_at_s_b6523bb38c.mp4" \
  "Ethiopia" \
  "ethiopia-expectations"

# 5. Nigeria
run_video "Nigeria vs Your Expectations" \
  "Nigeria__broll__lagos_third_mainland_bridge_aerial_93fceb6aa2.mp4" \
  "Nigeria" \
  "nigeria-expectations"

# 6. West Africa
run_video "West Africa vs Your Expectations" \
  "Ghana__beauty__surprise_kente_cloth_weavers_of_bon_99a3e167ad.mp4" \
  "West Africa" \
  "west-africa-expectations"

# 7. Kenya and Tanzania
run_video "Kenya and Tanzania vs Your Expectations" \
  "Kenya__beauty__surprise_hot_air_balloon_over_the_m_4f7ae0451c.mp4" \
  "Kenya and Tanzania" \
  "kenya-tanzania-expectations"

# 8. Uganda and Zanzibar
run_video "Uganda and Zanzibar vs Your Expectations" \
  "Gorilla_trekking_in_bwindi_forest_087a6316c1.mp4" \
  "Uganda and Zanzibar" \
  "uganda-zanzibar-expectations"

# 9. Congo Basin
run_video "The Congo vs Your Expectations" \
  "Nyiragongo_volcano_crater_at_night_8b4428dd57.mp4" \
  "Congo Basin" \
  "congo-expectations"

# 10. Angola and Mozambique
run_video "Angola and Mozambique vs Your Expectations" \
  "Mozambique__beauty__surprise_bazaruto_archipelago__ef85546033.mp4" \
  "Angola and Mozambique" \
  "angola-mozambique-expectations"

echo "========================================="
echo "All 10 Expectations videos complete!"
echo "========================================="
