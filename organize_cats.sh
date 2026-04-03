#!/usr/bin/env bash
# cats_batch.sh
# Generates all cat group videos from the flat "cats normal" input folder.
# No files are copied — clips are filtered by filename pattern at render time.
#
# Usage (inside Docker):
#   bash /opt/vidcreate/cats_batch.sh
#
# Or on Windows Git Bash pointing at the container:
#   MSYS_NO_PATHCONV=1 docker run --rm \
#     -v "C:/tom/code/vidcreate:/opt/vidcreate" \
#     vidcreate:latest bash /opt/vidcreate/organize_cats.sh

BASE="${BASE:-/opt/vidcreate}"
TOWN="cats normal"
OUTPUT="$BASE/output/cats normal"
SCRIPT="$BASE/vidcreate.py"

run_group() {
    local display="$1"
    local filter="$2"
    local music_prompt="$3"
    echo ""
    echo "=== $display ==="
    python3 "$SCRIPT" --mode simple-cut --town "$TOWN" --town-display "$display" --clip-filter "$filter" --render --music-only --music-prompt "$music_prompt" --output-dir "$OUTPUT" --cut-max-duration 6 --cut-to-beat --keep-clip-audio
}

# ── BREED SPOTLIGHTS ──────────────────────────────────────────────────────────

run_group "Siamese Cats" \
    "Siamese_cat_mewing,Siamese_cat_chirping,Siamese_cat_batting,Siamese_cat_sitting,Siamese_and_Persian" \
    "Mysterious oriental-inspired instrumental, 90 BPM, pentatonic koto and plucked strings, delicate bells, minor key, cinematic and elegant, slow-building tension, dry reverb, no percussion, no drums, no vocals, 44100hz stereo"

run_group "Bengal Cats" \
    "Bengal_cat_leaping,Bengal_cat_stalking,Bengal_cat_splashing,Bengal_cat_sitting,Bengal_kitten_tumbling" \
    "Energetic tribal percussion with djembe and bongo, 128 BPM, pulsing rhythm, jungle atmosphere, driving bass, short staccato brass stabs, wild and primal energy, tight mix, no melody, no vocals, 44100hz stereo"

run_group "Ragdoll Cats" \
    "Ragdoll_cat_petted,Ragdoll_cat_pawing,Ragdoll_cat_carried,Ragdoll_kitten_rolling" \
    "Gentle solo acoustic piano in C major, 72 BPM, soft pedal sustain, warm and tender, simple melodic phrases with long rests, intimate room reverb, lullaby-like, no bass, no drums, no vocals, 44100hz stereo"

run_group "Scottish Fold and Norwegian Forest" \
    "Scottish_Fold_cat,Norwegian_Forest_Cat" \
    "Celtic folk acoustic guitar and fiddle, 104 BPM, warm major key, light fingerpicked arpeggios, gentle reel rhythm, fireside atmosphere, soft bodhrán pulse, characterful and cosy, no vocals, 44100hz stereo"

run_group "Abyssinian Cats" \
    "Abyssinian_cat_chasing,Abyssinian_cat_walking,Abyssinian_cat_watching,Abyssinian_cat_on" \
    "East African marimba and kalimba, 118 BPM, bright and percussive, repeating rhythmic patterns, curious and energetic, light shaker groove, major pentatonic melody, no bass, no vocals, 44100hz stereo"

run_group "Sphynx Cats" \
    "Sphynx_cat_eating,Sphynx_cat_sitting,Sphynx_cat_snuggling" \
    "Quirky minimalist electronic, 95 BPM, Moog synthesizer arpeggios, staccato pluck bass, odd time signature, playful glitchy bleeps, dry mix, slightly eerie but fun, no guitars, no vocals, 44100hz stereo"

run_group "Rex Breeds" \
    "Cornish_Rex_cat,Devon_Rex_cat" \
    "Light whimsical pizzicato strings and glockenspiel, 110 BPM, C major, bouncy and playful, toy orchestra feel, staccato melody, bright and airy production, short reverb tail, no drums, no vocals, 44100hz stereo"

run_group "Persian and Himalayan Cats" \
    "Persian_cat_getting,Persian_cat_sitting,Persian_cat_sleeping,Himalayan_cat_lying,Himalayan_cat_on" \
    "Slow regal solo piano with light string quartet, 58 BPM, Db major, long legato phrases, classical romantic style, unhurried and luxurious, soft hall reverb, no percussion, no bass, no vocals, 44100hz stereo"

