#!/usr/bin/env bash
# cats_generic_batch.sh
# Top 10 cat-themed generic countdowns (not breed-based).
#
# Usage (inside Docker):
#   bash /opt/vidcreate/cats_generic_batch.sh
#
# Or on Windows:
#   MSYS_NO_PATHCONV=1 docker run --rm --entrypoint bash \
#     -v "C:/tom/code/vidcreate:/opt/vidcreate" \
#     vidcreate:latest \
#     -c "sed -i 's/\r//' /opt/vidcreate/cats_generic_batch.sh && bash /opt/vidcreate/cats_generic_batch.sh"

BASE="${BASE:-/opt/vidcreate}"
OUTPUT="$BASE/output/cats countdown"
SCRIPT="$BASE/vidcreate.py"

mkdir -p "$OUTPUT"

run() {
    local topic="$1"
    echo ""
    echo "=== Top 10: $topic ==="
    python3 "$SCRIPT" --mode countdown --countdown-type generic --countdown-topic "$topic" --render --output-dir "$OUTPUT" --countdown-voice coral --music-volume 0.2 --clip-audio-volume 0.3
}

run "Worst Things About Owning a Cat"
run "Reasons Cats Are Better Than Dogs"
run "Cat Personalities Every Owner Recognises"
run "Cat Behaviours Explained"
run "Surprising Cat Facts"

echo ""
echo "All done. Videos in: $OUTPUT"
