#!/bin/bash
# Africa The Brave — batch run
# 20 x 90-second TikTok videos using real VEO portrait clips + generated Afrobeats music
# Run inside Docker: sed 's/\r//' atb_batch.sh | bash

set -e

BASE=/opt/vidcreate

python3 "$BASE/vidcreate.py" \
  --base-dir "$BASE" \
  --town africa-the-brave \
  --mode africa-the-brave \
  --count-per-town 20 \
  --target-duration 90 \
  --audio-speed 1.0 \
  --generate-music \
  --music-volume 0.12 \
  --render

echo ""
echo "=== Africa The Brave batch complete ==="
