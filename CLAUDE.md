# CLAUDE.md

Reference for future Claude Code sessions working in this repo. Read this first.

## What this repo is

A video factory that produces short-form 9:16 portrait videos (and optionally 16:9 long-form) by combining a folder of source clips with AI-scripted narration and FFmpeg rendering. The main script is `vidcreate.py` (~4700 lines). It runs inside a Docker container so that ffmpeg, fonts, and Python deps are pinned.

Typical use: drop a folder of clips into `input_videos/<slug>/`, pick a `--mode`, and the script generates a manifest (JSON video script) via OpenAI/Claude, synthesizes narration via OpenAI TTS or fal.ai Orpheus, and renders an MP4 with ffmpeg. Optional add-ons: AI image generation (RunPod Seedream), AI video generation (RunPod Pruna), background music (fal.ai stable-audio), Whisper-based SRT subtitles, lip-synced cartoon characters.

## Layout

```
vidcreate.py            # main script — everything lives here
veo_create.py           # standalone: generate clips via Google Veo 3
flow_create.py          # standalone: drive Google Flow via Playwright
constable_*.py          # one-off Constable paintings pipeline
cartoon_create.py       # cartoon mode helper
yt_upload.py / youtube_upload.py / youtube_setup.py  # YouTube uploaders
Dockerfile              # ffmpeg + python + fonts image (tag: vidcreate:latest)
env.sh                  # API keys (NOT committed) — sourced inside container
readme.md               # user-facing CLI reference
*_batch.sh              # one batch script per video series — these are the entry points
input_videos/<slug>/    # source clips, grouped by subject; subfolder name = town slug
output/<slug>/          # rendered MP4s
manifests/<slug>/       # cached JSON video scripts
audio/                  # cached TTS MP3s
gen_videos/<slug>/      # cached RunPod-generated clips
images/                 # AI-generated stills (Constable etc.)
temp/                   # ffmpeg intermediates (auto-cleaned unless --keep-parts)
logs/                   # batch script log files
web/                    # web control panel (separate, see web-refactor branch)
```

The parent directory `D:/video outs/` holds raw camcorder/drone footage, photo folders, and some hand-curated subfolders (`Africa The Brave/`, `Sharni 2026/`, `veo/`, `Landscape/`). Clips get copied/curated from there into `input_videos/<slug>/` before running a batch.

## How to run

Always via Docker on Windows. Image tag: `vidcreate:latest`.

```bash
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "D:/video outs/auto/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  python3 /opt/vidcreate/vidcreate.py --base-dir /opt/vidcreate [options]
```

Batch scripts have CRLF line endings and must be piped through `sed`:
```bash
MSYS_NO_PATHCONV=1 docker run --rm --entrypoint bash \
  -v "D:/video outs/auto/vidcreate:/opt/vidcreate" \
  vidcreate:latest \
  -c "sed 's/\r//' /opt/vidcreate/cornwall_20_batch.sh | bash"
```

`MSYS_NO_PATHCONV=1` is mandatory on Git Bash to stop path mangling.

## Architecture overview

End-to-end pipeline inside `vidcreate.py`:

1. **Group clips** — `group_clips_by_subject()` walks `input_videos/`. Subfolder name becomes the subject slug.
2. **Generate manifests** — `generate_one_video_spec()` calls OpenAI (`call_openai_json`) or Claude (`call_claude_json`) with the mode's system prompt, the available clip filenames, and rules. Returns JSON: `{title, slug, hook, hashtags, scenes:[{spoken_line, caption, visual_type, clip_filename, visual_prompt}...]}`. Cached at `manifests/<slug>/<slug>.json` — if a manifest already exists and `--count-per-town 1`, it's reused (so you can hand-edit manifests).
3. **Synthesize audio** — `synthesize_speech_per_scene()` produces one MP3 per scene (cached in `audio/`), then `concat_audio_scenes()` joins them and `apply_audio_speed()` runs the `atempo` filter (default 1.2x).
4. **Optional AI assets** — `generate_runpod_image()` for `visual_type:image` scenes, `generate_runpod_video()` (Pruna) for AI video scenes.
5. **Build segment plan** — `build_segment_plan()` decides which source (primary clip / stock clip / image / AI video) renders each scene and at what offset, tracking per-clip playheads so repeated uses don't visibly loop.
6. **Render segments** — `render_stock_segment()` (scale+crop), `render_image_segment()` (deterministic Ken Burns from MD5 of filename), `render_title_card_segment()`.
7. **Concat + mux** — `concat_segments()` then `mux_audio_and_subtitles()` adds the SRT (Whisper word-level via `transcribe_scene_audio()`).
8. **Output** — `output/<slug>/<video_slug>.mp4`.

