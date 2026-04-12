#!/bin/bash
# West Cornwall 10 — hilarious 2-minute deadpan sarcastic videos about the towns,
# places, and rankings of West Cornwall. Source clips read directly from
# D:/video outs/ via a second read-only bind mount. Per-video symlink pools are
# built inside the container at runtime so the LLM only sees the relevant clips
# and every spoken line can anchor to what is actually on screen.
#
# Mode: west-cornwall-ranked (posh, deadpan, no swearing, clip-tied narration).
# Output: D:/video outs/auto/vidcreate/output/west-cornwall/
#
# Usage:
#   bash west_cornwall_10_batch.sh > logs/west_cornwall_10_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"
RAW="D:/video outs"

POSH_VOICE="Received Pronunciation. Posh, clipped, deadpan — David Attenborough narrating a slow-motion disappointment. Measured pacing, long pauses for effect. Never excited, never rushed, never amused on the surface. A faint sigh implied behind every observation. Slight world-weariness throughout. Sounds like someone who has been sent to West Cornwall to file a report and is quietly coming undone by it."

mkdir -p "$BASE/output/west-cornwall" "$BASE/logs"

# Args:
#   $1 SLUG     — kebab-case slug (town key + manifest folder)
#   $2 SEED     — random seed
#   $3 DISPLAY  — human title shown to the LLM
#   $4 PRIMARY  — hero clip filename inside /opt/raw_root
#   $5 POOL     — pipe-delimited cutaway clip filenames inside /opt/raw_root
#   $6 MUSIC    — fal.ai stable-audio music prompt
run_wc_video() {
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
    -e VOICE="$POSH_VOICE" \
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

      if [ ! -f "/opt/raw_root/$PRIMARY" ]; then
        echo "ERROR: primary clip not found: /opt/raw_root/$PRIMARY"
        exit 1
      fi
      ln -sf "/opt/raw_root/$PRIMARY" "$pool_dir/$PRIMARY"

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
        --mode west-cornwall-ranked \
        --count-per-town 1 \
        --target-duration 120 \
        --audio-speed 1.0 \
        --tts-voice fable \
        --primary-clip "$pool_dir/$PRIMARY" \
        --background-dir "$pool_dir" \
        --primary-clip-max-offset 15 \
        --generate-music \
        --music-volume 0.08 \
        --seed "$SEED" \
        --clip-max-duration 10 \
        --audio-instructions "$VOICE" \
        --music-prompt "$MUSIC" \
        --output-dir /opt/vidcreate/output/west-cornwall \
        --render
    '
}

# ── 1. West Cornwall Towns Ranked By Disappointment ──────────────────────────
run_wc_video  wc-towns-ranked-disappointment   801 \
  "West Cornwall Towns Ranked By How Disappointed You Look On Arrival" \
  "penzance sea front.mp4" \
  "camborne.mp4|camborne again.mp4|Redruth town centre.mp4|redruth suburbs.mp4|Hayle drive.mp4|hayle beach drone.mp4|st ives drone.mp4|sennen beach.mp4|mousehole drive.mp4|newlyn drive.mp4|penzance 2025 drive.mp4|Lamorna.mp4|St Just - driving through town - long.mp4" \
  "mock-epic orchestral strings, slightly pompous countdown music, dry and measured, no vocals"

# ── 2. Place Names That Sound Entirely Made Up ──────────────────────────────
run_wc_video  wc-place-names-made-up           802 \
  "Cornish Place Names That Sound Entirely Made Up But Are Worryingly Real" \
  "mousehole drive.mp4" \
  "crowlas.mp4|heamoor driving to parcel shop.mp4|Lamorna.mp4|lanner.mp4|lanner out.mp4|cockwells.mp4|mousehole driving full.mp4|mousehole driving range rover.mp4|gwithian surfing.mp4|st erth.mp4|st erth drive again.mp4|roseworthy dip.mp4" \
  "quirky pizzicato strings, playful chamber music, slightly absurd and light, no vocals"

# ── 3. Driving Through West Cornwall ────────────────────────────────────────
run_wc_video  wc-driving-love-letter           803 \
  "Driving Through West Cornwall: A Love Letter Written At 11mph" \
  "penzance 2025 drive.mp4" \
  "a30 past camborne and redruth.mp4|drive up through pz 2025.mp4|drive newlyn to wherrytown 2025.mp4|Hayle drive.mp4|hayle bypass.mp4|long rock bypass.mp4|long rock.mp4|mousehole drive.mp4|pendeen drive.mp4|St Just - driving through town - long.mp4|St Just - driving into.mp4|driving up raggis into countryside.mp4|heamoor driving to parcel shop.mp4|cornish buses.mp4" \
  "slow cinematic road movie score, melancholy strings, measured tempo, like a documentary about rural decline, no vocals"

