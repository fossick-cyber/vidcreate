# VidCreate

A video factory. Point it at a folder of source clips, pick a mode, and it writes scripts with an LLM, narrates them with TTS, and renders 9:16 (or 16:9) MP4s with FFmpeg. Optional AI image and AI video scenes via RunPod, optional lip-synced cartoon mode, optional background music via fal.ai.

Everything is built around one big script — `vidcreate.py` — plus a Flask web UI, a stack of batch shell scripts, a few standalone generators (Google Veo, Google Flow, Constable paintings, cartoons), and a YouTube uploader.

---

## Quick start

```bash
# 1. One-time setup (creates venv, installs deps)
bash setup.sh

# 2. Set API keys
cp env.sh.example env.sh   # if it exists; otherwise create env.sh — see below
$EDITOR env.sh

# 3. Drop clips into input_videos/<subject>/
# 4. Run
python3 vidcreate.py --town <subject> --mode uk-comedy --count-per-town 2 --render
```

Output lands in `output/<subject>/<slug>.mp4`.

For the web UI:

```bash
source venv/bin/activate
python3 web/api.py     # serves on http://127.0.0.1:5060
```

---

## env.sh

```bash
OPENAI_API_KEY="..."
OPENAI_TEXT_MODEL="gpt-4.1-mini"          # default; override per-call
OPENAI_TTS_MODEL="gpt-4o-tts"
OPENAI_TTS_VOICE="marin"

ANTHROPIC_API_KEY="..."                    # only if --text-provider claude

GOOGLE_API_KEY="..."                       # veo_create.py only

RUNPOD_API_KEY="..."                       # for --generate-images / --generate-videos
RUNPOD_ENDPOINT_ID="..."
RUNPOD_IMAGE_MODEL="seedream"              # or "default"

FAL_KEY="..."                              # Orpheus TTS, music, lip-sync
D_ID_API_KEY="..."                         # optional, for cartoon lip-sync via D-ID
```

---

## Folder layout

```
/opt/vidcreate/
  vidcreate.py            # the main script
  env.sh                  # API keys (gitignored)
  Dockerfile              # python:3.12-slim + ffmpeg
  requirements.txt
  setup.sh                # one-time bootstrap

  input_videos/           # source footage; each subfolder is a "subject"/"town"
    lagos/
    african food/
      background/         # cutaway clips for --primary-clip mode
    nigeria/

  manifests/<town>/       # cached LLM-generated video specs (JSON)
  audio/<town>/           # TTS narration MP3s (cached per scene)
  images/<town>/<slug>/   # RunPod-generated stills, with .runpod.json debug dumps
  gen_videos/<town>/      # AI-generated video scenes + lip-synced cartoon scenes
  subtitles/<town>/       # SRT files
  temp/<town>/<slug>/     # FFmpeg per-scene segments (auto-cleaned unless --keep-parts)
  output/<town>/          # final MP4s + .txt sidecars (YouTube metadata)

  web/
    api.py                # Flask backend (port 5060)
    index.html            # SPA, vanilla JS
    jobs/                 # per-job .json metadata + .log files

  venv/                   # Python virtualenv (gitignored)
```

---

## Running options

### Local (recommended for dev)

```bash
source venv/bin/activate
source env.sh
python3 vidcreate.py [options]
```

### Docker

```bash
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "D:/video outs/auto/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  [options]
```

`MSYS_NO_PATHCONV=1` only matters on Windows/Git Bash — it stops MSYS from mangling Unix paths.

### Distributed across laptops (via `vidpush.sh`)

`vidpush.sh` picks the laptop with the most free RAM (out of `192.168.8.200`/`201`/`202`), pauses any running Gradgrind job there, rsyncs the code + `input_videos/` + a temporary `env.sh`, runs `vidcreate.py` over SSH, then rsyncs the output back and wipes credentials. Cleanup runs on any exit (success, error, Ctrl-C).

```bash
# One-time per laptop:
bash vidpush_setup.sh                 # sets up all three
bash vidpush_setup.sh laptop201       # just one

# Then push a job:
./vidpush.sh --town lagos --mode lagos-comedy --count-per-town 5 --render
```

---

## Modes

