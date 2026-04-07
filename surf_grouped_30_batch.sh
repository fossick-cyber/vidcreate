#!/bin/bash
# Surf Grouped Videos — 30 narrated surf videos grouped by topic
# Mode: cornish-surf-comedy — warm, funny, self-deprecating British surfer narrator
# Each group uses --clip-filter to select only relevant clips from the 129-clip library
# gpt-4o-tts / marin voice, 90 seconds each
#
# Prerequisites:
#   - In WSL2: mount -t drvfs '\\BigCheese\Printer\Video Dump\2026-03-00 - VEO generated videos' /mnt/veo
#   - Docker Desktop running
#
# Usage:
#   bash surf_grouped_30_batch.sh > logs/surf_grouped_30_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"
VEO="/mnt/veo"
SURF_FOLDER="surfing"

mkdir -p "$BASE/logs"

run_surf_grouped() {
  local SLUG="$1"
  local SEED="$2"
  local FILTER="$3"
  local DISPLAY="$4"

  echo ""
  echo "=========================================="
  echo "  [$SLUG] filter=$FILTER"
  echo "=========================================="

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -e "TOWN_DISPLAY=$DISPLAY" \
    -v "$BASE:/opt/vidcreate" \
    -v "$VEO/$SURF_FOLDER:/opt/vidcreate/input_videos/$SLUG:ro" \
    vidcreate:latest \
    -c "mkdir -p '/opt/vidcreate/output/surf commentary' && python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $SLUG \
      --town-display \"\$TOWN_DISPLAY\" \
      --mode cornish-surf-comedy \
      --count-per-town 1 \
      --target-duration 90 \
      --audio-speed 1.0 \
      --generate-music \
      --music-volume 0.12 \
      --clip-filter $FILTER \
      --output-dir /opt/vidcreate/output/surf\ commentary \
      --render"
}

# ── BIG WAVE / HEAVY (5) ─────────────────────────────────────────────────────
run_surf_grouped  surf-big-wave-madness           401  "massive,charging,enormous,tow-in,typhoon,giant,dropping"  "Big Wave Surfing"
run_surf_grouped  surf-waves-that-should-not-exist 402  "massive,charging,enormous,giant,steep"                    "Waves Too Big For Humans"
run_surf_grouped  surf-hold-my-wetsuit             403  "charging,tow-in,dropping,massive,steep"                   "Hold My Wetsuit"
run_surf_grouped  surf-big-wave-regret             404  "massive,enormous,giant,charging,paddling_giant"           "Instant Big Wave Regret"
run_surf_grouped  surf-when-the-swell-hits         405  "massive,wave,shutting,empty,peeling,crashing"             "When The Swell Actually Hits"

# ── BARREL / TUBE RIDES (5) ──────────────────────────────────────────────────
run_surf_grouped  surf-inside-the-barrel           411  "barrel,barreled,tube,tucking,pulling,emerging"            "Inside The Barrel"
run_surf_grouped  surf-barrel-or-nothing           412  "barrel,tube,tucking,pulling,emerging,inside"              "Barrel Or Nothing"
run_surf_grouped  surf-the-green-room              413  "barrel,barreled,tube,emerging,green,glowing"              "The Green Room"
run_surf_grouped  surf-getting-shacked              414  "barrel,barreled,tube,pulling,tucking"                     "Getting Shacked"
run_surf_grouped  surf-tube-time                   415  "barrel,tube,pulling,tucking,emerging,inside"              "Tube Time"

# ── TRICKS & AERIALS (5) ─────────────────────────────────────────────────────
run_surf_grouped  surf-aerial-circus               421  "aerial,360,floater,snap,launched,hack"                    "The Aerial Circus"
run_surf_grouped  surf-tricks-nobody-asked-for      422  "aerial,360,snap,re-entry,roundhouse,layback"             "Tricks Nobody Asked For"
run_surf_grouped  surf-send-it                     423  "aerial,launched,hack,floater,360,full"                    "Send It"
run_surf_grouped  surf-above-the-lip               424  "aerial,launched,floater,re-entry,snap,hack"              "Above The Lip"
run_surf_grouped  surf-style-points                425  "carving,snap,roundhouse,frontside,backside,executing"     "Style Points Only"

# ── WIPEOUTS (4) ─────────────────────────────────────────────────────────────
run_surf_grouped  surf-spectacular-wipeouts         431  "wipeout,wiping,wipes"                                     "Spectacular Wipeouts"
run_surf_grouped  surf-eat-it                      432  "wipeout,wiping,wipes,kicking"                             "Eat It"
run_surf_grouped  surf-the-washing-machine          433  "wipeout,wiping,underwater,duck-diving"                    "The Washing Machine"
run_surf_grouped  surf-hold-my-board               434  "wipeout,wiping,wipes,duck-diving"                         "Hold My Board"

# ── LONGBOARD & STYLE (4) ────────────────────────────────────────────────────
run_surf_grouped  surf-longboard-life               441  "longboarder,noseriding,cross-stepping,gliding,trimming"  "Longboard Life"
run_surf_grouped  surf-walking-the-nose             442  "noseriding,cross-stepping,longboarder,trimming"           "Walking The Nose"
run_surf_grouped  surf-smooth-operators             443  "longboarder,gliding,trimming,pumping,riding_point"        "Smooth Operators"
run_surf_grouped  surf-retro-vibes                  444  "longboarder,retro,gliding,noseriding,cross"               "Retro Vibes"

# ── PEOPLE & CULTURE (4) ─────────────────────────────────────────────────────
run_surf_grouped  surf-everyone-surfs               451  "child,female,older,grom,teenage,tandem,prosthetic"        "Everyone Surfs"
run_surf_grouped  surf-groms-ripping                452  "child,grom,teenage,learning"                              "Groms Ripping"
run_surf_grouped  surf-surf-contest-chaos           453  "competing,contest,wins,celebrating,high-fiving"           "Surf Contest Chaos"
run_surf_grouped  surf-the-lineup                   454  "paddling,sitting,waiting,watching,group,friends"          "The Lineup"

# ── BEAUTY & MOOD (3) ────────────────────────────────────────────────────────
run_surf_grouped  surf-golden-hour                  461  "sunset,timelapse,rainbow,neon,slow_motion,empty,walking"  "Golden Hour"
run_surf_grouped  surf-ocean-magic                  462  "dolphin,seal,underwater,rainbow,sunset,empty,slow"        "Ocean Magic"
run_surf_grouped  surf-before-the-paddle-out        463  "waxing,leash,strapping,walking,applying,running"         "Before The Paddle Out"

echo ""
echo "=== ALL 30 GROUPED SURF VIDEOS DONE ==="
