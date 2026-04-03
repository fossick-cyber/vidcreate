#!/bin/bash
# Africa Viral Series — 10 x 3-4 minute landscape videos
# Mode: africa-viral | TTS: OpenAI | Voice: fable | 16:9 landscape
# Each video focuses on ONE specific incredible African topic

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

# 1. The Hyena Man of Harar
run_video "The Hyena Man of Harar" \
  "Hyena_man_feeding_hyenas_harar_f028336830.mp4" \
  "Harar, Ethiopia" \
  "hyena-man-viral"

# 2. Ghana's Fantasy Coffins
run_video "Ghana's Fantasy Coffins" \
  "Ghana_fantasy_coffin_workshop_47c05ddab9.mp4" \
  "Ghana" \
  "fantasy-coffins-viral"

# 3. The Congo's Fashion Rebels (Sapeurs)
run_video "The Congo's Fashion Rebels" \
  "Dr_congo__culture__funny_congolese_sapeurs_paradin_2c0f74fc21.mp4" \
  "Congo" \
  "sapeurs-viral"

# 4. Sudan's Secret Pyramids
run_video "Sudan's Secret Pyramids" \
  "Meroe_pyramids_at_sunrise_bd3d43614c.mp4" \
  "Sudan" \
  "meroe-pyramids-viral"

# 5. The World's Hottest Place (Danakil Depression)
run_video "The World's Hottest Inhabited Place" \
  "Ethiopia__beauty__surprise_danakil_depression_at_s_b6523bb38c.mp4" \
  "Danakil Depression, Ethiopia" \
  "danakil-viral"

# 6. You Can Hike Into An Active Lava Lake (Nyiragongo)
run_video "You Can Hike Into An Active Lava Lake" \
  "Nyiragongo_volcano_crater_at_night_8b4428dd57.mp4" \
  "Nyiragongo Volcano, Congo" \
  "nyiragongo-viral"

# 7. Why Is This City Painted Blue? (Chefchaouen)
run_video "Why Is This Entire City Painted Blue?" \
  "Chefchaouen_blue_city_staircases_fd1517c0a4.mp4" \
  "Chefchaouen, Morocco" \
  "chefchaouen-viral"

# 8. Hot Air Balloons Over the Masai Mara
run_video "Hot Air Balloons Over the Masai Mara" \
  "Kenya__beauty__surprise_hot_air_balloon_over_the_m_4f7ae0451c.mp4" \
  "Masai Mara, Kenya" \
  "masai-mara-balloon-viral"

# 9. Africa's Most Beautiful Unknown Island (Bazaruto)
run_video "Africa's Most Beautiful Unknown Island" \
  "Mozambique__beauty__surprise_bazaruto_archipelago__ef85546033.mp4" \
  "Bazaruto Archipelago, Mozambique" \
  "bazaruto-viral"

# 10. The Kente Weavers of Ghana
run_video "The Kente Weavers of Ghana" \
  "Ghana__beauty__surprise_kente_cloth_weavers_of_bon_99a3e167ad.mp4" \
  "Ghana" \
  "kente-weavers-viral"

echo "========================================="
echo "All 10 viral videos complete!"
echo "========================================="
