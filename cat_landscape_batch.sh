#!/bin/bash
# Cat landscape YouTube batch — 20 topic videos + 20 countdown videos
# All landscape 16:9, gpt-4o-tts voices (no mini)
# Run from Windows with: bash cat_landscape_batch.sh

set -e

BASE_CMD="MSYS_NO_PATHCONV=1 docker run --rm -v \"C:/tom/code/vidcreate:/opt/vidcreate\" vidcreate:latest"

echo "========================================"
echo " CAT LANDSCAPE BATCH — 40 VIDEOS TOTAL"
echo " 20 topic videos (5 min) + 20 countdowns (2-3 min)"
echo "========================================"

# ── TOPIC VIDEOS (5 minutes, cat-documentary / cat-comedy / cat-viral) ─────────

echo ""
echo "=== TOPIC VIDEOS (1/20) ==="

# 1. Documentary: Scottish Fold controversy
echo "[1/20] Scottish Fold Cats — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Scottish Fold cats" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

# 2. Documentary: Norwegian Forest Cat history
echo "[2/20] Norwegian Forest Cat — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Norwegian Forest Cat: Viking companion for a thousand years" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

# 3. Documentary: Bengal cats wild ancestry
echo "[3/20] Bengal Cats — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Bengal cats and their wild leopard ancestry" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

# 4. Documentary: Somali cat rare breed spotlight
echo "[4/20] Somali Cat — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Somali cat: the breed most people have never heard of" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

# 5. Documentary: why cats knead
echo "[5/20] Why Cats Knead — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Why cats knead: the science behind the behaviour" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

# 6. Documentary: how wild cats became house cats
echo "[6/20] Wild Cats to House Cats — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "How wild cats became house cats: 10,000 years of domestication" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

# 7. Documentary: Savannah cats
echo "[7/20] Savannah Cats — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Savannah cats: the wild serval hybrid you can actually own" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

# 8. Documentary: Siamese ancient history
echo "[8/20] Siamese Cats — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Siamese cat: ancient royal breed of Thailand" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

# 9. Comedy: cats running schemes
echo "[9/20] Cats Running Schemes — comedy"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-comedy --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Why your cat is definitely running some kind of scheme" \
  --count-per-town 1 \
  --tts-voice ash \
  --generate-music \
  --render

# 10. Comedy: cats that think they're dogs
echo "[10/20] Cats That Think They're Dogs — comedy"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-comedy --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Cats that think they are dogs: the evidence" \
  --count-per-town 1 \
  --tts-voice ash \
  --generate-music \
  --render

# 11. Comedy: everything cats do that makes no sense
echo "[11/20] Everything Cats Do That Makes No Sense — comedy"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-comedy --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Everything cats do that makes absolutely no sense" \
  --count-per-town 1 \
  --tts-voice ash \
  --generate-music \
  --render

# 12. Comedy: Bengal cats chaos
echo "[12/20] Bengal Cat Chaos — comedy"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-comedy --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Bengal cats: a comprehensive guide to domestic chaos" \
  --count-per-town 1 \
  --tts-voice ash \
  --generate-music \
  --render

# 13. Comedy: Scottish Fold perpetually disappointed
echo "[13/20] Scottish Folds Permanently Disappointed — comedy"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-comedy --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Why Scottish Fold cats look permanently disappointed in you" \
  --count-per-town 1 \
  --tts-voice ash \
  --generate-music \
  --render

# 14. Comedy: Persian cats doing nothing
echo "[14/20] Persian Cats Doing Nothing — comedy"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-comedy --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Persian cats and the art of doing absolutely nothing at all" \
  --count-per-town 1 \
  --tts-voice ash \
  --generate-music \
  --render

# 15. Viral: cats that swim
echo "[15/20] Cats That Swim — viral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Cat breeds that actually love water and choose to swim" \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --render

# 16. Viral: cats basically leopards
echo "[16/20] Cats Basically Leopards — viral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "This cat breed is technically descended from a wild leopard" \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --render

# 17. Viral: secret language of cats
echo "[17/20] Secret Language of Cats — viral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The secret language of cats: every behaviour decoded" \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --render

# 18. Viral: why cats bring dead things
echo "[18/20] Why Cats Bring You Dead Things — viral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Why cats bring you dead things: the real reason" \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --render

# 19. Viral: most expensive cat breeds
echo "[19/20] Most Expensive Cat Breeds — viral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The most expensive cat breeds in the world and why they cost that much" \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --render

