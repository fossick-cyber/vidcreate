#!/usr/bin/env bash
# lagos_batch.sh
# For each video in input_videos/lagos/, generate one 90-second Lagos comedy
# video about that specific topic. Other lagos clips fill out the runtime.
# All outputs go to output/lagos/

set -euo pipefail

LAGOS_DIR="/opt/vidcreate/input_videos/lagos"
BASE_DIR="/opt/vidcreate"

echo "=== Lagos Comedy Batch ==="
echo "Lagos dir: $LAGOS_DIR"
echo ""

shopt -s nullglob
lagos_files=("$LAGOS_DIR"/*.mp4 "$LAGOS_DIR"/*.MP4 "$LAGOS_DIR"/*.mov "$LAGOS_DIR"/*.MOV)

if [ ${#lagos_files[@]} -eq 0 ]; then
    echo "No clips found in $LAGOS_DIR"
    exit 1
fi

echo "Found ${#lagos_files[@]} clips:"
for f in "${lagos_files[@]}"; do
    echo "  - $(basename "$f")"
done
echo ""

success=0
failed=0

for primary_clip in "${lagos_files[@]}"; do
    name=$(basename "$primary_clip")
    echo "=========================================="
    echo "Processing: $name"
    echo "=========================================="

    python3 /opt/vidcreate/vidcreate.py \
        --base-dir "$BASE_DIR" \
        --primary-clip "$primary_clip" \
        --background-dir "$LAGOS_DIR" \
        --town lagos \
        --mode lagos-comedy \
        --count-per-town 1 \
        --target-duration 90 \
        --audio-speed 1.2 \
        --render \
        && success=$((success + 1)) \
        || { echo "FAILED: $name"; failed=$((failed + 1)); }

    echo ""
done

echo "=========================================="
echo "Batch complete: $success succeeded, $failed failed"
echo "=========================================="
