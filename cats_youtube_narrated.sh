#!/usr/bin/env bash
# cats_youtube_narrated.sh
# Long-form narrated YouTube cat documentary and comedy videos using cats landscape footage.
# Uses cat-documentary and cat-comedy modes, landscape 16:9, 5-8 minutes each.
#
# Usage on Windows:
#   MSYS_NO_PATHCONV=1 docker run --rm --entrypoint bash \
#     -v "C:/tom/code/vidcreate:/opt/vidcreate" \
#     vidcreate:latest \
#     -c "sed -i 's/\r//' /opt/vidcreate/cats_youtube_narrated.sh && bash /opt/vidcreate/cats_youtube_narrated.sh"

BASE="${BASE:-/opt/vidcreate}"
OUTPUT="$BASE/output/cats youtube"
SCRIPT="$BASE/vidcreate.py"

mkdir -p "$OUTPUT"

doc() {
    local topic="$1"
    local filter="${2:-}"
    echo ""
    echo "=== [DOCUMENTARY] $topic ==="
    local args=(
        --mode cat-documentary
        --town "cats landscape"
        --town-display "$topic"
        --landscape
        --target-duration 420
        --render
        --output-dir "$OUTPUT"
        --music-volume 0.12
        --clip-audio-volume 0.15
        --tts-voice shimmer
        --audio-speed 1.1
    )
    if [ -n "$filter" ]; then
        args+=(--clip-filter "$filter")
    fi
    python3 "$SCRIPT" "${args[@]}"
}

comedy() {
    local topic="$1"
    local filter="${2:-}"
    echo ""
    echo "=== [COMEDY] $topic ==="
    local args=(
        --mode cat-comedy
        --town "cats landscape"
        --town-display "$topic"
        --landscape
        --target-duration 360
        --render
        --output-dir "$OUTPUT"
        --music-volume 0.12
        --clip-audio-volume 0.15
        --tts-voice ballad
        --audio-speed 1.15
    )
    if [ -n "$filter" ]; then
        args+=(--clip-filter "$filter")
    fi
    python3 "$SCRIPT" "${args[@]}"
}

# ── DOCUMENTARY STYLE ────────────────────────────────────────────────────────
doc "Why Cats Are the World's Most Fascinating Predators"
doc "The Secret Life of Indoor Cats - What They Do When You're Gone"
doc "Why Does Your Cat Do That - The Science Behind Strange Cat Behaviour"
doc "The World's Most Exotic and Rare Cat Breeds"
doc "How Cats Took Over the Internet - and the World"

# ── COMEDY STYLE ─────────────────────────────────────────────────────────────
comedy "A Cat Owner's Guide to Being Owned by a Cat"
comedy "The Lies Cats Tell Us Every Day"
comedy "Things Cats Do That Would Get Humans Arrested"
comedy "The Definitive Ranking of Cat Personalities - From Demon to Saint"

echo ""
echo "All done. Videos in: $OUTPUT"
