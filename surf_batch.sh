#!/usr/bin/env bash
# surf_batch.sh
# For each video in input_videos/surfing/, generate one 90-second Cornish surf
# comedy video about that specific clip's topic.
# Other surfing clips fill out the runtime as filler.
# All outputs go to output/surfing/

set -euo pipefail

SURF_DIR="/opt/vidcreate/input_videos/surfing"
BASE_DIR="/opt/vidcreate"

echo "=== Cornish Surf Comedy Batch ==="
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
        --town surfing \
        --mode cornish-surf-comedy \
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