`--mode <name>`. Default is `uk-comedy`. Each mode bundles a system prompt, scene-type rules, default TTS voice/instructions, optional music prompt, and optional duration/token overrides.

### Comedy / observational
| Mode | What it does |
|------|---|
| `uk-comedy` | Default. Affectionate, witty, occasionally surreal Cornish/UK humour. |
| `uk-posh-sarcastic` | Deadpan upper-class English narrator. Posh RP, no exclamation marks. |
| `lagos-comedy` | Sarcastic observational comedy about Lagos — traffic, NEPA, danfo. Mixes primary + stock scenes. |
| `cornish-surf-comedy` | Warm, self-deprecating British surfing comedy. |
| `surf-rude` | Crude adult surfing comedy, bawdy pub banter. |
| `penzance-rude` | Chaotic Penzance nightlife, sweary local. |
| `cornish-towns-jokes` | "Type-of-person" comedy ("Girls from Penzance"). All-primary scenes. |
| `cornish-buses` | Cornish public-transport chaos, mixed tones. |
| `gig-rowers` | Cornish gig rowing — tribal/absurdist/observational. |

### African / international
| Mode | What it does |
|------|---|
| `africa-stories` / `african-stories` | Warm storytelling about African places. `african-stories` variant is all-primary. |
| `african-comedy` | Reaction/commentary to funny African videos. All-image scenes. |
| `africa-hero-comedy` | Stand-up energy, destroys stereotypes. All-image. |
| `africa-hero` | Sarcastic narrator, mixed primary + image. |
| `africa-the-brave` | Loud confident stand-up, punches at Western ignorance. All-image. |
| `africa-ghost-stories` | Slow-burn horror rooted in folklore. All-image, eerie tone. |
| `nigerian-pidgin-food` | Food-focused Pidgin scripts. Primary + stock. |
| `africa-vlogger` | Vlogger commentary. |
| `africa-shocked` | Shocked/surprised reaction. |
| `africa-expectations` | Expectations-vs-reality. |
| `africa-documentary` | Documentary tone. |
| `africa-viral` | Viral-moment commentary. |

### Specialised formats
| Mode | What it does |
|------|---|
| `african-cartoon` | Reads `script.md`, maps lines to pre-existing scene images, optionally lip-syncs (LatentSync / SadTalker / D-ID). Uses `run_african_cartoon()`, not the generic pipeline. |
| `constable-paintings` | AI landscapes in John Constable style. All-image, no narration. |
| `cat-music` / `cat-documentary` / `cat-comedy` / `cat-viral` / `cat-breed-guide` | Cat-themed variants. |
| `youtube-documentary` | Long-form (10 min) BBC-style with chapters. 60s per scene. |
| `youtube-comedy` | Long-form YouTube comedy essay. |
| `youtube-travel` | Long-form travel video. |

### Special non-mode pipelines
These take their own paths, not the standard manifest → audio → render flow:
- `--mode simple-cut` — no LLM, no TTS. Just clips, optional music, optional beat-snapping (needs `librosa`), optional title card.
- `--mode countdown` — Top-N list (`--countdown-topic`, `--countdown-count`). Cat breeds or generic.
- `--mode veo-story` — orders clips with an LLM and narrates them.
- `--mode african-cartoon` — see above.

---

## Key CLI flags

Run `python3 vidcreate.py --help` for the full list. The most-used:

### Core
| Flag | Default | Notes |
|---|---|---|
| `--base-dir` | script dir | Working root |
| `--town` | _(all)_ | Subject slug, e.g. `penzance`, `lagos` |
| `--count-per-town` | 20 | Videos per subject |
| `--render` | off | Without this, only the manifest is generated |
| `--dry-run` | off | Manifest only — no audio, no video |
| `--seed` | 42 | |
| `--keep-parts` | off | Don't clean intermediate segments |

### Providers
| Flag | Default | Notes |
|---|---|---|
| `--text-provider` | `openai` | `openai` or `claude` |
| `--claude-model` | `claude-sonnet-4-6` | |
| `--tts-provider` | `openai` | `openai` or `orpheus` (fal.ai) |

