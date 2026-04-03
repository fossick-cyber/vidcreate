#!/usr/bin/env bash
# surf_batch_rude.sh
# Rude/cheeky version of surf batch — one crude comedy video per surfing clip.
# All outputs go to output/surfing-rude/

set -euo pipefail

SURF_DIR="/opt/vidcreate/input_videos/surfing"
BASE_DIR="/opt/vidcreate"

echo "=== Surf Rude Batch ==="
echo "Surf dir: $SURF_DIR"
echo ""

shopt -s nullglob
surf_files=("$SURF_DIR"/*.mp4 "$SURF_DIR"/*.MP4 "$SURF_DIR"/*.mov "$SURF_DIR"/*.MOV)

if [ ${#surf_files[@]} -eq 0 ]; then
    echo "No clips found in $SURF_DIR"
    exit 1
fi

echo "Found ${#surf_files[@]} clips:"
for f in "${surf_files[@]}"; do
    echo "  - $(basename "$f")"
done
echo ""

success=0
failed=0

for primary_clip in "${surf_files[@]}"; do
    name=$(basename "$primary_clip")
    echo "=========================================="
    echo "Processing: $name"
    echo "=========================================="

    python3 /opt/vidcreate/vidcreate.py \
        --base-dir "$BASE_DIR" \
        --primary-clip "$primary_clip" \
        --background-dir "$SURF_DIR" \
        --town surfing-rude \
        --mode surf-rude \
        --count-per-town 1 \
        --target-duration 90 \
        --render \
        && success=$((success + 1)) \
        || { echo "FAILED: $name"; failed=$((failed + 1)); }

    echo ""
done

echo "=========================================="
echo "Batch complete: $success succeeded, $failed failed"
echo "=========================================="
