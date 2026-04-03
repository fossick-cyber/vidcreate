#!/bin/bash
# Africa Documentary Series — 4 x 12-minute landscape videos
# Mode: africa-documentary | TTS: OpenAI | Voice: fable | 16:9 landscape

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
    --mode africa-documentary \
    --render \
    --landscape \
    --target-duration 720 \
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
    --keep-parts \
  && echo "✓ Done: $title" \
  || echo "✗ FAILED: $title — continuing"
}

# 1. Africa Wildlife — The Real Safari
run_video "Africa Wildlife — The Real Safari" \
  "Gorilla_trekking_in_bwindi_forest_087a6316c1.mp4" \
  "Africa Wildlife" \
  "africa-wildlife-documentary"

# 2. North Africa — One Continent, Four Worlds
run_video "North Africa — One Continent, Four Worlds" \
  "Pyramid_sphinx_sunrise_nile_72bf036539.mp4" \
  "North Africa" \
  "north-africa-documentary"

# 3. East Africa — From Crater to Coast
run_video "East Africa — From Crater to Coast" \
  "Kenya__beauty__surprise_hot_air_balloon_over_the_m_4f7ae0451c.mp4" \
  "East Africa" \
  "east-africa-documentary"

# 4. Central and West Africa — The Wild Heart
run_video "Central and West Africa — The Wild Heart" \
  "Nyiragongo_volcano_crater_at_night_8b4428dd57.mp4" \
  "Central and West Africa" \
  "central-west-africa-documentary"

echo "========================================="
echo "All 4 documentary videos complete!"
echo "========================================="