### Audio
| Flag | Default | Notes |
|---|---|---|
| `--tts-voice` | `$OPENAI_TTS_VOICE` | Good options: `fable`, `onyx`, `nova`, `shimmer`, `marin` |
| `--audio-instructions` | _(from mode)_ | Override speaking-style prompt |
| `--audio-speed` | `1.2` | Speed multiplier (ffmpeg `atempo`) |
| `--orpheus-voice` | `tara` | `tara`/`leah`/`jess`/`leo`/`dan`/`mia`/`zac`/`zoe` |
| `--background-music` | _(none)_ | Path to MP3 to loop under narration |
| `--generate-music` | off | Generate music via fal.ai |
| `--music-only` | off | Music as sole audio (no TTS) |
| `--music-volume` | `0.15` | |

### Visual
| Flag | Default | Notes |
|---|---|---|
| `--landscape` | off | 1920×1080 instead of 1080×1920 |
| `--long-form` | off | Implies landscape + 600s duration |
| `--target-duration` | 90 | Seconds — scales scene count |

### Primary-clip mode
| Flag | Default | Notes |
|---|---|---|
| `--primary-clip` | _(none)_ | Hero clip used for `visual_type: primary` scenes |
| `--background-dir` | _(parent/background)_ | Cutaway folder for `stock` scenes |
| `--primary-clip-max-offset` | 0 | Random start offset 0..N seconds — makes 20 videos from one clip feel different |
| `--clip-max-duration` | 0 | Split long scenes into chunks of N seconds |
| `--hero-audio` | off | Prepend hero clip with original audio before TTS |
| `--town-display` | _(none)_ | Display name shown to LLM |
| `--clip-filter` | _(none)_ | Comma-separated substrings to filter clip filenames |

### RunPod images / videos
| Flag | Default | Notes |
|---|---|---|
| `--generate-images` | off | RunPod stills for `image` scenes |
| `--max-images-per-video` | 3 | |
| `--generate-videos` | off | RunPod Pruna AI video clips |
| `--max-videos-per-video` | 12 | |
| `--video-duration` | 5 | 5/8/10 seconds |
| `--mixed-mode` | off | First N scenes are AI video, rest are stock |
| `--mixed-mode-videos` | 2 | |

### Cartoon mode
| Flag | Default | Notes |
|---|---|---|
| `--script-file` | _(required)_ | Path to `script.md` |
| `--scene-images-dir` | script dir | Where to find scene PNGs |
| `--cartoon-lipsync` | off | |
| `--lipsync-provider` | `latentsync` | `latentsync` / `sadtalker` / `did` |
| `--sadtalker-preprocess` | `full` | `full`/`crop`/`resize` |
| `--sadtalker-enhancer` | off | GFPGAN — better, slower |
| `--sadtalker-still` | off | Mouth-only motion |

### Simple-cut
| Flag | Default | Notes |
|---|---|---|
| `--cut-duration` | 0 | 0 = use clip's natural length |
| `--cut-max-duration` | 8.0 | Clamp natural length |
| `--cut-shuffle` / `--no-cut-shuffle` | shuffle | |
| `--cut-title` | _(none)_ | Opening title card |
| `--cut-overlay` | off | Burn clip filename as label |
| `--cut-to-beat` | off | Beat-snap clips (needs librosa) |
| `--beats-per-cut` | 4 | |
| `--keep-clip-audio` | off | Mix original clip audio under music |
| `--clip-audio-volume` | 0.35 | |

### Countdown
`--countdown-topic`, `--countdown-voice`, `--countdown-type` (`breeds`/`generic`), `--countdown-count`.

---

## Examples

### Basic — 2 funny Cornwall videos
```bash
python3 vidcreate.py --town penzance --count-per-town 2 --render
```

### One sarcastic 3-minute Mousehole video, posh voice
```bash
python3 vidcreate.py \
  --town mousehole \
  --mode uk-posh-sarcastic \
  --count-per-town 1 \
  --target-duration 180 \
  --tts-voice fable \
  --render
```

### 20 Penzance videos, each starting at a different point of the same hero clip
```bash
python3 vidcreate.py \
  --primary-clip /opt/vidcreate/input_videos/Penzance.mp4 \
  --background-dir /opt/vidcreate/input_videos \
  --town penzance \
  --mode uk-posh-sarcastic \
  --count-per-town 20 \
  --primary-clip-max-offset 90 \
  --tts-voice fable \
  --render
```

