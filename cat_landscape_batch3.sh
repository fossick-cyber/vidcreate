#!/bin/bash
# Cat landscape batch 3 — 8 topic videos + 12 countdown videos
# Clips chosen to align with spoken content via --primary-clip

set -e

mkdir -p logs
exec > >(tee -a logs/cat_landscape_batch3.log) 2>&1

echo "========================================"
echo " CAT LANDSCAPE BATCH 3 — 8 topics + 12 countdowns"
echo "========================================"

# ── TOPIC VIDEOS ─────────────────────────────────────────────────────────────

echo "[1/8] Ragdoll goes limp — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Ragdoll cat goes completely limp when you pick it up — here is why" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Ragdoll_cat_flopped_202603200555.mp4" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

echo "[2/8] Sphynx alien cat — viral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Sphynx cat is basically an alien you can legally own" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Sphynx_cat_wearing_202603200552.mp4" \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --render

echo "[3/8] Siamese most demanding — comedy"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-comedy --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Siamese is the world's most demanding cat and it knows it" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Siamese_cat_demanding_202603200609.mp4" \
  --count-per-town 1 \
  --tts-voice ash \
  --generate-music \
  --render

echo "[4/8] Why cats push things off tables — viral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Why cats push things off tables and it is not what you think" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Cat_pushing_glass_202603200555.mp4" \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --render

echo "[5/8] Abyssinian wild cat — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Abyssinian is the closest thing to owning a wild cat" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Abyssinian_cat_sprinting_202603200552.mp4" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

echo "[6/8] Cats stealing things — comedy"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-comedy --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Cats stealing things: a full criminal investigation" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Burmese_cat_stealing_202603200552.mp4" \
  --count-per-town 1 \
  --tts-voice ash \
  --generate-music \
  --render

echo "[7/8] Norwegian Forest Cat Viking winters — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Norwegian Forest Cat survived Viking winters and here is how" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Norwegian_Forest_Cat_202603200552.mp4" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

echo "[8/8] Persian cats react to everything — comedy"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-comedy --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Persian cats react to everything and scientists know why" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Persian_cat_reacts_202603200557.mp4" \
  --count-per-town 1 \
  --tts-voice ash \
  --generate-music \
  --render

echo ""
echo "=== TOPIC VIDEOS DONE. STARTING COUNTDOWNS ==="
echo ""

# ── COUNTDOWN VIDEOS ──────────────────────────────────────────────────────────

echo "[C1/12] Top 5: cats that go completely limp"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "cats that go completely limp when picked up" \
  --countdown-type breeds \
  --countdown-count 5 \
  --countdown-voice coral

echo "[C2/12] Top 7: weirdest things cats steal"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "weirdest things cats steal from their owners" \
  --countdown-type generic \
  --countdown-count 7 \
  --countdown-voice coral

echo "[C3/12] Top 5: most talkative cat breeds"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "most talkative and vocal cat breeds" \
  --countdown-type breeds \
  --countdown-count 5 \
  --countdown-voice coral

echo "[C4/12] Top 7: cat behaviours that look insane but have a real explanation"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "cat behaviours that look insane but have a real scientific explanation" \
  --countdown-type generic \
  --countdown-count 7 \
  --countdown-voice coral

echo "[C5/12] Top 5: cat breeds that follow you everywhere"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "cat breeds that follow their owner everywhere like a shadow" \
  --countdown-type breeds \
  --countdown-count 5 \
  --countdown-voice coral

echo "[C6/12] Top 7: things cats do while you are asleep"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "things cats get up to while you are asleep" \
  --countdown-type generic \
  --countdown-count 7 \
  --countdown-voice coral

echo "[C7/12] Top 5: fluffiest cat breeds"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "fluffiest cat breeds that will cover your house in fur" \
  --countdown-type breeds \
  --countdown-count 5 \
  --countdown-voice coral

echo "[C8/12] Top 10: cat kneading moments ranked by intensity"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "cat breeds that knead the most intensely and why" \
  --countdown-type breeds \
  --countdown-count 10 \
  --countdown-voice coral

echo "[C9/12] Top 5: cats that headbutt the hardest"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "cat breeds that headbutt their owners the most and what it means" \
  --countdown-type breeds \
  --countdown-count 5 \
  --countdown-voice coral

echo "[C10/12] Top 7: things that make cats go completely feral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "things that make cats go completely feral for no obvious reason" \
  --countdown-type generic \
  --countdown-count 7 \
  --countdown-voice coral

echo "[C11/12] Top 5: cats surprisingly good with dogs and kids"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "cat breeds surprisingly good with dogs and young children" \
  --countdown-type breeds \
  --countdown-count 5 \
  --countdown-voice coral

echo "[C12/12] Top 7: sneakiest cat breeds ranked"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "sneakiest most secretive cat breeds ranked" \
  --countdown-type breeds \
  --countdown-count 7 \
  --countdown-voice coral

echo ""
echo "========================================"
echo " BATCH 3 COMPLETE — all 20 videos done"
echo "========================================"
