#!/bin/bash
# Penzance 10 — sarcastic, below-the-belt 90-second videos.
#
# Source clips are read directly from D:/video outs/ via a second read-only
# bind mount. Per-video clip pools are built as symlinks inside the container's
# /tmp at run-time, so nothing is copied or duplicated on disk.
#
# Output: D:/video outs/auto/vidcreate/output/penzance-10/
#
# Usage:
#   bash penzance_10_batch.sh > logs/penzance_10_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"
RAW="D:/video outs"

# Sultry, breathy, sexy narration — every line dripping with implication.
SARCASTIC_VOICE="Sultry, breathy, sexy voice throughout — like a 1970s phone-sex line operator hired to narrate Penzance. Warm Cornish undertone but the delivery is pure smoulder from start to finish. Slow, lingering, every consonant savoured, every pause loaded with implication. Innocent on the surface, absolutely filthy underneath. Never sounds rushed, never sounds excited — just slow, knowing, and impossibly suggestive. Think Lana Del Rey crossed with Joanna Lumley reading a particularly filthy seaside postcard. The narrator is in character at all times: sexy, unbothered, glorious, and entirely too aware of what they are saying."

mkdir -p "$BASE/output/penzance cheeky" "$BASE/logs"

# Args:
#   $1 SLUG     — kebab-case slug (output filename + town key)
#   $2 SEED     — random seed
#   $3 DISPLAY  — human title shown to the LLM
#   $4 PRIMARY  — hero clip filename inside /opt/raw_root
#   $5 POOL     — pipe-delimited list of cutaway clip filenames inside /opt/raw_root
#   $6 MUSIC    — music prompt for fal.ai stable-audio
run_pz_video() {
  local SLUG="$1"
  local SEED="$2"
  local DISPLAY="$3"
  local PRIMARY="$4"
  local POOL="$5"
  local MUSIC="$6"

  echo ""
  echo "==========================================="
  echo "  [$SLUG] — $DISPLAY"
  echo "==========================================="

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -e DISPLAY_NAME="$DISPLAY" \
    -e VOICE="$SARCASTIC_VOICE" \
    -e MUSIC="$MUSIC" \
    -e PRIMARY="$PRIMARY" \
    -e POOL="$POOL" \
    -e SLUG="$SLUG" \
    -e SEED="$SEED" \
    -v "$BASE:/opt/vidcreate" \
    -v "$RAW:/opt/raw_root:ro" \
    vidcreate:latest \
    -c '
      set -e
      pool_dir="/tmp/pool_${SLUG}"
      rm -rf "$pool_dir" && mkdir -p "$pool_dir"

      # Symlink the hero clip
      if [ ! -f "/opt/raw_root/$PRIMARY" ]; then
        echo "ERROR: primary clip not found: /opt/raw_root/$PRIMARY"
        exit 1
      fi
      ln -sf "/opt/raw_root/$PRIMARY" "$pool_dir/$PRIMARY"

      # Symlink the cutaway pool (pipe-delimited to survive spaces in filenames)
      IFS="|" read -ra files <<< "$POOL"
      for f in "${files[@]}"; do
        if [ ! -f "/opt/raw_root/$f" ]; then
          echo "WARN: cutaway not found, skipping: /opt/raw_root/$f"
          continue
        fi
        ln -sf "/opt/raw_root/$f" "$pool_dir/$f"
      done

      echo "Pool for $SLUG:"
      ls -la "$pool_dir"

      python3 /opt/vidcreate/vidcreate.py \
        --base-dir /opt/vidcreate \
        --town "$SLUG" \
        --town-display "$DISPLAY_NAME" \
        --mode penzance-cheeky \
        --count-per-town 1 \
        --target-duration 90 \
        --audio-speed 1.0 \
        --primary-clip "$pool_dir/$PRIMARY" \
        --background-dir "$pool_dir" \
        --primary-clip-max-offset 20 \
        --generate-music \
        --music-volume 0.08 \
        --seed "$SEED" \
        --clip-max-duration 8 \
        --audio-instructions "$VOICE" \
        --music-prompt "$MUSIC" \
        --output-dir "/opt/vidcreate/output/penzance cheeky" \
        --render
    '
}

# ── 1. McDonalds ─────────────────────────────────────────────────────────────
run_pz_video  pz-mcdonalds-most-remote          701 \
  "The Most Remote McDonald's In England" \
  "mcdondlads penzance.mp4" \
  "train into penzance 2.mp4|train into penzancer.mp4|drive up through pz 2025.mp4|penzance 2025 drive.mp4|penzance sea front.mp4" \
  "lo-fi hip hop, slow jazzy chords, slightly sad and resigned, mid-tempo, no vocals"

