#!/usr/bin/env bash
# cats_viral_batch.sh
# 10 viral-style cat compilation videos — sequential, one at a time.
# Simple-cut, music cut to beat, landscape 16:9, YouTube format.
#
# Usage on Windows:
#   MSYS_NO_PATHCONV=1 docker run --rm --entrypoint bash \
#     -v "C:/tom/code/vidcreate:/opt/vidcreate" \
#     vidcreate:latest \
#     -c "sed -i 's/\r//' /opt/vidcreate/cats_viral_batch.sh && bash /opt/vidcreate/cats_viral_batch.sh"

BASE="${BASE:-/opt/vidcreate}"
OUTPUT="$BASE/output/cats youtube"
SCRIPT="$BASE/vidcreate.py"

mkdir -p "$OUTPUT"

viral() {
    local title="$1"
    local music_prompt="$2"
    local filter="${3:-}"
    echo ""
    echo "=== $title ==="
    local args=(
        --mode simple-cut
        --town "cats landscape"
        --town-display "$title"
        --landscape
        --render
        --output-dir "$OUTPUT"
        --music-only
        --music-volume 0.5
        --music-prompt "$music_prompt"
        --cut-title "$title"
        --cut-to-beat
        --beats-per-cut 4
    )
    if [ -n "$filter" ]; then
        args+=(--clip-filter "$filter")
    fi
    python3 "$SCRIPT" "${args[@]}"
}

viral \
    "Beautiful Cats 4K - Relaxing Compilation" \
    "calm ambient piano music, peaceful and soothing, 80 BPM, gentle and serene, no vocals" \
    ""

viral \
    "Most Beautiful Cat Breeds in the World 4K" \
    "elegant cinematic orchestral music, majestic and sweeping, 90 BPM, no vocals" \
    ""

viral \
    "Rare Cat Breeds That Will Blow Your Mind" \
    "mysterious ambient music, curious and surprising, cinematic underscore, 85 BPM, no vocals" \
    "Sphynx,Scottish,Savannah,Norwegian,Siberian,Somali,Ocicat,Havana,Chartreux,Balinese,Manx"

viral \
    "Cats That Think They Are Wild Animals" \
    "dramatic cinematic music, intense and exciting, building tension, 100 BPM, no vocals" \
    "stalking,chasing,Savannah,Bengal,Ocicat,Black_cat"

viral \
    "The Cutest Cats You Will See Today" \
    "warm upbeat acoustic guitar, cheerful and light, feel-good, 100 BPM, no vocals" \
    "fluffy,kitten,Ragdoll,Persian,Birman,Burmese,Calico"

viral \
    "Fluffy Cats Being Absolutely Majestic" \
    "soft piano and strings, elegant and flowing, 75 BPM, beautiful and serene, no vocals" \
    "fluffy,Norwegian,Siberian,Persian,Ragdoll,Somali"

viral \
    "Cats That Have No Idea How Funny They Are" \
    "playful quirky piano music, comedic timing, light and fun, 110 BPM, no vocals" \
    "balancing,bicycle,skateboard,raking,swimming,rubbing,watching"

viral \
    "Exotic Cats You Have Never Seen Before 4K" \
    "exotic cinematic world music, mysterious and fascinating, 88 BPM, no vocals" \
    "Savannah,Abyssinian,Ocicat,Chartreux,Havana,Tonkinese,Somali,Balinese"

viral \
    "Cats Being Absolutely Chaotic - Best Moments" \
    "energetic upbeat pop music, fast and exciting, 120 BPM, punchy, no vocals" \
    "chasing,stalking,playing,balancing,bicycle,skateboard"

viral \
    "Beautiful Cats Relaxing - 4K Nature Video" \
    "gentle ambient nature music with soft piano, relaxing and meditative, 65 BPM, no vocals" \
    ""

echo ""
echo "All done. Videos in: $OUTPUT"
