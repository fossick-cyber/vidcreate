# VidCreate

A video factory for generating short-form TikTok-style portrait videos (9:16) from footage folders, using OpenAI for scripting and narration and FFmpeg for rendering.

Run via Docker on Windows:
```bash
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "D:/video outs/auto/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  [options]
```

---

## Folder Structure

```
/opt/vidcreate/
  input_videos/         # Source footage — subfolders become subjects
    lagos/
    african food/
      background/       # Cutaway clips used with --primary-clip
    nigeria/
  output/               # Rendered MP4s saved here by subject
  audio/                # TTS audio files (cached)
  manifests/            # AI-generated video scripts (cached JSON)
  temp/                 # Intermediate FFmpeg segments (auto-cleaned)
  subtitles/            # SRT files
  env.sh                # API keys
```

---

## env.sh (API Keys)

```bash
OPENAI_API_KEY="..."
OPENAI_TEXT_MODEL="gpt-4.1-mini"
OPENAI_TTS_MODEL="gpt-4o-mini-tts"
OPENAI_TTS_VOICE="marin"

GOOGLE_API_KEY="..."          # for veo_create.py only

RUNPOD_API_KEY="..."          # for image/video generation scenes
RUNPOD_ENDPOINT_ID="..."
RUNPOD_IMAGE_MODEL="seedream"
```

---

## vidcreate.py — Options

### Core

| Option | Default | Description |
|--------|---------|-------------|
| `--base-dir` | `/opt/vidcreate` | Working directory root |
| `--town` | _(all)_ | Process only this subject slug, e.g. `penzance`, `lagos` |
| `--count-per-town` | `20` | Number of videos to generate per subject |
| `--render` | off | Render MP4s with FFmpeg (without this, only manifests are generated) |
| `--dry-run` | off | Generate manifests only — no audio, no video |
| `--batch-size` | `4` | How many video concepts to request from OpenAI per API call |
| `--seed` | `42` | Random seed for clip selection |

### Modes

| Option | Default | Description |
|--------|---------|-------------|
| `--mode` | `uk-comedy` | Video generation style. See modes below. |

**Available modes:**

| Mode | Description | Voice style |
|------|-------------|-------------|
| `uk-comedy` | Affectionate, witty, occasionally surreal Cornish/UK humour | Warm Cornish accent |
| `uk-posh-sarcastic` | Deadpan, world-weary upper-class English narrator. Think David Attenborough narrating minor inconveniences | Posh RP, clipped, no exclamation marks |
| `lagos-comedy` | Sharp, sarcastic observational comedy about Lagos life — traffic, hustle, danfo, NEPA | Fast-talking Lagos English, dry wit |
| `africa-stories` | Warm, respectful documentary-style storytelling about African places and people | Nigerian English, measured storytelling |
| `africa-ghost-stories` | Slow-burn horror rooted in African folklore. All scenes are AI-generated images. | Elder by a fire, West African accent |
| `nigerian-pidgin-food` | Enthusiastic Nigerian Pidgin narration about a specific food. Uses `primary`/`stock` scene types. | Warm Lagos food lover, authentic Pidgin |

### Audio / Voice

| Option | Default | Description |
|--------|---------|-------------|
| `--tts-voice` | `$OPENAI_TTS_VOICE` | Override TTS voice. Good options: `fable` (posh British), `onyx` (deep), `nova`, `shimmer` |
| `--audio-instructions` | _(from mode)_ | Override the speaking style prompt sent to TTS |
| `--audio-speed` | `1.0` | Speed multiplier for narration. `1.2` = 20% faster |

### Video Duration

| Option | Default | Description |
|--------|---------|-------------|
| `--target-duration` | `90` | Target video length in seconds. Scales scene count automatically |

### Primary Clip Mode

Used when you want one specific hero clip featured throughout, with other clips filling the gaps (e.g. one food item, one driving video).

| Option | Default | Description |
|--------|---------|-------------|
| `--primary-clip` | _(none)_ | Path to the hero clip. Used for `visual_type: primary` scenes |
| `--background-dir` | _(parent/background)_ | Folder of cutaway clips for `stock` scenes. Defaults to a `background/` subfolder next to the primary clip |
| `--primary-clip-max-offset` | `0` | Each video starts the primary clip at a random point between 0 and this many seconds. Great for making multiple videos from one long clip feel different |

When using `--primary-clip`, also set `--town <name>` to control the output folder name (otherwise it derives one from the filename).

### AI Image / Video Generation (RunPod)