# 20. Viral: cats on skateboards and bikes
echo "[20/20] Cats On Skateboards and Bikes — viral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Cats that ride skateboards and bicycles: the science of cat balance and daring" \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --render

echo ""
echo "=== TOPIC VIDEOS DONE. STARTING COUNTDOWNS ==="
echo ""

# ── COUNTDOWN VIDEOS (2-3 mins, landscape) ─────────────────────────────────────

# 1. Breeds — lazy people
echo "[C1/20] Countdown: lazy people"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "lazy people" \
  --countdown-type breeds \
  --countdown-voice coral

# 2. Breeds — apartments
echo "[C2/20] Countdown: apartments"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "people living in apartments" \
  --countdown-type breeds \
  --countdown-voice coral

# 3. Breeds — first-time owners
echo "[C3/20] Countdown: first-time owners"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "first-time cat owners" \
  --countdown-type breeds \
  --countdown-voice coral

# 4. Breeds — families with kids
echo "[C4/20] Countdown: families with kids"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "families with young children" \
  --countdown-type breeds \
  --countdown-voice coral

# 5. Breeds — active people
echo "[C5/20] Countdown: active people"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "active people who want an adventurous cat" \
  --countdown-type breeds \
  --countdown-voice coral

# 6. Breeds — working from home
echo "[C6/20] Countdown: working from home"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "people who work from home" \
  --countdown-type breeds \
  --countdown-voice coral

# 7. Breeds — most affectionate
echo "[C7/20] Countdown: most affectionate"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "most affectionate and cuddly" \
  --countdown-type breeds \
  --countdown-voice coral

# 8. Breeds — most beautiful
echo "[C8/20] Countdown: most beautiful"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "most beautiful and striking appearance" \
  --countdown-type breeds \
  --countdown-voice coral

# 9. Breeds — most energetic
echo "[C9/20] Countdown: most energetic"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "most energetic and will destroy your house" \
  --countdown-type breeds \
  --countdown-voice coral

# 10. Breeds — exotic and rare
echo "[C10/20] Countdown: exotic and rare"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "exotic and rare breeds most people have never heard of" \
  --countdown-type breeds \
  --countdown-voice coral

# 11. Generic — weird cat behaviours
echo "[C11/20] Countdown: weird behaviours"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "weirdest cat behaviours and what they actually mean" \
  --countdown-type generic \
  --countdown-voice coral

# 12. Generic — reasons cats are better than dogs
echo "[C12/20] Countdown: cats better than dogs"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "reasons cats are better than dogs (sorry dog people)" \
  --countdown-type generic \
  --countdown-voice coral

# 13. Generic — things cats do that drive owners crazy
echo "[C13/20] Countdown: things that drive owners crazy"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "things cats do that drive their owners completely insane" \
  --countdown-type generic \
  --countdown-voice coral

# 14. Generic — signs your cat loves you
echo "[C14/20] Countdown: signs your cat loves you"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "signs your cat actually loves you" \
  --countdown-type generic \
  --countdown-voice coral

# 15. Generic — signs your cat is plotting against you
echo "[C15/20] Countdown: cat plotting against you"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "signs your cat is definitely plotting against you" \
  --countdown-type generic \
  --countdown-voice coral

# 16. Generic — cat sleep facts
echo "[C16/20] Countdown: why cats sleep so much"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "reasons cats sleep 16 hours a day" \
  --countdown-type generic \
  --countdown-voice coral

# 17. Generic — things humans do that cats hate
echo "[C17/20] Countdown: things humans do that cats hate"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "things humans do that cats absolutely hate" \
  --countdown-type generic \
  --countdown-voice coral

# 18. Generic — cat myths debunked
echo "[C18/20] Countdown: cat myths debunked"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "cat myths that are completely and utterly wrong" \
  --countdown-type generic \
  --countdown-voice coral

# 19. Breeds — cats that act like dogs
echo "[C19/20] Countdown: cats that act like dogs"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "cats that act just like dogs" \
  --countdown-type breeds \
  --countdown-voice coral

# 20. Generic — incredible cat facts
echo "[C20/20] Countdown: incredible cat facts"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode countdown --landscape \
  --countdown-topic "incredible cat facts that will blow your mind" \
  --countdown-type generic \
  --countdown-voice coral

echo ""
echo "========================================"
echo " ALL 40 VIDEOS COMPLETE"
echo "========================================"
