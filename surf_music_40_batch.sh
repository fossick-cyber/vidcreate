#!/bin/bash
# Surf Music Videos — 40 x 70-second beat-synced music videos
# Mode: simple-cut — clips cut directly to beat via librosa
# 6 genres x ~7 variations each, different seeds for clip order variety
# All footage from V: drive surfing folder (129 clips)
#
# Prerequisites:
#   - In WSL2: mount -t drvfs '\\BigCheese\Printer\Video Dump\2026-03-00 - VEO generated videos' /mnt/veo
#   - Docker Desktop running
#
# Usage:
#   bash surf_music_40_batch.sh > logs/surf_music_40_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"
VEO="/mnt/veo"
SURF_FOLDER="surfing"

mkdir -p "$BASE/logs"

run_surf_video() {
  local SLUG="$1"
  local SEED="$2"
  local MUSIC="$3"

  echo ""
  echo "=========================================="
  echo "  [$SLUG] seed=$SEED"
  echo "  music: $MUSIC"
  echo "=========================================="

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -e "MUSIC_PROMPT=$MUSIC" \
    -v "$BASE:/opt/vidcreate" \
    -v "$VEO/$SURF_FOLDER:/opt/vidcreate/input_videos/$SLUG:ro" \
    vidcreate:latest \
    -c "pip install librosa -q && python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $SLUG \
      --mode simple-cut \
      --target-duration 120 \
      --seed $SEED \
      --music-only \
      --cut-to-beat \
      --beats-per-cut 2 \
      --music-prompt \"\$MUSIC_PROMPT\" \
      --output-dir /opt/vidcreate/output/surf \
      --render"
}

# ── CINEMATIC ACTION (7) ─────────────────────────────────────────────────────
run_surf_video  surf-cinematic-epic-horns       301  "cinematic action score, massive brass section, driving timpani, building to epic climax, no vocals"
run_surf_video  surf-cinematic-strings-tension  302  "cinematic strings tension build, rising violin tremolo, orchestral hit drops, Hans Zimmer energy, no vocals"
run_surf_video  surf-cinematic-war-drums        303  "epic war drums, taiko percussion, thundering battle rhythm, cinematic intensity, no vocals"
run_surf_video  surf-cinematic-trailer          304  "blockbuster movie trailer music, massive bass drops, orchestral stabs, 120 BPM, no vocals"
run_surf_video  surf-cinematic-dark-orchestra   305  "dark cinematic orchestral, cello driven, ominous brass swells, intense and brooding, no vocals"
run_surf_video  surf-cinematic-heroic           306  "heroic cinematic score, triumphant french horns, soaring melody, victory energy, no vocals"
run_surf_video  surf-cinematic-percussion       307  "cinematic percussion ensemble, snare rolls, floor toms, building intensity, Dunkirk energy, no vocals"

# ── EDM (7) ──────────────────────────────────────────────────────────────────
run_surf_video  surf-edm-progressive            311  "progressive house, 128 BPM, long euphoric build, melodic synth layers, massive drop, no vocals"
run_surf_video  surf-edm-future-bass            312  "future bass, 150 BPM, heavy super-saw chords, wobbly drops, festival anthem energy, no vocals"
run_surf_video  surf-edm-electro-house          313  "electro house, 130 BPM, dirty bassline, saw wave leads, aggressive drops, no vocals"
run_surf_video  surf-edm-trance-uplift          314  "uplifting trance, 138 BPM, arpeggiated synths, euphoric build and release, Armin energy, no vocals"
run_surf_video  surf-edm-melbourne-bounce       315  "melbourne bounce, 128 BPM, bouncy bass stabs, fun and energetic, no vocals"
run_surf_video  surf-edm-bass-house             316  "bass house, 126 BPM, thick wobble bass, 4-on-floor kick, AC Slater energy, no vocals"
run_surf_video  surf-edm-mainstage              317  "mainstage EDM, 128 BPM, massive festival drop, pyro energy, euphoric synths, no vocals"

