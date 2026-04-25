# CLAUDE.md — agent guide to VidCreate

This file is for AI agents (Claude Code, Cursor, Aider, etc.) working on this repo. Humans should read `readme.md` first; this is the architecture map and the "don't trip on these" list.

## What this codebase is

A video generation pipeline. The vast majority of the logic lives in **one 4,400-line script: `vidcreate.py`**. Everything else is either:
- A wrapper (batch `.sh` scripts, `vidpush.sh`)
- A standalone generator (`veo_create.py`, `flow_create.py`, `cartoon_*.py`, `constable_*.py`, `africa_*.py`)
- A web frontend (`web/api.py`, `web/index.html`)
- A YouTube uploader (`youtube_setup.py`, `youtube_upload.py`)

None of the standalones import `vidcreate.py`. They each open their own OpenAI/RunPod/fal.ai clients.

## When you make a change

- **Default to editing `vidcreate.py`** unless the user is clearly working on the web UI, a standalone generator, or a batch script.
- **Modes are configuration, not code.** Adding/tweaking a "mode" almost always means editing the `MODE_CONFIGS` dict (`vidcreate.py:412–1463`) and possibly extending `VALID_MODES` (`vidcreate.py:1468`). It rarely means writing new functions.
- **Don't add a new mode for "simple-cut", "countdown", "veo-story", or "african-cartoon"** — those four bypass `MODE_CONFIGS` entirely and have dedicated `run_*` functions (see "Pipeline routing" below).
- **The Dockerfile is hand-maintained.** When you add a new `.sh` batch script, add it to the COPY/sed/chmod lists in `Dockerfile:14–28`, otherwise it won't be in the image.
- **The web UI is untracked in git** (`web/` is in the gitignore-equivalent state — see `git status`). Be aware before suggesting commits.

## Pipeline routing

`main()` (around `vidcreate.py:4073`) parses args and dispatches to one of five paths:

| Mode arg | Function | Where |
|---|---|---|
| `--mode simple-cut` | `run_simple_cut()` | `vidcreate.py:2302` |
| `--mode countdown` | `run_countdown()` | `vidcreate.py:2717` |
| `--mode veo-story` | `run_veo_story()` | `vidcreate.py:3647` |
| `--mode african-cartoon` | `run_african_cartoon()` | `vidcreate.py:3728` |
| anything else (the 28+ MODE_CONFIGS modes) | falls through to the main narrative loop | `vidcreate.py:4164+` |

The main narrative pipeline goes:

1. **Generate spec** (LLM) — `generate_one_video_spec()` `~1508–1740` → `manifests/<town>/<slug>.json`
2. **TTS per scene** — `synthesize_speech_per_scene()` `~1749` → `audio/<town>/<slug>/<slug>_scene_NN.mp3`
3. **Concat audio + measure timing** — `concat_audio_scenes()`, `measure_scene_timings()` `~1810`
4. **Whisper transcription** (for word-level subs) — `transcribe_scene_audio()` `~1930` → `*.words.json`
5. **(Optional) RunPod images** — `generate_runpod_image()` `~2103` → `images/<town>/<slug>/NN.png`
6. **(Optional) RunPod video** — `generate_runpod_video()` `~2174` → `gen_videos/<town>/<slug>/...`
7. **(Optional) Lip-sync** for cartoon mode — SadTalker / LatentSync / D-ID `~3042–3278`
8. **Plan segments** — `build_segment_plan()` `~3423` decides which clip/image/AI-video goes into each scene's slot
9. **Render segments** — `render_stock_segment()` `~2948`, `render_image_segment()` `~2980`, `render_title_card_segment()` `~3335`
10. **Concat + mux audio + burn subs** — `concat_segments()` `~3388`, `mux_audio_and_subtitles()` `~3410` → `output/<town>/<slug>.mp4`

Line numbers are approximate — the file mutates fast, so grep for the function name to confirm.

## Scene types (`visual_type` in the manifest)

| Type | Source | Renderer |
|---|---|---|
| `primary` | `--primary-clip` file | `render_stock_segment()` |
| `stock` | clip cycled from `input_videos/<town>/` (or `--background-dir`) | `render_stock_segment()` |
| `image` | RunPod-generated PNG (or pre-existing) | `render_image_segment()` (Ken Burns / zoom-pan motion) |
| `title_card` | text rendered with FFmpeg `drawtext` | `render_title_card_segment()` |

