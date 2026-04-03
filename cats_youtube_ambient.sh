#!/usr/bin/env bash
# cats_youtube_ambient.sh
# Long-form ambient/relaxing cat compilation videos using cats landscape footage.
# Simple-cut, music only, no narration — YouTube "study/relax/sleep" style.
#
# Usage on Windows:
#   MSYS_NO_PATHCONV=1 docker run --rm --entrypoint bash \
#     -v "C:/tom/code/vidcreate:/opt/vidcreate" \
#     vidcreate:latest \
#     -c "sed -i 's/\r//' /opt/vidcreate/cats_youtube_ambient.sh && bash /opt/vidcreate/cats_youtube_ambient.sh"

BASE="${BASE:-/opt/vidcreate}"
OUTPUT="$BASE/output/cats youtube"
SCRIPT="$BASE/vidcreate.py"

mkdir -p "$OUTPUT"

ambient() {
    local title="$1"
    local music_prompt="$2"
    local filter="$3"
    echo ""
    echo "=== [AMBIENT] $title ==="
    local args=(
        --mode simple-cut
        --town "cats landscape"
        --town-display "$title"
        --landscape
        --target-duration 600
        --render
        --output-dir "$OUTPUT"
        --music-only
        --music-volume 0.5
        --music-prompt "$music_prompt"
        --cut-title "$title"
        --beats-per-cut 8
        --cut-to-beat
    )
    if [ -n "$filter" ]; then
        args+=(--clip-filter "$filter")
    fi
    python3 "$SCRIPT" "${args[@]}"
}

# ── FULL COMPILATION VIDEOS ──────────────────────────────────────────────────
ambient \
    "Beautiful Cats 4K - Relaxing Compilation" \
    "calm ambient piano music, peaceful and relaxing, gentle melody, 10 minutes" \
    ""

ambient \
    "Cats Being Majestic - 10 Minute Relaxation" \
    "soft ambient music with gentle nature sounds, serene and peaceful, 10 minutes" \
    ""

ambient \
    "Exotic Cat Breeds - Relaxing 4K Video" \
    "warm ambient music, slow and calming, beautiful and serene" \
    "Sphynx,Scottish,Savannah,Norwegian,Siberian,Somali,Ocicat,Havana,Chartreux"

# ── ACTIVITY / BEHAVIOUR CLIPS ───────────────────────────────────────────────
ambient \
    "Cats Playing and Having Fun - Relaxing Compilation" \
    "upbeat but gentle background music, playful and light, lofi style" \
    "playing,chasing,stalking,balancing,skateboard,bicycle,raking,watching"

ambient \
    "Rare Cat Breeds You've Never Seen - Relaxing 4K" \
    "mysterious ambient music, curious and wondering, gentle pace" \
    "Balinese,Birman,Burmese,Manx,Tonkinese,Chartreux,Havana,Ocicat,Somali"

echo ""
echo "All done. Videos in: $OUTPUT"
