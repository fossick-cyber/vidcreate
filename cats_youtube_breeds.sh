#!/usr/bin/env bash
# cats_youtube_breeds.sh
# Long-form cat breed guide videos — one per breed, using relevant landscape clips.
# Uses cat-breed-guide mode, landscape 16:9, 8-12 minutes each.
#
# Usage on Windows:
#   MSYS_NO_PATHCONV=1 docker run --rm --entrypoint bash \
#     -v "C:/tom/code/vidcreate:/opt/vidcreate" \
#     vidcreate:latest \
#     -c "sed -i 's/\r//' /opt/vidcreate/cats_youtube_breeds.sh && bash /opt/vidcreate/cats_youtube_breeds.sh"

BASE="${BASE:-/opt/vidcreate}"
OUTPUT="$BASE/output/cats youtube"
SCRIPT="$BASE/vidcreate.py"

mkdir -p "$OUTPUT"

breed() {
    local breed_name="$1"
    local filter="$2"
    echo ""
    echo "=== [BREED GUIDE] $breed_name ==="
    python3 "$SCRIPT" \
        --mode cat-breed-guide \
        --town "cats landscape" \
        --town-display "$breed_name" \
        --clip-filter "$filter" \
        --landscape \
        --target-duration 540 \
        --render \
        --output-dir "$OUTPUT" \
        --music-volume 0.1 \
        --clip-audio-volume 0.15 \
        --tts-voice shimmer \
        --audio-speed 1.1
}

# ── BREED GUIDES — filtered to relevant footage ───────────────────────────────
breed "Bengal Cat" "Bengal"
breed "Siamese Cat" "Siamese,seal_point"
breed "Persian Cat" "Persian"
breed "Norwegian Forest Cat" "Norwegian"
breed "Siberian Cat" "Siberian"
breed "Scottish Fold" "Scottish"
breed "Sphynx Cat" "Sphynx"
breed "Russian Blue Cat" "Russian"
breed "Abyssinian Cat" "Abyssinian"
breed "Burmese Cat" "Burmese"
breed "Ragdoll Cat" "Ragdoll"
breed "Savannah Cat" "Savannah"
breed "Somali Cat" "Somali"
breed "Birman Cat" "Birman"
breed "Tonkinese Cat" "Tonkinese"
breed "Balinese Cat" "Balinese"
breed "Chartreux Cat" "Chartreux"
breed "Manx Cat" "Manx"
breed "Ocicat" "Ocicat"
breed "Havana Brown Cat" "Havana"

echo ""
echo "All done. Videos in: $OUTPUT"