run_group "Chartreux Ocicat and Russian Blue" \
    "Chartreux_cat,Ocicat_investigating,Ocicat_sniffing,Russian_Blue_cat" \
    "Late-night jazz trio, upright bass and brushed snare with muted trumpet, 88 BPM, minor swing, sophisticated and cool, intimate club reverb, walking bass line, smoky atmosphere, no piano, no vocals, 44100hz stereo"

run_group "Siberian and Birman" \
    "Siberian_cat,Birman_cat" \
    "Soft Nordic folk with acoustic guitar and flute, 80 BPM, D major, gentle fingerpicking, pastoral and warm, long melodic phrases, light room reverb, peaceful and unhurried, no drums, no electric instruments, no vocals, 44100hz stereo"

run_group "Maine Coon" \
    "Maine_Coon_cat,Two_Maine_Coon,A_realistic_Maine" \
    "Majestic orchestral strings and French horn, 76 BPM, D major, sweeping cinematic phrases, grand and noble, full ensemble swell, large hall reverb, heroic energy, no percussion, no vocals, 44100hz stereo"

# ── ACTIVITY / THEMED ─────────────────────────────────────────────────────────

run_group "Kittens" \
    "Kitten_climbing,Kitten_playing,Kitten_tumbling,Bengal_kitten_tumbling,Ragdoll_kitten_rolling" \
    "Playful music box with glockenspiel and light pizzicato strings, 120 BPM, C major, staccato bouncy rhythm, childlike and whimsical, toy piano accents, bright sparkly highs, no bass, no drums, no vocals, 44100hz stereo"

run_group "Cat Hunters" \
    "Bengal_cat_stalking,Abyssinian_cat_chasing,Cat_stalking_moth,Cat_watching_butterfly,Cat_patting_goldfish,Cat_jumping,Somali_cat_catching,Tortoiseshell_cat_jumping" \
    "Tense cinematic underscore, 100 BPM, low staccato strings and ticking hi-hat, building suspense, predatory energy, dry close mix, sparse brass hits, minor key, sudden silences for impact, no melody, no vocals, 44100hz stereo"

run_group "Cats and Water" \
    "Bengal_cat_splashing,Cat_drinking_water" \
    "Ambient piano with water droplet percussion, 70 BPM, slow arpeggiated chords in F major, peaceful and meditative, soft reverb tail, gentle and flowing, sparse notes with long sustain, no drums, no bass, no vocals, 44100hz stereo"

run_group "Vocal Cats" \
    "Siamese_cat_mewing,Siamese_cat_chirping,Siamese_cat_batting" \
    "Playful bebop jazz with muted trumpet and walking upright bass, 132 BPM, swinging and conversational, lively call-and-response phrases, tight brushed kit, bright and witty, club reverb, no piano, no vocals, 44100hz stereo"

run_group "The Loaf Life" \
    "Tabby_cat_loafing,Persian_cat_sleeping,Himalayan_cat_lying,Cat_sitting_in,Cat_sitting_by,Burmese_cat_rolling" \
    "Lo-fi hip-hop instrumental, 75 BPM, warm vinyl crackle, mellow Rhodes piano chords, soft boom bap drums, dusty sample feel, lazy and hazy, light reverb, G major, no bass drops, no vocals, 44100hz stereo"

run_group "Biscuit Makers" \
    "Birman_cat_kneading,Burmese_cat_kneading,Ragdoll_cat_pawing" \
    "Cosy acoustic fingerpicking guitar, 84 BPM, G major, gentle alternating bass and melody, warm and soothing, intimate cottage feel, light room reverb, slow and rhythmic, no drums, no strings, no vocals, 44100hz stereo"

run_group "Everyday Cat Moments" \
    "Cat_being_weighed,Cat_jumping_on,Cat_patting_goldfish,Tonkinese_cat_opening,Ginger_cat_getting" \
    "Upbeat quirky ukulele with light xylophone, 116 BPM, C major, cheerful and domestic, staccato chord strums, bouncy feel, bright and warm production, light reverb, no drums, no bass, no vocals, 44100hz stereo"

run_group "Tabbies and Calico" \
    "Brown_tabby_cat,Orange_tabby_cat,Tabby_cat_loafing,Tabby_cat_scratching,Calico_cat_walking,White_ginger_cat" \
    "Warm indie folk acoustic guitar and light tambourine, 96 BPM, G major, strummed open chords, sunny and homely, relaxed groove, natural room sound, no overdubs, no bass, no vocals, 44100hz stereo"

echo ""
echo "All done. Videos in: $OUTPUT"
