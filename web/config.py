"""Configuration for the vidcreate web control panel."""

from pathlib import Path

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE_DIR = Path("D:/video outs/auto/vidcreate")
INPUT_DIR = BASE_DIR / "input_videos"
OUTPUT_DIR = BASE_DIR / "output"
LOGS_DIR = BASE_DIR / "logs"
DB_PATH = BASE_DIR / "web" / "vidcreate.db"

NAS_ROOT = Path("//BigCheese/Printer/Video Dump/2026-03-00 - VEO generated videos")

# ── Docker ────────────────────────────────────────────────────────────────────
DOCKER_IMAGE = "vidcreate:latest"
DOCKER_BASE_MOUNT = "D:/video outs/auto/vidcreate"
CONTAINER_BASE = "/opt/vidcreate"

# ── Server ────────────────────────────────────────────────────────────────────
HOST = "0.0.0.0"
PORT = 8000

# ── Available modes (mirrors vidcreate.py MODE_CONFIGS + special modes) ───────
MODES = [
    # Narrated TikTok modes
    "africa-the-brave",
    "african-stories",
    "african-comedy",
    "africa-hero",
    "africa-hero-comedy",
    "africa-road-trip",
    "surf-rude",
    "cornish-surf-comedy",
    "penzance-rude",
    "uk-posh-sarcastic",
    "uk-comedy",
    "lagos-comedy",
    "nigerian-pidgin-food",
    "gig-rowers",
    "cornish-buses",
    "cornish-towns-jokes",
    "africa-ghost-stories",
    # YouTube long-form modes
    "youtube-documentary",
    "youtube-comedy",
    "youtube-travel",
    "youtube-history",
    # Special modes
    "simple-cut",
    "countdown",
    "veo-story",
    "african-cartoon",
    "constable-paintings",
    "surf-music-video",
]

# ── Default job settings ──────────────────────────────────────────────────────
DEFAULT_PARAMS = {
    "mode": "africa-the-brave",
    "count_per_town": 1,
    "target_duration": 90,
    "audio_speed": 1.0,
    "generate_music": True,
    "music_volume": 0.12,
    "render": True,
    "landscape": False,
    "long_form": False,
    "tts_voice": "",
    "music_prompt": "",
    "audio_instructions": "",
    "seed": 42,
    "clip_max_duration": 0,
    "cut_to_beat": False,
    "beats_per_cut": 4,
    "music_only": False,
}

# ── TTS Voices ────────────────────────────────────────────────────────────────
TTS_VOICES = ["marin", "onyx", "nova", "fable", "alloy", "echo", "ash", "coral", "sage"]
