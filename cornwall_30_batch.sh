#!/bin/bash
# Cornwall Comedy Batch 2 — 30 cheeky Cornish videos, 2 mins each
# Mode: penzance-rude with no-swearing risque voice
# Each video gets unique music from fal.ai
# Output: output/cornwall v2/
#
# Usage:
#   bash cornwall_30_batch.sh > logs/cornwall_30_batch.log 2>&1 &

BASE="D:/video outs/auto/vidcreate"

CHEEKY_VOICE="Warm, cheeky Cornish narrator — flirty, suggestive, and absolutely riddled with double entendres. Everything in Cornwall sounds a bit naughty when you say it right — the narrow lanes, the tight gaps, getting wet, going down to the beach, the cream on top. The narrator knows exactly what they are doing. Never swears — not even mild words — but the innuendo is constant and deliberate. Sounds like a Cornish local who flirts with everyone and everything including the scenery. Pacing: playful and knowing, slow on the suggestive bits, quick when excited."

mkdir -p "$BASE/output/cornwall v2"
mkdir -p "$BASE/logs"

run_cv() {
  local SLUG="$1"
  local SEED="$2"
  local DISPLAY="$3"
  local MUSIC="$4"

  echo ""
  echo "=========================================="
  echo "  [$SLUG] — $DISPLAY"
  echo "  music: $MUSIC"
  echo "=========================================="

  MSYS_NO_PATHCONV=1 docker run --rm \
    --entrypoint bash \
    -e "TOWN_DISPLAY=$DISPLAY" \
    -e "VOICE_DIR=$CHEEKY_VOICE" \
    -e "MUSIC_PROMPT=$MUSIC" \
    -v "$BASE:/opt/vidcreate" \
    vidcreate:latest \
    -c "python3 /opt/vidcreate/vidcreate.py \
      --base-dir /opt/vidcreate \
      --town $SLUG \
      --town-display \"\$TOWN_DISPLAY\" \
      --mode penzance-rude \
      --count-per-town 1 \
      --target-duration 120 \
      --audio-speed 1.0 \
      --generate-music \
      --music-volume 0.07 \
      --seed $SEED \
      --clip-max-duration 8 \
      --audio-instructions \"\$VOICE_DIR\" \
      --music-prompt \"\$MUSIC_PROMPT\" \
      --output-dir /opt/vidcreate/output/cornwall\ v2 \
      --render"
}

# ── BATCH 2: 10 NEW IDEAS ────────────────────────────────────────────────────

run_cv st-just-end-of-the-world        701 "St Just: Where Cornwall Runs Out Of England" \
  "moody post-punk bass and drums, Joy Division vibes, sparse and atmospheric, no vocals"

run_cv priests-cove-worth-the-climb    702 "Priests Cove: 200 Steps Down, 400 Back Up" \
  "epic orchestral climbing music, triumphant horns, adventure score, no vocals"

run_cv train-into-penzance-last-stop   703 "The Train To Penzance: Last Stop, Literally" \
  "gentle train rhythm clickety-clack beat, warm piano over rolling percussion, no vocals"

run_cv lifeboat-heroes-cornwall        704 "Cornwall's Lifeboat Crew: Running Towards The Sea In January" \
  "heroic brass fanfare, military band energy, stirring and proud, no vocals"

run_cv cargo-ship-mounts-bay           705 "There's A Massive Ship And Nobody Seems Concerned" \
  "ominous deep bass drone, slow building tension, submarine movie energy, no vocals"

run_cv hayle-drive-experience          706 "Driving Through Hayle: Blink And You'll Miss It" \
  "breezy 60s surf guitar, Ventures style, twangy and light, no vocals"

run_cv long-rock-cornwall-mystery      707 "Long Rock: Not Long, Not A Rock, Discuss" \
  "quirky marimba and pizzicato strings, playful mystery, Whodunit theme, no vocals"

run_cv motorbikes-penzance-prom        708 "Motorbikes On The Prom: Cornwall's Isle Of Man TT" \
  "roaring rock and roll, AC/DC energy, heavy riff, 130 BPM, no vocals"

run_cv graffiti-cornwall-banksy        709 "Cornish Graffiti: Not Banksy But It's Trying" \
  "underground hip hop beat, boom bap drums, gritty turntable scratches, no vocals"

run_cv bbq-cornwall-optimism           710 "A BBQ In Cornwall: Pure Optimism" \
  "sunny ska, upbeat offbeat guitar, 2 Tone energy, happy and bouncy, no vocals"