### Lagos comedy from one danfo clip, fast-talking
```bash
python3 vidcreate.py \
  --primary-clip /opt/vidcreate/input_videos/lagos/Yellow_danfo_bus.mp4 \
  --background-dir /opt/vidcreate/input_videos/lagos \
  --town lagos \
  --mode lagos-comedy \
  --count-per-town 1 \
  --audio-speed 1.2 \
  --render
```

### Top 10 cat breeds countdown
```bash
python3 vidcreate.py \
  --mode countdown \
  --countdown-type breeds \
  --countdown-topic "fluffiest cat breeds" \
  --countdown-count 10 \
  --target-duration 600 \
  --landscape \
  --render
```

### Simple cut to a beat
```bash
python3 vidcreate.py \
  --mode simple-cut \
  --town surfing \
  --background-music ./music/track.mp3 \
  --cut-to-beat --beats-per-cut 4 \
  --cut-title "WAVES" \
  --render
```

---

## Batch scripts

These all wrap `vidcreate.py` with preset flags. Many are designed for Docker.

### Africa
| Script | Output | Mode | Length | Format |
|---|---|---|---|---|
| `africa_viral_batch.sh` | 11 videos | `africa-viral` | 3–4 min | 16:9 |
| `africa_viral2_batch.sh` | 10 videos | `africa-viral` | 3–4 min | 16:9 |
| `africa_vlogger_batch.sh` | 9 videos | `africa-vlogger` | 3–5 min | 16:9 |
| `africa_vlogger2_batch.sh` | 9 videos | `africa-vlogger` | 5 min | 16:9 |
| `africa_documentary_batch.sh` | 4 videos | `africa-documentary` | 12 min | 16:9 |
| `africa_expectations_batch.sh` | 10 videos | `africa-expectations` | 3–4 min | 16:9 |
| `africa_shocked_batch.sh` | 9 videos | `africa-shocked` | 4–5 min | 16:9 |

### Cats
| Script | Output | Notes |
|---|---|---|
| `cats_full_batch.sh` | 100 × 30s | 9:16 TikTok-style breed/character themes |
| `cats_countdown_batch.sh` | 20 × 10min | Top-10 breed countdowns |
| `cats_generic_batch.sh` | ~20 × 10min | Generic Top-10s |
| `cats_overnight_batch.sh` | 20 | Mix of breed + generic |
| `cats_test_batch.sh` | 2 × 30s | Quick smoke test |
| `cats_viral_batch.sh` | 10 × ~60s | Viral compilations |
| `cats_youtube_ambient.sh` | ambient long-form | 16:9 |
| `cats_youtube_breeds.sh` | ~20 × 10min | Long-form breed guides, 16:9 |
| `cats_youtube_narrated.sh` | long-form narrated docs | 16:9 |
| `organize_cats.sh` | — | Consolidates flat "cats normal" folder into groups |

### UK / other
| Script | What it does |
|---|---|
| `cornish_towns_batch.sh` | 8 topic videos per Cornish town (primary-clip) |
| `food_batch.sh` | 90s Pidgin food video per clip in `input_videos/african food/` |
| `lagos_batch.sh` | 90s Lagos comedy per clip in `input_videos/lagos/` |
| `surf_batch.sh` | 90s Cornish surf comedy per clip |
| `surf_batch_rude.sh` | Rude variant |

Inside Docker:
```bash
MSYS_NO_PATHCONV=1 docker run --rm \
  --entrypoint bash \
  -v "D:/video outs/auto/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  -c "sed 's/\r//' /opt/vidcreate/lagos_batch.sh | bash"
```
The `sed` strips Windows line endings so bash can run the script.

---

## Standalone generators (not part of `vidcreate.py`)

### `veo_create.py` — Google Veo
Generate AI videos via Google Veo. OpenAI writes prompts, Veo renders.
```bash
python3 veo_create.py --topic "Cornwall fishing villages" --count 20 \
  --aspect-ratio 9:16 --duration 8 --output-dir ./veo_output
```
Needs `OPENAI_API_KEY` + `GOOGLE_API_KEY`.

