#!/usr/bin/env bash
# cornish_towns_batch.sh
# Generates 8 topic videos per Cornish town, all primary-clip footage only.
# Output: output/cornish-towns-jokes/

set -euo pipefail

BASE_DIR="/opt/vidcreate"
INPUT="/opt/vidcreate/input_videos"

declare -A TOWN_FILES
TOWN_FILES["Pendeen"]="pendeen.mp4"
TOWN_FILES["St Erth"]="st erth drive.mp4"
TOWN_FILES["Penzance"]="Penzance.mp4"
TOWN_FILES["Redruth"]="Redruth.mp4"
TOWN_FILES["St Just"]="St Just in Penwith.mp4"

TOPICS=(
    "Girls from"
    "Lads from"
    "Baby Mums from"
    "Baby Dads from"
    "Teenagers from"
    "The Local Pub in"
    "Taxi Drivers of"
    "The Facebook Groups of"
)

success=0
failed=0

for town in "Pendeen" "St Erth" "Penzance" "Redruth" "St Just"; do
    clip="$INPUT/${TOWN_FILES[$town]}"
    for topic_prefix in "${TOPICS[@]}"; do
        full_topic="$topic_prefix $town"
        echo "=========================================="
        echo "Generating: $full_topic"
        echo "=========================================="

        python3 "$BASE_DIR/vidcreate.py" \
            --base-dir "$BASE_DIR" \
            --primary-clip "$clip" \
            --primary-clip-max-offset 90 \
            --town cornish-towns-jokes \
            --town-display "$full_topic" \
            --mode cornish-towns-jokes \
            --count-per-town 1 \
            --target-duration 120 \
            --render \
            && success=$((success + 1)) \
            || { echo "FAILED: $full_topic"; failed=$((failed + 1)); }

        echo ""
    done
done

echo "=========================================="
echo "Batch complete: $success succeeded, $failed failed"
echo "=========================================="
