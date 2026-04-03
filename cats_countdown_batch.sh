#!/usr/bin/env bash
# cats_countdown_batch.sh
# Generates all 20 Top 10 cat breed countdown videos.
#
# Usage (inside Docker):
#   bash /opt/vidcreate/cats_countdown_batch.sh
#
# Or on Windows:
#   MSYS_NO_PATHCONV=1 docker run --rm --entrypoint bash \
#     -v "C:/tom/code/vidcreate:/opt/vidcreate" \
#     vidcreate:latest \
#     -c "sed -i 's/\r//' /opt/vidcreate/cats_countdown_batch.sh && bash /opt/vidcreate/cats_countdown_batch.sh"

BASE="${BASE:-/opt/vidcreate}"
OUTPUT="$BASE/output/cats countdown"
SCRIPT="$BASE/vidcreate.py"

mkdir -p "$OUTPUT"

run_countdown() {
    local topic="$1"
    echo ""
    echo "=== Top 10: $topic ==="
    python3 "$SCRIPT" --mode countdown --countdown-topic "$topic" --render --output-dir "$OUTPUT" --countdown-voice coral --music-volume 0.2 --clip-audio-volume 0.3
}

# ── BY PERSON TYPE ────────────────────────────────────────────────────────────
run_countdown "Lazy People"
run_countdown "Busy People"
run_countdown "People Who Work From Home"
run_countdown "Families with Kids"
run_countdown "Dog Lovers"
run_countdown "Introverts"
run_countdown "Anxious People"
run_countdown "First-Time Cat Owners"
run_countdown "the Elderly"
run_countdown "Night Owls"

# ── BY LIFESTYLE ──────────────────────────────────────────────────────────────
run_countdown "Flat and Apartment Living"
run_countdown "Allergy Sufferers"
run_countdown "Most Expensive Cat Breeds"
run_countdown "Fluffiest Cat Breeds"
run_countdown "Cats That Will Destroy Your House"
run_countdown "Most Photogenic Cat Breeds"
run_countdown "Rarest Cat Breeds"

# ── BY LOCATION / CULTURE ─────────────────────────────────────────────────────
run_countdown "Hot Climates"
run_countdown "Life in the UK"
run_countdown "Cornwall"

echo ""
echo "All done. Videos in: $OUTPUT"
