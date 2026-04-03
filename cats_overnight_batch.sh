#!/usr/bin/env bash
# cats_overnight_batch.sh
# 20-video overnight batch: breed-based + generic cat countdowns.
#
# Usage on Windows:
#   MSYS_NO_PATHCONV=1 docker run --rm --entrypoint bash \
#     -v "C:/tom/code/vidcreate:/opt/vidcreate" \
#     vidcreate:latest \
#     -c "sed -i 's/\r//' /opt/vidcreate/cats_overnight_batch.sh && bash /opt/vidcreate/cats_overnight_batch.sh"

BASE="${BASE:-/opt/vidcreate}"
OUTPUT="$BASE/output/cats countdown"
SCRIPT="$BASE/vidcreate.py"

mkdir -p "$OUTPUT"

breed() {
    local topic="$1"
    echo ""
    echo "=== [BREEDS] Top 10: $topic ==="
    python3 "$SCRIPT" --mode countdown --countdown-type breeds --countdown-topic "$topic" --render --output-dir "$OUTPUT" --countdown-voice coral --music-volume 0.2 --clip-audio-volume 0.3
}

generic() {
    local topic="$1"
    echo ""
    echo "=== [GENERIC] Top 10: $topic ==="
    python3 "$SCRIPT" --mode countdown --countdown-type generic --countdown-topic "$topic" --render --output-dir "$OUTPUT" --countdown-voice coral --music-volume 0.2 --clip-audio-volume 0.3
}

# ── BREED-BASED ───────────────────────────────────────────────────────────────
breed "Most Vocal Cat Breeds"
breed "Most Affectionate Cat Breeds"
breed "Most Playful Cat Breeds"
breed "Weirdest Looking Cat Breeds"
breed "Cats That Think They Are Still Wild"
breed "Most Affectionate Cats for Singles"
breed "Cats for People Who Work Long Hours"
breed "Cats for Beginners in the USA"
breed "Cats for Seniors"

# ── GENERIC ───────────────────────────────────────────────────────────────────
generic "Things Cats Hunt Around the House"
generic "Things Vets Wish Cat Owners Knew"
generic "Cat Behaviours That Mean I Love You"
generic "Signs You Are Obsessed With Your Cat"
generic "Things Cats Do That Would Be Weird If Humans Did Them"
generic "Lies Cat Owners Tell Themselves"
generic "Things Your Cat Is Definitely Thinking"
generic "Reasons Your Cat Is Judging You Right Now"
generic "Things Only Cat Owners Understand"
generic "Cat Myths Debunked"
generic "The Stages of Owning a Cat"

echo ""
echo "All done. Videos in: $OUTPUT"
