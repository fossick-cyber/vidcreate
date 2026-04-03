#!/bin/bash
# Cat Music Test — 2 videos to verify the pipeline works
# Mode: cat-music | Music: fal.ai generated | Portrait 9:16
# NOTE: --primary-clip is required to activate background-dir mode,
# but cat-music mode uses only "stock" scenes so the primary clip never appears visually

CATS="input_videos/cats"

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
    --mode cat-music \
    --render \
    --music-only \
    --generate-music \
    --target-duration 30 \
    --primary-clip "$CATS/$primary" \
    --background-dir "$CATS" \
    --town-display "$display" \
    --town "$town" \
    --count-per-town 1 \
    --batch-size 1 \
  && echo "✓ Done: $title" \
  || echo "✗ FAILED: $title"
}

# Test 1: Sleepy cats (soft lofi)
run_video "Sleepy Cats" \
  "Fluffy_cat_sleeping_202603171857.mp4" \
  "Cats sleeping and napping — soft and cosy" \
  "cats-sleepy-test"

# Test 2: Cat heist (dramatic)
run_video "The Cat Heist" \
  "A_cat_heist_202603171908.mp4" \
  "Cat heist and crime compilation" \
  "cats-heist-test"

echo "========================================="
echo "Test complete!"
echo "========================================="