### `flow_create.py` — Google Flow (browser automation)
Drives Chrome via Playwright against Google Flow. Close Chrome before running. Uses your existing Google login.
```bash
python3 flow_create.py --topic "Lagos Market Nigeria" --count 5
```

### `cartoon_create.py` — RunPod img2vid + fal.ai music
Renders cartoon drama from still images + a JSON script. Animates each shot via RunPod img2vid, narrates with OpenAI TTS, mixes fal.ai stable-audio music, concats with FFmpeg.
```bash
python3 cartoon_create.py --script ./scripts/example.json --render
```

### `cartoon_test.py`
Hard-coded "Aunties Arguing in Lagos Market" — 9 scenes, ~2 min. Flux.1-dev → LTX-Video → OpenAI TTS → ffmpeg.

### Constable suite
| Script | What it does |
|---|---|
| `constable_assemble.py` | Pure FFmpeg: takes existing Constable PNGs and assembles a 10-min landscape video with Ken Burns + Bach. No API calls. |
| `constable_animated.py` | Animates 26 existing paintings with Wan 2.2 i2v. 10 min, landscape, Bach. Caches Wan outputs. |
| `constable_history_animated.py` | 26 historical English scenes. SeedDream → Wan 2.2 → 12 min with Bach. |
| `constable_living_animated.py` | 30 paintings, each containing a person/animal/boat as a motion anchor. 20 min with Beethoven Pastoral. Wan animates living things much better than empty landscapes. |

### Africa standalones (legacy generators, predate `vidcreate.py` modes)
- `africa_by_country.py` — 10-country celebratory showcases, 60s each
- `africa_comedy.py` — 50 × 60s Pidgin TikToks
- `africa_comedy_english.py` — 50 × 35s English deadpan TikToks
- `africa_stories_comedy.py` — 50 × 68s sketch-driven comedy

These don't import `vidcreate.py`; they shell to OpenAI + ffmpeg directly.

### YouTube
- `youtube_setup.py` — run once. Walks the OAuth flow with `client_secrets.json` from Google Cloud Console (YouTube Data API v3 enabled), saves token to `youtube_token.json`.
- `youtube_upload.py` — uploads `output/to_upload/*.mp4` to YouTube using `.txt` sidecar files for title/description/tags. Moves successful uploads to `output/uploaded/`.

```bash
python3 youtube_setup.py
python3 youtube_upload.py --privacy unlisted --dry-run
```

---

## Web UI

Single-page Flask app (`web/api.py` + `web/index.html`), runs on `127.0.0.1:5060` in debug mode. Five tabs: Upload, Library, Generate, Jobs, Outputs, Modes.

- Upload tab supports chunked uploads (5 MB chunks).
- Generate tab POSTs to `/api/generate`, which spawns `vidcreate.py` in a daemon thread and writes `web/jobs/<job_id>.json` + `<job_id>.log`.
- Jobs tab polls `/api/jobs` every 5 seconds while anything is running, can show the last 200 lines of any log.
- Outputs tab streams MP4s with `<video controls>`.

Not in the Dockerfile — run separately:
```bash
source venv/bin/activate
python3 web/api.py
```

Frontend assumes it's mounted at `/vidcreate/...` (see `index.html`'s `const API = '/vidcreate/api'`). If you serve it directly at `/`, that needs adjusting.

**Known rough edges:** debug mode is on, no auth, the chunked upload writes in text mode (will corrupt non-ASCII video bytes — see `api.py:180`), and `delete_output` doesn't validate against path traversal. Treat it as a dev tool until those are fixed.

---

## Dependencies

From `requirements.txt`:
```
openai>=1.75.0
requests>=2.31.0
google-genai>=1.0.0
anthropic>=0.40.0
fal-client>=0.10.0
librosa>=0.10.0
google-api-python-client>=2.0.0
google-auth-oauthlib>=1.0.0
google-auth-httplib2>=0.1.0
```

Plus system: `ffmpeg`, `fonts-noto`, `libsndfile1`. The Dockerfile installs all of this.

The web UI also needs Flask (not in `requirements.txt` — install separately or add it).

---

## See also
- `CLAUDE.md` — architecture map and conventions for AI agents working on this code