# ── 4. Mousehole: An Official Investigation ─────────────────────────────────
run_wc_video  wc-mousehole-investigation       804 \
  "Mousehole: An Official Investigation Into A Place That Should Not Work" \
  "mousehole drive.mp4" \
  "mousehole driving full.mp4|mousehole driving range rover.mp4|cargo ship in mounts bay with mousehole in background.mp4|drive newlyn to wherrytown 2025.mp4|Lamorna.mp4" \
  "deadpan comic mystery strings, slow walking bass, hint of Pink Panther but posher, no vocals"

# ── 5. St Just: Britain's Most Remote Opinion ───────────────────────────────
run_wc_video  wc-st-just-remote-opinion        805 \
  "St Just: Britain's Most Remote Opinion" \
  "St Just - driving through town - long.mp4" \
  "st just 2025.mp4|St Just - drive to bosorne.mp4|St Just - driving into.mp4|priests cove cape cornwall.mp4|priests cove to cot valley.mp4|pendeen drive.mp4|brisoins to priest cove.mp4|cot valley drone valley to beach.mp4|climbing down to porth nanven beach.mp4|nanven stormy sea.mp4" \
  "windswept granite folk, lonely acoustic guitar, stormy and stoic, no vocals"

# ── 6. Camborne vs Redruth ──────────────────────────────────────────────────
run_wc_video  wc-camborne-vs-redruth           806 \
  "Camborne vs Redruth: The World's Most Passive-Aggressive Postcode War" \
  "Redruth town centre.mp4" \
  "camborne.mp4|camborne again.mp4|redruth suburbs.mp4|redruth suburbs close hilll etc.mp4|a30 past camborne and redruth.mp4|lanner.mp4|lanner out.mp4|roseworthy dip.mp4" \
  "mock-heroic orchestral feud music, duelling strings, ridiculous gravitas, no vocals"

# ── 7. Cornish Beaches Ranked By Death Probability ──────────────────────────
run_wc_video  wc-beaches-ranked-death           807 \
  "Cornish Beaches Ranked By How Certain You Are You'll Die In Them" \
  "sennen beach.mp4" \
  "hayle beach drone.mp4|carbis bay drone.mp4|climbing down to porth nanven beach.mp4|priests cove cape cornwall.mp4|gwithian surfing.mp4|nanven stormy sea.mp4|st ives surfing.mp4|battery rocks penzance.mp4|drone out to brisons.mp4|watching sunset at the brisons.mp4|the cornish coast path.mp4" \
  "tense ominous cinematic underscore, building dread, measured countdown pulse, slightly absurd, no vocals"

# ── 8. Newlyn: Cornwall's Best-Kept Badly-Kept Secret ───────────────────────
run_wc_video  wc-newlyn-badly-kept-secret      808 \
  "Newlyn: Cornwall's Best-Kept Badly-Kept Secret" \
  "newlyn harbour drone.mp4" \
  "newlyn drone.mp4|newlyn drive.mp4|newlyn boats in harbour drone.mp4|newlyn fishermans arms to green.mp4|newlyn light house and tide guage.mp4|Newlyn - boat leaving through the gaps.mp4|gigs coming into the beach newlyn.mp4|gig rowers into newlyn.mp4|gig rowers into newlyn 2.mp4|lifeboat in newlyn.mp4|trawler heading into newlyn.mp4|sailing into newltn.mp4|Adrian sailing into Newlyn.mp4|stroll along newlyn green.mp4" \
  "warm sea shanty instrumental, accordion and fiddle, gentle harbour sway, affectionate and slightly melancholic, no vocals"

# ── 9. Hayle vs St Ives ─────────────────────────────────────────────────────
run_wc_video  wc-hayle-vs-st-ives               809 \
  "Hayle vs St Ives: The Five-Mile Class War" \
  "st ives drone.mp4" \
  "hayle beach drone.mp4|Hayle drive.mp4|hayle bypass.mp4|st ives surfing.mp4|carbis bay drone.mp4" \
  "posh chamber quartet vs working class brass band, alternating comic tension, mock class war, no vocals"

# ── 10. St Ives: Cornwall's Instagram Filter Came To Life ───────────────────
run_wc_video  wc-st-ives-instagram-filter      810 \
  "St Ives: Cornwall's Instagram Filter Came To Life" \
  "st ives drone.mp4" \
  "st ives surfing.mp4|carbis bay drone.mp4|hayle bypass.mp4|gwithian surfing.mp4" \
  "sunny upbeat indie pop instrumental, bright acoustic, deliberately too cheerful, no vocals"

echo ""
echo "=== ALL 10 WEST CORNWALL VIDEOS DONE ==="