# ── LIQUID DNB (7) ───────────────────────────────────────────────────────────
run_surf_video  surf-liquid-rolling             321  "liquid drum and bass, 174 BPM, deep rolling bassline, warm pads, smooth and flowing, no vocals"
run_surf_video  surf-liquid-jazz-dnb            322  "jazzy liquid drum and bass, 172 BPM, piano chords, upright bass feel, sophisticated, no vocals"
run_surf_video  surf-liquid-atmospheric         323  "atmospheric liquid drum and bass, 170 BPM, ethereal pads, reverb drenched, oceanic feel, no vocals"
run_surf_video  surf-liquid-soulful             324  "soulful liquid drum and bass, 174 BPM, warm rhodes keys, deep sub bass, groove, no vocals"
run_surf_video  surf-liquid-minimal             325  "minimal liquid drum and bass, 172 BPM, stripped back, clean breaks, subtle bass, no vocals"
run_surf_video  surf-liquid-dark                326  "dark liquid drum and bass, 174 BPM, moody bassline, minor key pads, cinematic, no vocals"
run_surf_video  surf-liquid-summer              327  "summer liquid drum and bass, 170 BPM, bright arpeggios, uplifting energy, sunset vibes, no vocals"

# ── PSYTRANCE (6) ────────────────────────────────────────────────────────────
run_surf_video  surf-psy-full-on                331  "full on psytrance, 145 BPM, acid squelch lead, driving 16th note bassline, hypnotic, no vocals"
run_surf_video  surf-psy-progressive            332  "progressive psytrance, 138 BPM, deep groovy bassline, layered textures, slow build, no vocals"
run_surf_video  surf-psy-darkpsy                333  "dark psytrance, 148 BPM, twisted acid sounds, industrial textures, relentless, no vocals"
run_surf_video  surf-psy-forest                 334  "forest psytrance, 148 BPM, organic textures, creaking sounds, deep tribal bass, no vocals"
run_surf_video  surf-psy-goa                    335  "goa trance, 142 BPM, classic 303 acid line, euphoric melodies, 90s rave energy, no vocals"
run_surf_video  surf-psy-hitech                 336  "hi-tech psytrance, 155 BPM, glitchy FX, extreme tempo, chaotic energy, no vocals"

# ── PUNK ROCK (6) ────────────────────────────────────────────────────────────
run_surf_video  surf-punk-hardcore              341  "hardcore punk, 180 BPM, distorted power chords, thrashing drums, raw aggression, no vocals"
run_surf_video  surf-punk-skate                 342  "skate punk, 170 BPM, fast melodic guitar, tight snare, Tony Hawk soundtrack energy, no vocals"
run_surf_video  surf-punk-garage                343  "garage punk, 160 BPM, fuzzy guitar, lo-fi drums, raw and messy, Stooges energy, no vocals"
run_surf_video  surf-punk-pop-fast              344  "fast pop punk, 175 BPM, catchy power chords, double time drums, Blink energy, no vocals"
run_surf_video  surf-punk-oi                    345  "oi punk, 165 BPM, stomping beat, chunky power chords, street punk energy, no vocals"
run_surf_video  surf-punk-celtic                346  "celtic punk, 160 BPM, fast fiddle and tin whistle, driving acoustic guitar, Dropkick energy, no vocals"

# ── SYNTHWAVE (6) ────────────────────────────────────────────────────────────
run_surf_video  surf-synth-outrun               351  "outrun synthwave, 118 BPM, pulsing arpeggiated synths, neon bass, retro 80s drive, no vocals"
run_surf_video  surf-synth-darkwave             352  "darkwave, 110 BPM, brooding bass synth, minor key pads, gothic atmosphere, no vocals"
run_surf_video  surf-synth-cyberpunk            353  "cyberpunk synthwave, 125 BPM, aggressive distorted synths, industrial edge, Blade Runner, no vocals"
run_surf_video  surf-synth-retrowave            354  "retrowave, 120 BPM, bright 80s synth lead, gated reverb drums, nostalgic and warm, no vocals"
run_surf_video  surf-synth-vaporwave            355  "vaporwave, 90 BPM, slowed down synths, dreamy haze, lo-fi aesthetic, no vocals"
run_surf_video  surf-synth-neon                 356  "neon synthwave, 128 BPM, shimmering arpeggios, fat analog bass, Miami Vice energy, no vocals"

echo ""
echo "=== ALL 40 SURF MUSIC VIDEOS DONE ==="
