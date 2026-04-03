#!/bin/bash
# Cat landscape batch 4 — 10 topic videos, breeds and behaviours

set -e

mkdir -p logs
exec > >(tee -a logs/cat_landscape_batch4.log) 2>&1

echo "========================================"
echo " CAT LANDSCAPE BATCH 4 — 10 topic videos"
echo "========================================"

echo "[1/10] Devon Rex — viral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Devon Rex looks like it was designed by a pixie and the science is wild" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Devon_Rex_cat_202603200559.mp4" \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --render

echo "[2/10] Maine Coon — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Maine Coon is basically a small lion and it knows it" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Giant_cat_on_202603200612.mp4" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

echo "[3/10] Russian Blue — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Russian Blue chooses exactly one human and ignores everyone else forever" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Russian_Blue_cat_202603200552.mp4" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

echo "[4/10] Havana Brown almost extinct — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Havana Brown almost went completely extinct and here is how it survived" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Havana_Brown_cat_202603190449.mp4" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

echo "[5/10] Ocicat wild looks — viral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Ocicat looks exactly like a wild ocelot but has never met one in its life" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Ocicat_crouching_on_202603190449.mp4" \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --render

echo "[6/10] Birman sacred temple cat — documentary"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-documentary --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Birman cat: the sacred temple cat of Burma and its impossible legend" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Birman_cat_gazing_202603200603.mp4" \
  --count-per-town 1 \
  --tts-voice sage \
  --generate-music \
  --render

echo "[7/10] Tonkinese Siamese Burmese cross — comedy"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-comedy --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Tonkinese is what happens when you cross a Siamese with a Burmese and it is a lot" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Tonkinese_cat_greeting_202603200559.mp4" \
  --count-per-town 1 \
  --tts-voice ash \
  --generate-music \
  --render

echo "[8/10] Exotic Shorthair Persian — comedy"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-comedy --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "The Exotic Shorthair is just a Persian that got a normal body and honestly it is incredible" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Exotic_Shorthair_cat_202603200552.mp4" \
  --count-per-town 1 \
  --tts-voice ash \
  --generate-music \
  --render

echo "[9/10] Cats grooming owners — viral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Why cats groom their owners and what it actually says about you" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Cat_grooming_owner's_202603200601.mp4" \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --render

echo "[10/10] Calico cats almost always female — viral"
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "C:/tom/code/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  --mode cat-viral --landscape \
  --target-duration 300 \
  --town cats-landscape \
  --town-display "Why calico cats are almost always female and the genetics are genuinely wild" \
  --primary-clip "/opt/vidcreate/input_videos/cats landscape/Calico_cat_nursing_202603190451.mp4" \
  --count-per-town 1 \
  --tts-voice coral \
  --generate-music \
  --render

echo ""
echo "========================================"
echo " BATCH 4 COMPLETE — all 10 videos done"
echo "========================================"