| Option | Default | Description |
|--------|---------|-------------|
| `--generate-images` | off | Call RunPod to generate still images for `image` scene types |
| `--max-images-per-video` | `3` | Max AI images per video |
| `--generate-videos` | off | Call RunPod Pruna to generate AI video clips |
| `--max-videos-per-video` | `12` | Max AI video scenes per video |
| `--video-duration` | `5` | Duration of each AI video scene in seconds (`5`, `8`, or `10`) |
| `--mixed-mode` | off | First N scenes use AI video, rest use stock footage |
| `--mixed-mode-videos` | `2` | How many scenes get AI video in mixed mode |

---

## Example Commands

### Basic — funny Cornwall videos from all input_videos footage
```bash
python3 vidcreate.py --base-dir /opt/vidcreate --render
```

### Single town — 1 sarcastic 3-minute Mousehole video, posh voice
```bash
python3 vidcreate.py \
  --base-dir /opt/vidcreate \
  --town mousehole \
  --mode uk-posh-sarcastic \
  --count-per-town 1 \
  --target-duration 180 \
  --tts-voice fable \
  --render
```

### Primary clip — 20 sarcastic Penzance videos, each starting at a different point
```bash
python3 vidcreate.py \
  --base-dir /opt/vidcreate \
  --primary-clip /opt/vidcreate/input_videos/Penzance.mp4 \
  --background-dir /opt/vidcreate/input_videos \
  --town penzance \
  --mode uk-posh-sarcastic \
  --count-per-town 20 \
  --primary-clip-max-offset 90 \
  --tts-voice fable \
  --render
```

### Lagos comedy — topic-specific video per clip, 1.2x speed
```bash
python3 vidcreate.py \
  --base-dir /opt/vidcreate \
  --primary-clip /opt/vidcreate/input_videos/lagos/Yellow_danfo_bus_lagos_traffic_8633d60847.mp4 \
  --background-dir /opt/vidcreate/input_videos/lagos \
  --town lagos \
  --mode lagos-comedy \
  --count-per-town 1 \
  --audio-speed 1.2 \
  --render
```

### Nigeria Africa stories — 10 videos
```bash
python3 vidcreate.py \
  --base-dir /opt/vidcreate \
  --town nigeria \
  --mode africa-stories \
  --count-per-town 10 \
  --render
```

---

## Batch Scripts

### food_batch.sh
Runs one 60-second Nigerian Pidgin food video per clip in `input_videos/african food/`, using clips from `input_videos/african food/background/` as cutaways. All outputs go to `output/african-food/`.

```bash
MSYS_NO_PATHCONV=1 docker run --rm \
  --entrypoint bash \
  -v "D:/video outs/auto/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  -c "sed 's/\r//' /opt/vidcreate/food_batch.sh | bash"
```

### lagos_batch.sh
Runs one 90-second Lagos comedy video per clip in `input_videos/lagos/`, using other Lagos clips as background. All outputs go to `output/lagos/`.

```bash
MSYS_NO_PATHCONV=1 docker run --rm \
  --entrypoint bash \
  -v "D:/video outs/auto/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  -c "sed 's/\r//' /opt/vidcreate/lagos_batch.sh | bash"
```

---

## Other Scripts

### veo_create.py — Generate AI videos via Google Veo API
Uses OpenAI to generate prompts, then submits them to Google Veo to create new AI footage.

```bash
python3 veo_create.py \
  --topic "Cornwall fishing villages" \
  --count 20 \
  --aspect-ratio 9:16 \
  --duration 8 \
  --output-dir ./veo_output
```

| Option | Default | Description |
|--------|---------|-------------|
| `--topic` | _(required)_ | Topic for video generation |
| `--count` | `20` | Number of videos to generate |
| `--output-dir` | `./veo_output` | Output folder |
| `--aspect-ratio` | `9:16` | `9:16` portrait or `16:9` landscape |
| `--duration` | `8` | Clip duration in seconds (`5`, `6`, `7`, or `8`) |
| `--prompts-only` | off | Generate and print prompts only, don't call Veo |

Requires: `OPENAI_API_KEY` + `GOOGLE_API_KEY` in `env.sh`.

### flow_create.py — Generate videos via Google Flow (browser automation)
Drives your Chrome browser to submit prompts to Google Flow and download results.

```bash
python3 flow_create.py \
  --topic "Lagos Market Nigeria" \
  --count 5 \
  --output-dir ./flow_videos
```

Requires Chrome to be fully closed before running. Uses your existing Chrome login session.

---

## Docker

### Build
```bash
cd "D:/video outs/auto/vidcreate"
docker build -t vidcreate:latest .
```

### Notes
- Always use `MSYS_NO_PATHCONV=1` on Windows/Git Bash to prevent path mangling
- Batch scripts must be run via `sed 's/\r//' script.sh | bash` to strip Windows line endings
- The volume mount `-v` maps your local folder to `/opt/vidcreate` inside the container