### Modes (`MODE_CONFIGS` dict, ~line 412)

A "mode" is a dict with `system` (LLM system prompt), `rules`, `tone_values`, `default_audio_instructions` (TTS style), optional `music_prompt`, `image_prompt_suffix`, `all_scenes_image`, `scene_duration`. To add a new mode, add an entry to `MODE_CONFIGS` and to the `--mode` choices list (~line 1696).

Existing modes include: `uk-comedy`, `uk-posh-sarcastic`, `lagos-comedy`, `nigerian-pidgin-food`, `africa-stories`, `africa-hero-comedy`, `africa-the-brave`, `african-comedy`, `cornish-surf-comedy`, `penzance-rude`, `cornish-towns-jokes`, `surf-rude`, `gig-rowers`, `constable-paintings`, `simple-cut`, `countdown`, `veo-story`, `african-cartoon`.

### Specialized subcommands (not regular pipeline)

- `--mode simple-cut` → `run_simple_cut()`: no AI, just shuffle clips to a beat.
- `--mode countdown` → `run_countdown()`: Top 10 lists.
- `--mode veo-story` → `run_veo_story()`: orders Veo-generated clips with a script.
- `--mode african-cartoon` → `run_african_cartoon()`: script + character images + lip-sync (latentsync/sadtalker/D-ID).

## Key function index

| Function | Line | Purpose |
|---|---|---|
| `MODE_CONFIGS` | ~412 | Mode definitions dict |
| `parse_args` | ~4266 | CLI flag parser |
| `main` | ~4342 | Entry point + dispatch |
| `generate_one_video_spec` | ~1736 | LLM call for one manifest |
| `call_openai_json` / `call_claude_json` | ~237 / ~211 | LLM API wrappers w/ retries |
| `synthesize_speech_per_scene` | ~1977 | Per-scene TTS |
| `synthesize_speech` / `synthesize_speech_orpheus` | ~2051 / ~2074 | OpenAI / fal.ai TTS backends |
| `measure_scene_timings` | ~2040 | ffprobe each scene to get true timing |
| `transcribe_scene_audio` / `write_srt` | ~2158 / ~2183 | Whisper SRT generation |
| `submit_runpod_job` / `poll_runpod_job` | ~2253 / ~2268 | RunPod API |
| `generate_runpod_image` / `generate_runpod_video` | ~2343 / ~2414 | Image and Pruna video |
| `build_segment_plan` | ~3692 | Map scenes → source clip + offset |
| `render_stock_segment` / `render_image_segment` | ~3192 / ~3224 | Per-segment ffmpeg |
| `concat_segments` / `mux_audio_and_subtitles` | ~3657 / ~3679 | Final assembly |
| `generate_fal_music` / `mix_narration_with_music` | ~3546 / ~3592 | Background music |
| `run_simple_cut` / `run_countdown` / `run_veo_story` / `run_african_cartoon` | ~2542 / ~2961 / ~3916 / ~3997 | Specialized pipelines |

Line numbers drift as the file changes — grep when in doubt.

## Environment variables (`env.sh`)

Required for the standard pipeline:
- `OPENAI_API_KEY`
- `OPENAI_TEXT_MODEL` (default `gpt-4.1-mini`)
- `OPENAI_TTS_MODEL` (default `gpt-4o-mini-tts`)
- `OPENAI_TTS_VOICE` (default `marin`; good alts: `fable` posh British, `onyx`, `nova`, `shimmer`)

Optional, only when those features are used:
- `RUNPOD_API_KEY`, `RUNPOD_ENDPOINT_ID`, `RUNPOD_IMAGE_MODEL` (`seedream` or default), `RUNPOD_VIDEO_ENDPOINT_ID` (`p-video` for Pruna)
- `ANTHROPIC_API_KEY` (for `--text-provider claude`)
- `FAL_KEY` (Orpheus TTS, lip-sync, music)
- `GOOGLE_API_KEY` (veo_create.py only)
- `D_ID_API_KEY` (cartoon lip-sync via D-ID)

## Working conventions / gotchas

