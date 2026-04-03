#!/usr/bin/env bash
# food_batch.sh
# For each food clip in input_videos/african food/ (excluding background/),
# generate one 60-second Nigerian Pidgin video and save to output/african-food/

set -euo pipefail

FOOD_DIR="/opt/vidcreate/input_videos/african food"
BG_DIR="/opt/vidcreate/input_videos/african food/background"
BASE_DIR="/opt/vidcreate"

echo "=== African Food Batch ==="
echo "Food dir: $FOOD_DIR"
echo "Background dir: $BG_DIR"
echo ""

# List food files (mp4/mov/avi directly in the food dir, not in subdirs)
shopt -s nullglob
food_files=("$FOOD_DIR"/*.mp4 "$FOOD_DIR"/*.MP4 "$FOOD_DIR"/*.mov "$FOOD_DIR"/*.MOV)

if [ ${#food_files[@]} -eq 0 ]; then
    echo "No food clips found in $FOOD_DIR"
    exit 1
fi

echo "Found ${#food_files[@]} food clips:"
for f in "${food_files[@]}"; do
    echo "  - $(basename "$f")"
done
echo ""

success=0
failed=0

for food_clip in "${food_files[@]}"; do
    name=$(basename "$food_clip")
    echo "=========================================="
    echo "Processing: $name"
    echo "=========================================="

    python3 /opt/vidcreate/vidcreate.py \
        --base-dir "$BASE_DIR" \
        --primary-clip "$food_clip" \
        --background-dir "$BG_DIR" \
        --town african-food \
        --mode nigerian-pidgin-food \
        --count-per-town 1 \
        --target-duration 60 \
        --render \
        && success=$((success + 1)) \
        || { echo "FAILED: $name"; failed=$((failed + 1)); }

    echo ""
done

echo "=========================================="
echo "Batch complete: $success succeeded, $failed failed"
echo "=========================================="