# ── 2. Lidl ──────────────────────────────────────────────────────────────────
run_pz_video  pz-lidl-pride-surrenders          702 \
  "Lidl Penzance: Where Local Pride Quietly Surrenders" \
  "Lidl in Penzance.mp4" \
  "penzance sea front.mp4|penzance seafront again.mp4|drive up through pz 2025.mp4|into penzance in the rain.mp4" \
  "deliberately bland elevator muzak, soulless soft jazz, mildly depressing, no vocals"

# ── 3. Rain ──────────────────────────────────────────────────────────────────
run_pz_video  pz-in-the-rain                    703 \
  "Penzance In The Rain (Brought To You By Penzance In The Rain)" \
  "into penzance in the rain.mp4" \
  "drive up through pz 2025.mp4|penzance 2025 drive.mp4|penzance sea front.mp4|penzance seafront again.mp4|swimming in the rain.mp4|mousehole drive.mp4" \
  "melancholy acoustic guitar, gentle rain vibes, warm and wistful, slow tempo, no vocals"

# ── 4. Battery Rocks ─────────────────────────────────────────────────────────
run_pz_video  pz-battery-rocks-hypothermia      704 \
  "Battery Rocks: Free Hypothermia, All Ages Welcome" \
  "battery rocks penzance.mp4" \
  "swimming in the rain.mp4|penzance sea front.mp4|penzance seafront again.mp4|the cornish coast path.mp4|coast path walk.mp4" \
  "tense thriller underscore, cold and ominous, building dread, slow pulse, no vocals"

# ── 5. Bikers ────────────────────────────────────────────────────────────────
run_pz_video  pz-bikers-midlife-crisis          705 \
  "Bikers On The Prom: Penzance's Annual Mid-Life Crisis Convention" \
  "motor bikes on the prom PZ.mp4" \
  "penzance sea front.mp4|penzance seafront again.mp4|drive up through pz 2025.mp4|penzance 2025 drive.mp4" \
  "cheesy classic rock guitar riff, dad rock, slightly ridiculous, mid-tempo, no vocals"

# ── 6. Mazey Day ─────────────────────────────────────────────────────────────
run_pz_video  pz-mazey-day-rio                  706 \
  "Mazey Day: The Day Penzance Forgets It's Penzance" \
  "mazey fun fair better edit.mp4" \
  "band at mazey day.mp4|gear pole.mp4|penzance ready mazey.mp4|fun  fair.mp4|drive up through pz 2025.mp4" \
  "carnival brass band, festive and chaotic, New Orleans energy, fast and joyful, no vocals"

# ── 7. Train ─────────────────────────────────────────────────────────────────
run_pz_video  pz-train-walk-of-shame            707 \
  "The Train To Penzance: Britain's Longest Walk Of Shame" \
  "train into penzance 2.mp4" \
  "train into penzancer.mp4|penzance sea front.mp4|into penzance in the rain.mp4|drive up through pz 2025.mp4" \
  "slow waltz piano, melancholy and resigned, very slow tempo, slightly absurd, no vocals"

# ── 8. Newlyn vs Penzance ────────────────────────────────────────────────────
run_pz_video  pz-vs-newlyn-rivalry              708 \
  "Newlyn vs Penzance: Two Villages, One Identity Crisis" \
  "drive newlyn to wherrytown 2025.mp4" \
  "newlyn drive.mp4|newlyn drone.mp4|newlyn harbour drone.mp4|newlyn fishermans arms to green.mp4|lifeboat in newlyn.mp4|penzance sea front.mp4|penzance seafront again.mp4|Newlyn - boat leaving through the gaps.mp4" \
  "mock-epic orchestral strings, dramatic and ridiculous, building tension, no vocals"

# ── 9. Promenade ─────────────────────────────────────────────────────────────
run_pz_video  pz-prom-romance                   709 \
  "Penzance Promenade: A Romantic Walk For People Who Hate Each Other" \
  "penzance sea front.mp4" \
  "penzance seafront again.mp4|motor bikes on the prom PZ.mp4|into penzance in the rain.mp4|battery rocks penzance.mp4|stroll along newlyn green.mp4" \
  "smooth lounge saxophone, cheesy romantic jazz, slightly creepy and overdone, no vocals"

# ── 10. Driving ──────────────────────────────────────────────────────────────
run_pz_video  pz-driving-roundabouts            710 \
  "Driving Through Penzance: 12 Roundabouts, 4 Pedestrians, 0 Survivors" \
  "penzance 2025 drive.mp4" \
  "drive up through pz 2025.mp4|long rock.mp4|long rock bypass.mp4|crowlas.mp4|heamoor driving to parcel shop.mp4|into penzance in the rain.mp4" \
  "tense driving synth, slightly anxious urban thriller, mid-tempo, no vocals"

echo ""
echo "=== ALL 10 PENZANCE VIDEOS DONE ==="