- **Don't delete `images/constable-paintings/`** — 26 PNGs being kept for a future i2v animation pass.
- **Manifest caching is load-bearing.** With `--count-per-town 1`, the script reuses an existing JSON in `manifests/<slug>/<slug>.json`. This is the supported way to hand-craft a script — write the JSON, then run the renderer over it. Don't blow away `manifests/` casually.
- **Scene timings come from real audio**, not estimates — narration is synthesized first, then `measure_scene_timings()` walks the MP3s. This means changing the voice/speed changes scene durations and clip selection.
- **Ken Burns motion is deterministic**: chosen from MD5 of the output path, so re-rendering the same scene gives the same motion. To re-roll, change the slug.
- **Per-clip playhead tracking** in `build_segment_plan()` makes repeated reuse of the same clip continue from where it left off. Don't "fix" this by resetting it.
- **Orpheus TTS sometimes loops** at high temperatures; there's an auto-trim workaround at ~line 2116 — leave it.
- **`--landscape` / `--long-form` mutate global `DEFAULT_WIDTH`/`DEFAULT_HEIGHT`** rather than threading them through. Surprising but intentional.
- **Batch scripts are CRLF.** Always pipe through `sed 's/\r//'` before bash.
- **`--clip-max-duration N`** splits long scenes into chunks so a clip isn't visibly looped — useful for short clip pools.
- **`--primary-clip-max-offset N`** randomizes the start point of a hero clip 0–N seconds, so multiple videos from one hero clip feel different.
- **Whisper SRT chunks are ~4 words per line** for readable on-screen captions.

## YAML modes and series (on `yaml-refactor` branch)

This branch adds two additive features on top of the inline `MODE_CONFIGS`:

1. **YAML mode files** — drop a `modes/<name>.yml` next to `vidcreate.py`. At import time, `_load_yaml_modes()` walks that directory and merges each file into `MODE_CONFIGS`. YAML fields map 1:1 onto the inline dict keys (`name`, `system`, `rules`, `tone_values`, `default_audio_instructions`, `music_prompt`, `scene_duration`, `max_output_tokens`, `all_scenes_image`, `image_prompt_suffix`). Existing inline modes keep working; YAML wins on name collision.
2. **Series YAML + `--run-series`** — describe a whole series (shared defaults + per-video slug/primary/pool/seed/music) in one `series/<name>.yml` and invoke it via `python3 vidcreate.py --run-series /opt/vidcreate/series/<name>.yml`. The runner:
   - Builds a per-video symlink pool in `/tmp/pool_<slug>/`
   - Calls this same script as a subprocess per-video with a clean argv list (no shell quoting)
   - Fixes the `--output-dir` bug seen with nested-docker bash scripts

Example (from Git Bash on the host):

```bash
MSYS_NO_PATHCONV=1 docker run --rm \
  -v "D:/video outs/auto/vidcreate:/opt/vidcreate" \
  -v "D:/video outs:/opt/raw_root:ro" \
  vidcreate:latest \
  --run-series /opt/vidcreate/series/west-cornwall-10.yml
```

The legacy `*_batch.sh` scripts still work; series files are the new preferred way and should replace them over time. Requires `pyyaml` (in `requirements.txt`) — image rebuild needed before first `--run-series` invocation.

## Common edit recipes

- **New video series**: copy an existing `*_batch.sh` (e.g. `cornwall_20_batch.sh`), edit the slug list, music prompts, voice instructions.
- **New mode**: add to `MODE_CONFIGS` and to the `--mode` choices list (~1696). For an image-only mode, set `all_scenes_image: True`.
- **Tweak narration style**: pass `--audio-instructions "..."` (overrides mode default) or change the mode's `default_audio_instructions`.
- **Change a render look**: modify the ffmpeg invocations in `render_stock_segment()` / `render_image_segment()`.
- **Change clip selection**: `build_segment_plan()`.
- **Hand-write a manifest**: drop JSON at `manifests/<slug>/<slug>.json`, then run with `--town <slug> --count-per-town 1 --render`.

## Web control panel

There is a `web/` directory and the current branch is `web-refactor` — there's a separate web UI being built. Don't touch unless asked.

## Don'ts

- Don't `git add -A` — there are uncommitted experiments, untracked `test videos/`, `music_library/`, `veo_output/`, and folders with API keys nearby.
- Don't commit `env.sh` or `client_secrets.json`.
- Don't delete `images/constable-paintings/`, `manifests/`, `audio/`, or `gen_videos/` folders without checking — they're caches that are expensive to rebuild.
- Don't rebuild the Docker image unless asked; it's slow.
