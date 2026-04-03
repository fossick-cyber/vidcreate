#!/bin/bash
# cats_full_batch.sh
# Generates 100 cat TikTok-style music videos using the cat-music mode.
# Each video uses a unique concept as the --town-display so the AI knows
# what clips to pick and what music to generate.
# Output goes to output/cats-<slug>/ folders, then consolidated into output/cats/

CATS="input_videos/cats"
PRIMARY_CLIP="$CATS/A_black_and_202603171913.mp4"

run_video() {
  local town="$1"
  local display="$2"
  local title="$display"

  MSYS_NO_PATHCONV=1 docker run --rm \
    -v "C:/tom/code/vidcreate:/opt/vidcreate" \
    vidcreate:latest \
    --mode cat-music \
    --render \
    --music-only \
    --generate-music \
    --target-duration 30 \
    --primary-clip "$PRIMARY_CLIP" \
    --background-dir "$CATS" \
    --town-display "$display" \
    --town "$town" \
    --count-per-town 1 \
    --batch-size 1 \
  && echo "✓ Done: $title" \
  || echo "✗ FAILED: $title — continuing"
}

echo "=== Cats Full Batch — 100 videos ==="
echo ""

# ── CUTE & SWEET (1-20) ────────────────────────────────────────────────────────
run_video "good-morning-stretches"      "Good morning stretches — cats waking up and stretching"
run_video "biscuit-time"                "Biscuit time — cats kneading"
run_video "slow-blink-club"             "Slow blink club — cats doing slow blinks"
run_video "perfect-loaf-position"       "Perfect loaf position — cats sitting in loaf position"
run_video "kitten-yawns"                "Kitten yawns compilation"
run_video "newborn-kitten-napping"      "Newborn kitten napping"
run_video "kitten-meets-mirror"         "Kitten meets the mirror for the first time"
run_video "tiny-kitten-sneezes"         "Tiny kitten sneezes compilation"
run_video "falling-asleep-slowly"       "Falling asleep slowly — cats losing the battle with sleep"
run_video "two-kittens-sleeping"        "Two kittens sleeping together"
run_video "orange-cats-being-orange"    "Orange cats being orange cats"
run_video "ragdoll-goes-floppy"         "Ragdoll cat goes completely floppy"
run_video "fluffy-persian-perfection"   "Fluffy Persian cat perfection"
run_video "maine-coon-majesty"          "Maine Coon majesty"
run_video "scottish-fold-stare"         "Scottish Fold cat stare"
run_video "norwegian-forest-cat"        "Norwegian Forest Cat in its element"
run_video "siamese-sass"                "Siamese cat sass and attitude"
run_video "bengal-wild-side"            "Bengal cat wild side"
run_video "sphynx-cat-weirdos"          "Sphynx cat weirdos"
run_video "abyssinian-curiosity"        "Abyssinian cat curiosity"

# ── FUNNY / CHARACTER (21-40) ──────────────────────────────────────────────────
run_video "cat-crime-scene"             "Cat crime scene investigation"
run_video "the-heist"                   "The heist — cats planning and executing a heist"
run_video "mafia-boss-cat"              "Mafia boss cat"
run_video "gangster-cat-plots"          "Gangster cat plots"
run_video "ninja-cat-stealth"           "Ninja cat stealth mode"
run_video "pirate-cat-on-deck"          "Pirate cat on deck"
run_video "cyberpunk-cat-patrol"        "Cyberpunk cat night patrol"
run_video "hip-hop-cats"                "Hip hop cats"
run_video "viking-ginger-cat"           "Viking ginger cat adventures"
run_video "cat-ceo-meetings"            "Cat CEO chairing meetings"
run_video "tuxedo-cat-bouncer"          "Tuxedo cat bouncer on duty"
run_video "white-cat-dj"                "White cat DJ set"
run_video "cat-driving"                 "Cat driving compilation"
run_video "cat-typing-seriously"        "Cat typing very seriously"
run_video "black-cat-streets"           "Black cat running the streets"
run_video "cats-selling-things"         "Cats selling things"
run_video "persian-cat-judging"         "Persian cat judging everything"
run_video "siamese-speed-reading"       "Siamese cat speed reading"
run_video "cat-sentencing"              "Cat sentencing defendants in court"
run_video "cat-heist-crew"              "Cat heist crew assembled"

# ── BREED SPOTLIGHTS (41-50) ───────────────────────────────────────────────────
run_video "everything-maine-coon"       "Everything Maine Coon — breed spotlight"
run_video "ragdoll-appreciation"        "Ragdoll cat appreciation"
run_video "russian-blue-elegance"       "Russian Blue quiet elegance"
run_video "calico-chaos"                "Calico cat chaos"
run_video "tortoiseshell-magic"         "Tortoiseshell cat magic"
run_video "british-shorthair-chonk"     "British Shorthair chonk appreciation"
run_video "burmese-cat-day"             "Burmese cat day"
run_video "persian-floof-30s"           "Persian cat floof — 30 seconds of maximum floof"
run_video "tabby-everyday-life"         "Tabby cat everyday life"
run_video "ginger-tabby-summer"         "Ginger tabby summer vibes"