The motion variant for `image` segments is selected deterministically from a hash of the output path (`vidcreate.py:2985`), so the same scene always gets the same motion across runs. Cartoon mode adds saturation/contrast/sharpening filters on top.

## Caching layout — what to invalidate when

The pipeline is heavily cached. If a user says "regenerate X", you usually need to delete the right cached file:

| Asset | Path | Reused if file exists |
|---|---|---|
| Manifest (LLM script) | `manifests/<town>/<slug>.json` | Yes |
| Per-scene narration | `audio/<town>/<slug>/<slug>_scene_NN.mp3` | Yes |
| Word-level Whisper transcript | `audio/<town>/<slug>/<slug>_scene_NN.words.json` | Yes |
| Combined audio | `audio/<town>/<slug>.mp3` | Yes |
| AI image | `images/<town>/<slug>/NN.png` | Yes (existence check) |
| Lip-sync video | `gen_videos/<town>/<slug>/{provider}/scene_NN.mp4` | Yes |
| FFmpeg segments | `temp/<town>/<slug>/seg_*.mp4` | No — regenerated each run, deleted unless `--keep-parts` |
| Final output | `output/<town>/<slug>.mp4` | Overwritten if regenerated |

There's also a debug dump per RunPod image: `images/<town>/<slug>/NN.runpod.json` — keep that intact if you're debugging an image issue.

## External services

| Service | Used for | Auth | Where in code |
|---|---|---|---|
| OpenAI | Script gen, TTS, Whisper transcription | `OPENAI_API_KEY` | `vidcreate.py:70`, `237`, `1823`, `1930` |
| Anthropic Claude | Script gen alternative (`--text-provider claude`) | `ANTHROPIC_API_KEY` | `vidcreate.py:213` (lazy import) |
| RunPod | Image gen (Seedream), video gen (Pruna) | `RUNPOD_API_KEY` + endpoint IDs | `vidcreate.py:2013`, `2103`, `2174` |
| fal.ai | Orpheus TTS, music gen, SadTalker, LatentSync | `FAL_KEY` | `vidcreate.py:858`, `1057`, `1120`, `3279` |
| Google Veo | `veo_create.py` only | `GOOGLE_API_KEY` | `veo_create.py` |
| Google Flow | `flow_create.py` only | Chrome session | `flow_create.py` |
| Google YouTube | `youtube_upload.py` | OAuth via `client_secrets.json` + `youtube_token.json` | `youtube_*.py` |
| D-ID | Cartoon lip-sync alternative | `D_ID_API_KEY` | `vidcreate.py:3875` |

All the key loading happens via `env.sh` being sourced before run. Don't write code that hard-codes keys.

## Retry / error handling conventions

- **OpenAI / Claude calls**: 3 attempts, exponential backoff (2s, 4s, 6s), then raise `VidCreateError`. See `call_openai_json()` `~237` and the Claude block `~221`.
- **RunPod polling**: 600s timeout, 2.5s interval. Statuses `FAILED`/`TIMED_OUT`/`CANCELLED` raise `VidCreateError` immediately.
- **RunPod video generation**: catches `VidCreateError` and silently returns `None` (`vidcreate.py:2206`) — caller falls back to a static image. This is intentional because Pruna often flags content.
- **Lip-sync**: catches exceptions, logs a warning, returns `False` — caller falls back to Ken Burns.
- **Use the existing `VidCreateError` exception class.** Don't introduce new exception types unless you have a real reason.

## Conventions to follow

- **Slugs**: `slugify()` (search the file) is used to convert town names and titles into folder-safe identifiers. Use it consistently — bypassing it will create folders that don't match what cached lookups expect.
- **File paths**: Always use `pathlib.Path`, never string concatenation. The codebase is consistent on this.
- **FFmpeg invocation**: Goes through `run_cmd()` (search for it) which handles subprocess and error reporting. Don't call `subprocess.run` directly for ffmpeg.
- **Logging**: There's a `log()` function. Use it. Don't add `print()` statements.
- **Mode configs**: Each mode dict in `MODE_CONFIGS` follows a stable shape. Keys: `system`, `rules`, `tone_values`, `default_audio_instructions`, `music_prompt`, and optional `all_scenes_image`, `scene_duration`, `max_output_tokens`, `image_prompt_suffix`, `has_chapters`, `has_youtube_description`. When adding a mode, mirror the structure of the closest existing one.
- **No emoji in code or output** unless the user explicitly asks.
- **Scene-image directory pattern**: when `--scene-images-dir` is unset for cartoon mode, it defaults to the directory containing `--script-file`. Don't break that fallback.