# ── BATCH 3: 20 MORE IDEAS ───────────────────────────────────────────────────

run_cv crowlas-nobody-knows            711 "Crowlas: Even Google Maps Sounds Unsure" \
  "confused jazz, atonal piano, wandering melody that never resolves, no vocals"

run_cv roseworthy-dip-rollercoaster    712 "The Roseworthy Dip: Cornwall's Only Theme Park Ride" \
  "fairground waltz organ, carousel music, slightly unhinged, no vocals"

run_cv heamoor-parcel-shop-quest       713 "The Quest For The Parcel Shop: A Hero's Journey" \
  "Lord of the Rings style adventure orchestra, epic quest, hobbit energy, no vocals"

run_cv wherrytown-exists               714 "Wherrytown: Penzance's Neighbour Nobody Mentions" \
  "minimal ambient piano, Erik Satie style, delicate and forgettable on purpose, no vocals"

run_cv newlyn-fishermans-arms-local    715 "The Fisherman's Arms: Where Everyone Knows Your Drink" \
  "warm acoustic blues, bar room feel, slide guitar, whiskey vibes, no vocals"

run_cv newlyn-lighthouse-romantic      716 "Newlyn Lighthouse: Cornwall's Most Romantic Spot" \
  "smooth bossa nova, romantic guitar, warm and seductive, Antonio Carlos Jobim, no vocals"

run_cv sailing-into-newlyn-vibes       717 "Sailing Into Newlyn: Looks Better Than It Smells" \
  "nautical accordion waltz, gentle sway, French cafe maritime, no vocals"

run_cv st-ives-drone-vs-reality        718 "St Ives From A Drone: Don't Show The Car Park" \
  "soaring cinematic strings, drone shot music, vast and beautiful, Hans Zimmer lite, no vocals"

run_cv carbis-bay-drone-paradise       719 "Carbis Bay: Where The G7 Went And Then Left" \
  "smooth jazz sax, Kenny G energy, deliberately over-polished, resort lobby, no vocals"

run_cv gwithian-surfing-locals-only    720 "Gwithian: Where Surfers Pretend They Discovered It" \
  "California surf rock, Dick Dale twangy guitar, 150 BPM, retro beach, no vocals"

run_cv brisons-rocks-middle-of-nowhere 721 "The Brisons: Two Rocks Cornwall Is Weirdly Proud Of" \
  "minimal ambient synth, floating pads, vast empty ocean feeling, no vocals"

run_cv cot-valley-hidden-gem           722 "Cot Valley: The Walk That Forgives Cornwall For The Rain" \
  "gentle Celtic harp, flowing water sounds, pastoral and peaceful, no vocals"

run_cv nanven-stormy-sea-drama         723 "Nanven In A Storm: When Cornwall Stops Being Cute" \
  "dramatic Wagner-style orchestra, storm at sea, crashing cymbals, full power, no vocals"

run_cv cockwells-cornwall-secret       724 "Cockwells: Say The Name Without Laughing" \
  "cheeky burlesque brass, wink-wink trombone, vaudeville energy, playful, no vocals"

run_cv lamorna-cove-artists            725 "Lamorna: Where Artists Go To Feel Feelings" \
  "impressionist piano, Debussy style, dreamy arpeggios, watercolour vibes, no vocals"

run_cv gollowan-walk-festival          726 "Gollowan: The Festival Nobody Can Spell" \
  "carnival samba drums, Brazilian percussion, festive chaos, 120 BPM, no vocals"

run_cv lanner-village-tour             727 "Lanner: A Complete Tour In 45 Seconds" \
  "speed metal blast beat, absurdly fast thrash, 200 BPM, over in seconds, no vocals"

run_cv gear-pole-explained             728 "The Gear Pole: Nobody Knows What It Is" \
  "mysterious theremin and strings, X-Files energy, unsettling curiosity, no vocals"

run_cv swimming-rain-cornwall-mental   729 "Swimming In The Rain: Certification Required" \
  "tense thriller piano, single repeated note building, Hitchcock suspense, no vocals"

run_cv watching-sunset-brisons         730 "Watching The Sunset: Cornwall's Free Therapy" \
  "warm Balearic chillout, deep pads, golden sunset synths, peaceful, 90 BPM, no vocals"

echo ""
echo "=== ALL 30 CORNWALL BATCH 2 VIDEOS DONE ==="
