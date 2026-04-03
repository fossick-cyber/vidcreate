#!/usr/bin/env bash
# constable_assemble.sh
# Assembles the 26 existing Constable painting PNGs into a 10-minute landscape video
# with Ken Burns animation and Bach Air on G String music.
# Run inside the vidcreate Docker container.

set -euo pipefail

IMAGES_DIR="/opt/vidcreate/images/constable-paintings"
MUSIC="/opt/vidcreate/input_videos/music/bach-air-on-g-string.mp3"
OUTPUT="/opt/vidcreate/output/constable-paintings/english-countryside-constable-style.mp4"
TEMP_DIR="/opt/vidcreate/temp/constable-assembly"
WIDTH=1920
HEIGHT=1080
FPS=30

mkdir -p "$TEMP_DIR"
mkdir -p "$(dirname "$OUTPUT")"

# 26 images, 600 seconds total → ~23.08 seconds each
NUM_IMAGES=26
DURATION_EACH=$(python3 -c "print(round(600/$NUM_IMAGES,4))")
FRAMES_EACH=$(python3 -c "print(int($DURATION_EACH*$FPS))")

echo "=== Constable Assembly ==="
echo "Images: $NUM_IMAGES"
echo "Duration each: ${DURATION_EACH}s"
echo "Frames each: $FRAMES_EACH"
echo ""

# Sort images so they play in scene order
mapfile -t IMAGES < <(ls "$IMAGES_DIR"/english-countryside-constable-style_*.png | sort)

if [ ${#IMAGES[@]} -eq 0 ]; then
    echo "ERROR: No images found in $IMAGES_DIR"
    exit 1
fi

echo "Found ${#IMAGES[@]} images"

# Render each image as a Ken Burns segment
SEGMENT_FILES=()
MOTION_TYPES=(0 1 2 3 4 5 0 1 2 3 4 5 0 1 2 3 4 5 0 1 2 3 4 5 0 1)

for i in "${!IMAGES[@]}"; do
    img="${IMAGES[$i]}"
    seg="$TEMP_DIR/seg_$(printf '%03d' $((i+1))).mp4"
    motion=${MOTION_TYPES[$i]}
    frames=$FRAMES_EACH

    case $motion in
        0)  z="1+0.3*on/$frames";        x="iw/2-(iw/zoom/2)"; y="ih/2-(ih/zoom/2)" ;;   # zoom in center
        1)  z="1.3-0.3*on/$frames";      x="iw/2-(iw/zoom/2)"; y="ih/2-(ih/zoom/2)" ;;   # zoom out center
        2)  z="1+0.25*on/$frames";       x="(iw-iw/zoom)*on/$frames"; y="ih/2-(ih/zoom/2)" ;; # zoom in pan right
        3)  z="1+0.25*on/$frames";       x="(iw-iw/zoom)*(1-on/$frames)"; y="ih/2-(ih/zoom/2)" ;; # zoom in pan left
        4)  z="1+0.25*on/$frames";       x="iw/2-(iw/zoom/2)"; y="(ih-ih/zoom)*on/$frames" ;; # zoom in pan down
        5)  z="1+0.25*on/$frames";       x="iw/2-(iw/zoom/2)"; y="(ih-ih/zoom)*(1-on/$frames)" ;; # zoom in pan up
    esac

    VF="scale=$((WIDTH*2)):$((HEIGHT*2)):force_original_aspect_ratio=increase:flags=lanczos,zoompan=z='$z':x='$x':y='$y':d=$frames:s=${WIDTH}x${HEIGHT}:fps=$FPS,setsar=1"

    echo "Rendering segment $((i+1))/${#IMAGES[@]}: $(basename "$img") [motion $motion]"

    ffmpeg -y -loop 1 -i "$img" \
        -vf "$VF" \
        -t "$DURATION_EACH" \
        -c:v libx264 -pix_fmt yuv420p -r $FPS \
        -an "$seg" 2>/dev/null

    SEGMENT_FILES+=("$seg")
done

echo ""
echo "All segments rendered. Concatenating..."

# Write concat list
CONCAT_LIST="$TEMP_DIR/concat.txt"
> "$CONCAT_LIST"
for seg in "${SEGMENT_FILES[@]}"; do
    echo "file '$seg'" >> "$CONCAT_LIST"
done

VISUAL_TRACK="$TEMP_DIR/visual_track.mp4"
ffmpeg -y -f concat -safe 0 -i "$CONCAT_LIST" -c copy "$VISUAL_TRACK" 2>/dev/null

echo "Muxing music..."

# Loop music to fit video duration
MUSIC_LOOPED="$TEMP_DIR/music_looped.mp3"
ffmpeg -y -stream_loop -1 -i "$MUSIC" -t 600 \
    -c:a libmp3lame -ar 44100 -ac 2 -b:a 192k "$MUSIC_LOOPED" 2>/dev/null

# Mux video + music
ffmpeg -y -i "$VISUAL_TRACK" -i "$MUSIC_LOOPED" \
    -map 0:v:0 -map 1:a:0 \
    -c:v libx264 -c:a aac -shortest \
    "$OUTPUT" 2>/dev/null

echo ""
echo "=== DONE ==="
echo "Output: $OUTPUT"

# Write TikTok description
DESC="${OUTPUT%.mp4}.txt"
cat > "$DESC" <<'ENDDESC'
English Countryside in Constable's Style

10 minutes of AI-generated landscape paintings in the style of John Constable. Hay wains, river bends, storm clouds, golden meadows. Pure pastoral peace.

#constable #englishart #landscapepainting #aiart #classicalmusic #countryside #pastoral #johnConstable #bach #relaxing
ENDDESC

echo "Description: $DESC"
echo ""
echo "Cleaning up temp files..."
rm -rf "$TEMP_DIR"
echo "Done!"