## Web UI specifics

`web/api.py` is Flask (not FastAPI), runs on `127.0.0.1:5060`, debug mode on. The `/api/generate` endpoint spawns `vidcreate.py` with `subprocess.Popen` in a daemon thread (`api.py:218–227`), writes a JSON metadata file plus a log file to `web/jobs/`, and detects outputs by scanning `output/` for new MP4s after the job's start time.

Frontend (`web/index.html`) is a vanilla-JS single-page app — no React/Vue/etc. It assumes the API is mounted at `/vidcreate/api/` (see `const API = '/vidcreate/api'` near line 336). If you change the deployment path, update both ends.

**Known issues** that should be fixed if you're working in this area (don't fix them blindly without the user's nod, but don't add new code that depends on the broken behaviour either):
- `api.py:180` opens chunked upload files in text mode — corrupts non-ASCII bytes in videos. Should be `"ab"` / `"wb"` with binary mode (the `b` flag is missing despite the string saying `"ab"`/`"wb"` — verify the actual `open()` call).
- `delete_clip()` and `delete_output()` don't validate paths — possible path traversal.
- Chunked-upload sessions are never cleaned up on failure (memory leak).
- `extra_args` in `/api/generate` are passed straight to the subprocess command list with no validation — flag injection risk (Popen list-form mitigates shell injection, but a user could still pass arbitrary `vidcreate.py` flags).

## Distributed rendering (`vidpush.sh`)

The user has 3 laptops at `192.168.8.200`/`201`/`202`. `vidpush.sh` picks the one with the most free RAM (priority `201` > `202` > `200`), pauses any running Gradgrind, rsyncs code + `input_videos/` + a temporary `env.sh`, runs the job over SSH, rsyncs output back, wipes `env.sh`, resumes Gradgrind, releases its lock. Cleanup runs on any exit.

Don't break the trap-cleanup pattern. The `env.sh` is rsynced specifically and **deleted on cleanup** so credentials don't linger on the worker laptops.

## Things that look like bugs but aren't

- `surf_batch.sh` and similar live in the repo root, not a `scripts/` folder. That's so the Dockerfile's literal COPY list works.
- The `sed 's/\r//'` pipe in batch invocations is real and necessary — the scripts are edited on Windows and have CRLF line endings. The Dockerfile pre-strips them; running them outside Docker may need the same `sed`.
- Two modes share the prefix `africa-stories` — the entry at line ~582 is `africa-stories`, the one at ~657 is `african-stories` (different name, different config). They're both legitimate; don't deduplicate.
- `OPENAI_TTS_MODEL` defaults to `gpt-4o-tts` in code (`vidcreate.py:81`), even though `gpt-4o-mini-tts` shows up in some standalone scripts. Both are valid — the standalones are independent.

## Quick navigation cheatsheet

| Looking for... | Grep for |
|---|---|
| Where modes are defined | `MODE_CONFIGS = {` |
| The argparse block | `def parse_args` |
| The main entry point | `def main(` |
| OpenAI text calls | `call_openai_json` |
| OpenAI TTS | `synthesize_speech_per_scene` or `client.audio.speech` |
| Whisper | `transcribe_scene_audio` or `whisper-1` |
| FFmpeg rendering | `render_stock_segment`, `render_image_segment`, `concat_segments`, `mux_audio_and_subtitles` |
| RunPod | `submit_runpod_job`, `poll_runpod_job`, `generate_runpod_image`, `generate_runpod_video` |
| Lip-sync | `generate_sadtalker_scene`, `generate_latentsync_scene`, `generate_did_scene` |
| Manifest cache | `dirs["manifests"]` |
| Slug helper | `slugify` |
| Custom exception | `VidCreateError` |

## Don't do these

- Don't add `# TODO` or `# removed X` comments — the user dislikes commentary in code.
- Don't refactor `vidcreate.py` into multiple files unless explicitly asked. The single-file structure is deliberate and makes the Docker image small.
- Don't add new dependencies to `requirements.txt` without checking — the existing list is curated.
- Don't add `print()` calls during pipeline execution. Use `log()`.
- Don't bypass `slugify()` when constructing cache paths.
- Don't hard-code paths to `/opt/vidcreate/...` in new code — accept `--base-dir` and derive everything from it. The codebase is consistent on this.
- Don't enable `flask debug=False` in `web/api.py` without telling the user — they may be relying on the auto-reload.
