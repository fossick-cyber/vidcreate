#!/bin/bash
# Cat landscape batch 5 — one video per breed, clips used once, no repeats
# Output: output/by breed - no repeats/
# target-duration = clip count x 8s per breed

set -e

mkdir -p logs
exec > >(tee -a logs/cat_landscape_batch5.log) 2>&1

echo "========================================"
echo " CAT LANDSCAPE BATCH 5 — by breed, no repeats"
echo "========================================"

OUTPUT_DIR="/opt/vidcreate/output/by breed - no repeats"

# Bengal — 41 clips, 328s
echo "[1/11] Bengal"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 328 \
  --town cats-landscape \
  --town-display "Bengal cats: the wild leopard ancestry hiding in your living room" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Bengal_cat_leaping_202603200607.mp4" \
  --clip-max-duration 8 \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --output-dir "$OUTPUT_DIR" \
  --render

# Siamese — 38 clips, 304s
echo "[2/11] Siamese"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 304 \
  --town cats-landscape \
  --town-display "The Siamese cat: ancient royal breed of Thailand and the loudest cat alive" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Siamese_cat_demanding_202603200609.mp4" \
  --clip-max-duration 8 \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --output-dir "$OUTPUT_DIR" \
  --render

# Persian — 35 clips, 280s
echo "[3/11] Persian"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 280 \
  --town cats-landscape \
  --town-display "The Persian cat: the oldest and most pampered breed in history" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Persian_cat_in_202603200552.mp4" \
  --clip-max-duration 8 \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --output-dir "$OUTPUT_DIR" \
  --render

# Ragdoll — 33 clips, 264s
echo "[4/11] Ragdoll"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 264 \
  --town cats-landscape \
  --town-display "The Ragdoll cat: the breed that goes completely limp and why" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Ragdoll_cat_flopped_202603200555.mp4" \
  --clip-max-duration 8 \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --output-dir "$OUTPUT_DIR" \
  --render

# Sphynx — 30 clips, 240s
echo "[5/11] Sphynx"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 240 \
  --town cats-landscape \
  --town-display "The Sphynx cat: the alien you can legally own and why people are obsessed" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Sphynx_cat_wearing_202603200552.mp4" \
  --clip-max-duration 8 \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --output-dir "$OUTPUT_DIR" \
  --render

# Burmese — 29 clips, 232s
echo "[6/11] Burmese"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 232 \
  --town cats-landscape \
  --town-display "The Burmese cat: the breed that comforts you when you are sad" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Burmese_cat_comforting_202603200553.mp4" \
  --clip-max-duration 8 \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --output-dir "$OUTPUT_DIR" \
  --render

# Birman — 29 clips, 232s
echo "[7/11] Birman"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 232 \
  --town cats-landscape \
  --town-display "The Birman: the sacred temple cat of Burma and its impossible origin legend" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Birman_cat_gazing_202603200603.mp4" \
  --clip-max-duration 8 \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --output-dir "$OUTPUT_DIR" \
  --render

# Abyssinian — 26 clips, 208s
echo "[8/11] Abyssinian"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 208 \
  --town cats-landscape \
  --town-display "The Abyssinian: the closest thing to owning a wild cat" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Abyssinian_cat_sprinting_202603200552.mp4" \
  --clip-max-duration 8 \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --output-dir "$OUTPUT_DIR" \
  --render

# Russian Blue — 14 clips, 112s
echo "[9/11] Russian Blue"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 112 \
  --town cats-landscape \
  --town-display "The Russian Blue: the cat that picks one human and ignores everyone else" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Russian_Blue_cat_202603200552.mp4" \
  --clip-max-duration 8 \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --output-dir "$OUTPUT_DIR" \
  --render

# Tonkinese — 13 clips, 104s
echo "[10/11] Tonkinese"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 104 \
  --town cats-landscape \
  --town-display "The Tonkinese: what happens when you cross a Siamese with a Burmese" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Tonkinese_cat_greeting_202603200559.mp4" \
  --clip-max-duration 8 \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --output-dir "$OUTPUT_DIR" \
  --render

# Norwegian Forest Cat — 12 clips, 96s
echo "[11/11] Norwegian Forest Cat"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 96 \
  --town cats-landscape \
  --town-display "The Norwegian Forest Cat: the Viking companion that survived actual winters" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Norwegian_Forest_Cat_202603200552.mp4" \
  --clip-max-duration 8 \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --output-dir "$OUTPUT_DIR" \
  --render

echo ""
echo "========================================"
echo " BATCH 5 COMPLETE — all 11 breed videos done"
echo "========================================"