# ── TINY KITTEN CONTENT (51-60) ────────────────────────────────────────────────
run_video "tiny-kittens-pile"           "Adorable tiny kittens pile"
run_video "kitten-peering-over"         "Kitten peering over edges of things"
run_video "kitten-sitting-in-things"    "Kitten sitting in things"
run_video "kitten-paw-patrol"           "Kitten paw patrol"
run_video "kitten-unraveling-yarn"      "Kitten unraveling yarn"
run_video "kitten-encounters-mirror"    "Kitten encounters mirror"
run_video "two-kittens-playfight"       "Two kittens play fighting"
run_video "kitten-learning-world"       "Kitten learning the world"
run_video "persian-kitten-extreme"      "Persian kitten extreme floof"
run_video "fluffy-kitten-slow-motion"   "Fluffy kitten pawing in slow motion"

# ── ACTION & ENERGY (61-70) ────────────────────────────────────────────────────
run_video "bengal-pounce"               "Bengal cat pounce compilation"
run_video "bengal-zoomies"              "Bengal cat zoomies"
run_video "black-cat-full-sprint"       "Black cat full sprint"
run_video "ginger-cat-stalking"         "Ginger cat stalking mode"
run_video "cats-batting-things"         "Cats batting things off tables"
run_video "young-cat-chasing"           "Young cat chasing everything"
run_video "tabby-jumping-parkour"       "Tabby cat jumping parkour"
run_video "cat-acrobatics"              "Cat acrobatics and flipping"
run_video "tabby-cat-breakout"          "Tabby cat escaping — the breakout"
run_video "cats-hunting-mode"           "Cats in hunting mode"

# ── COSY / AESTHETIC (71-80) ───────────────────────────────────────────────────
run_video "grey-cat-perfect-circle"     "Grey cat curled into a perfect circle"
run_video "cats-watching-windows"       "Cats watching the world from windows"
run_video "orange-cat-kneading-bread"   "Orange cat kneading bread"
run_video "tortoiseshell-asleep-warm"   "Tortoiseshell cat asleep — warm colour palette"
run_video "black-cat-mysterious"        "Black cat under things — mysterious aesthetic"
run_video "fluffy-cat-watching-rain"    "Fluffy cat watching the rain"
run_video "senior-cat-eating"           "Senior cat eating with dignity"
run_video "persian-sleeping-soft"       "Persian cat sleeping — maximum softness"
run_video "elderly-orange-wisdom"       "Elderly orange cat wisdom"
run_video "cats-in-boxes"               "Cats in boxes — the sacred tradition"

# ── THEMED / CONCEPT (81-90) ───────────────────────────────────────────────────
run_video "cats-think-they-are-dogs"    "Cats who think they are dogs"
run_video "staring-contest-cats"        "Staring contest — cats"
run_video "cat-crimes-today"            "Cat crimes committed today"
run_video "cats-fascinated-by-things"   "Things cats are fascinated by"
run_video "cats-dressed-up"             "Cats dressed for the occasion"
run_video "cats-working-from-home"      "Cats working from home"
run_video "cats-forgot-they-were-cats"  "Cats who forgot they were cats"
run_video "cats-and-reflections"        "Cats and their reflections"
run_video "cats-run-the-house"          "Cats who run the house"
run_video "suspiciously-fluffy"         "Suspiciously fluffy suspects"

# ── COLOUR / AESTHETIC EDITS (91-100) ─────────────────────────────────────────
run_video "only-black-cats"             "Only black cats — dark moody aesthetic"
run_video "only-ginger-cats"            "Only ginger cats — warm summer aesthetic"
run_video "only-white-cats"             "Only white cats — clean dreamy aesthetic"
run_video "only-grey-cats"              "Only grey cats — cool chill aesthetic"
run_video "tuxedo-cats-jazz"            "Tuxedo cats — jazz aesthetic"
run_video "every-cat-colour-rainbow"    "Every cat colour — rainbow compilation"
run_video "chonky-cats"                 "Chonky cats appreciation"
run_video "tiny-kitten-vs-maine-coon"   "Tiny kitten vs massive Maine Coon"
run_video "sleepy-cat-faces"            "Sleepy cat faces close up"
run_video "ultimate-cat-compilation"    "The ultimate cat compilation — best of the best"

echo ""
echo "=========================================="
echo "All 100 videos complete."
echo "=========================================="

# ── CONSOLIDATION ──────────────────────────────────────────────────────────────
echo ""
echo "Consolidating outputs into output/cats/ ..."

MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  --entrypoint bash \
  vidcreate:latest -c "
    mkdir -p /opt/vidcreate/output/cats
    for dir in /opt/vidcreate/output/cats-*/; do
      [ -d \"\$dir\" ] || continue
      cp -v \"\$dir\"*.mp4 /opt/vidcreate/output/cats/ 2>/dev/null || true
      cp -v \"\$dir\"*.txt /opt/vidcreate/output/cats/ 2>/dev/null || true
    done
    echo 'Consolidation done.'
  "

echo ""
echo "=========================================="
echo "Cats batch fully complete. Files in output/cats/"
echo "=========================================="
