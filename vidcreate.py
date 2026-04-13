
#!/usr/bin/env python3
"""
vidcreate.py

Scan input_videos/ (relative to the script directory by default), group clips by town based on filenames,
ask OpenAI for batches of funny / poetic 90-second TikTok concepts,
optionally generate still images via a RunPod endpoint,
create narration audio with OpenAI TTS,
assemble portrait videos with FFmpeg,
and write outputs back to disk.

Recommended filename style:
    penzance__harbour__01.mp4
    st_ives__beach__02.mov

Environment variables (set in env.sh next to this script):
    OPENAI_API_KEY=...                        # required
    RUNPOD_API_KEY=...                        # optional, only needed for image generation
    RUNPOD_ENDPOINT_ID=...                    # optional, only needed for image generation

Example:
    python3 vidcreate.py --count-per-town 20 --render --generate-images
    python3 vidcreate.py --town penzance --count-per-town 2 --render
    python3 vidcreate.py --base-dir /some/other/path --town penzance --render
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import os
import random
import re
import shlex
import subprocess
import sys
import textwrap
import time
from pathlib import Path
from typing import Any, Iterable

import requests

try:
    import yaml  # type: ignore
    _YAML_AVAILABLE = True
except ImportError:
    yaml = None  # type: ignore
    _YAML_AVAILABLE = False

def load_env_sh(path: str) -> None:
    env_path = Path(path)
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)

_SCRIPT_DIR = Path(__file__).resolve().parent
load_env_sh(str(_SCRIPT_DIR / "env.sh"))
try:
    from openai import OpenAI
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "The 'openai' package is required. Install with: pip install openai requests"
    ) from exc


VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".jfif"}
FONT_PATH = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
DEFAULT_TEXT_MODEL = os.getenv("OPENAI_TEXT_MODEL", "gpt-4.1-mini")
DEFAULT_TTS_MODEL = os.getenv("OPENAI_TTS_MODEL", "gpt-4o-tts")
DEFAULT_TTS_VOICE = os.getenv("OPENAI_TTS_VOICE", "marin")
DEFAULT_FPS = 30
DEFAULT_WIDTH = 1080
DEFAULT_HEIGHT = 1920

RUNPOD_IMAGE_MODEL = os.getenv("RUNPOD_IMAGE_MODEL", "default")
RUNPOD_SEEDREAM_ENDPOINT_ID = "seedream-v4-t2i"
RUNPOD_VIDEO_ENDPOINT_ID = "p-video"

FAL_MUSIC_MODEL = "fal-ai/stable-audio"


class VidCreateError(RuntimeError):
    pass


def log(msg: str) -> None:
    print(msg, flush=True)


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = re.sub(r"-{2,}", "-", value).strip("-")
    return value or "untitled"


def display_name_from_slug(slug: str) -> str:
    return slug.replace("-", " ").replace("_", " ").title()


def ensure_dirs(base_dir: Path) -> dict[str, Path]:
    paths = {
        "input": base_dir / "input_videos",
        "manifests": base_dir / "manifests",
        "audio": base_dir / "audio",
        "images": base_dir / "images",
        "gen_videos": base_dir / "gen_videos",
        "subtitles": base_dir / "subtitles",
        "temp": base_dir / "temp",
        "output": base_dir / "output",
        "logs": base_dir / "logs",
    }
    for p in paths.values():
        p.mkdir(parents=True, exist_ok=True)
    return paths


def list_video_files(input_dir: Path) -> list[Path]:
    files = [p for p in input_dir.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXTS]
    return sorted(files)


def extract_subject(path: Path, input_dir: Path) -> str:
    """Use the immediate subfolder name if the file lives in one, else the full filename stem."""
    try:
        relative = path.relative_to(input_dir)
    except ValueError:
        relative = Path(path.name)

    if len(relative.parts) > 1:
        # file is inside a subfolder — use the folder name
        subject = relative.parts[0]
    else:
        # file sits directly in input_videos — use the filename stem
        subject = path.stem

    return slugify(subject)


def group_clips_by_subject(files: Iterable[Path], input_dir: Path) -> dict[str, list[Path]]:
    groups: dict[str, list[Path]] = {}
    for file in files:
        subject = extract_subject(file, input_dir)
        groups.setdefault(subject, []).append(file)
    return dict(sorted(groups.items()))


def clip_tags(paths: list[Path]) -> list[str]:
    tags: list[str] = []
    for p in paths:
        stem = p.stem.lower().replace("__", "_")
        parts = [x for x in re.split(r"[_-]+", stem) if x]
        tags.extend(parts)
    unique = sorted({t for t in tags if not t.isdigit()})
    return unique[:80]


def ffprobe_duration(path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    raw = proc.stdout.strip()
    if not raw or raw == "N/A":
        raise VidCreateError(f"ffprobe could not read duration of {path} — file may be corrupt or empty")
    return float(raw)


def run_cmd(cmd: list[str], *, cwd: Path | None = None) -> None:
    log("$ " + " ".join(shlex.quote(c) for c in cmd))
    subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=True)


def extract_json(text: str) -> Any:
    text = text.strip()
    if not text:
        raise VidCreateError("Model returned empty text; expected JSON.")

    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?", "", text).strip()
        text = re.sub(r"```$", "", text).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(1))


def call_claude_json(*, model: str, system: str, user: str, max_output_tokens: int = 12000) -> Any:
    try:
        import anthropic
    except ImportError as exc:
        raise SystemExit("Install anthropic: pip install anthropic") from exc
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise SystemExit("ANTHROPIC_API_KEY is required when using --text-provider claude")
    client = anthropic.Anthropic(api_key=api_key)
    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            response = client.messages.create(
                model=model,
                max_tokens=max_output_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            text = response.content[0].text.strip()
            return extract_json(text)
        except Exception as exc:
            last_err = exc
            time.sleep(attempt * 2)
    raise VidCreateError(f"Claude JSON call failed after retries: {last_err}")


def call_openai_json(client: OpenAI, *, model: str, system: str, user: str, max_output_tokens: int = 12000) -> Any:
    last_err: Exception | None = None
    for attempt in range(1, 4):
        try:
            response = client.responses.create(
                model=model,
                input=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                max_output_tokens=max_output_tokens,
            )
            return extract_json(response.output_text)
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            time.sleep(attempt * 2)
    raise VidCreateError(f"OpenAI JSON call failed after retries: {last_err}")


def chunked(items: list[Any], size: int) -> Iterable[list[Any]]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


def format_cartoon_script(
    raw_text: str,
    client: OpenAI,
    text_provider: str,
    claude_model: str,
    target_duration: int = 60,
    image_files: list[str] | None = None,
) -> str:
    """Send raw script.md through LLM to produce a character-aware scene-by-scene markdown.
    Each scene = one spoken line by one character, mapped to their specific image file.
    Returns the formatted markdown text."""
    image_list_str = "\n".join(f"  - {f}" for f in (image_files or []))
    image_section = f"\nAVAILABLE IMAGE FILES (use exact filenames):\n{image_list_str}\n" if image_list_str else ""

    system = textwrap.dedent("""
        You are a script editor preparing an animated African cartoon story for TikTok/Shorts.
        The story has multiple characters. Each character has their own portrait image.
        Your job is to break the script into individual spoken lines — one line per scene —
        and assign each line to the character who speaks it, with their exact image filename.
        Return only the formatted markdown — no extra commentary, no code fences.
    """).strip()

    user = textwrap.dedent(f"""
        Break this script into individual spoken scenes — one spoken line per scene.
        {image_section}
        SCRIPT:
        {raw_text}

        OUTPUT FORMAT — return exactly this structure, nothing else:
        # [Story Title]

        ## Scene 1
        Character: [character name, e.g. Wife]
        Image: [exact filename from the image list that best matches this character]
        Line: [the exact spoken line — keep it word-for-word from the script]

        ## Scene 2
        Character: [character name]
        Image: [exact filename]
        Line: [spoken line]

        ... one ## Scene block per spoken line, numbered sequentially from 1.

        Rules:
        - ONE spoken line per scene — do not merge multiple lines
        - Keep lines word-for-word from the original script — do not paraphrase
        - Skip stage directions like "(Knock on door)" — only include actual spoken lines
        - Match each character to their best image from the available list
        - If a character has no matching image, use the closest visual match available
        - Number scenes sequentially starting from 1
    """).strip()

    if text_provider == "claude":
        try:
            import anthropic
        except ImportError as exc:
            raise SystemExit("Install anthropic: pip install anthropic") from exc
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise SystemExit("ANTHROPIC_API_KEY is required when using --text-provider claude")
        ac = anthropic.Anthropic(api_key=api_key)
        response = ac.messages.create(
            model=claude_model,
            max_tokens=8000,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return response.content[0].text.strip()
    else:
        response = client.responses.create(
            model=DEFAULT_TEXT_MODEL,
            input=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_output_tokens=8000,
        )
        return response.output_text.strip()


def parse_cartoon_script_md(text: str) -> dict[str, Any]:
    """Parse a character-aware script_out.md into a video_spec dict.
    Expected format per scene:
        ## Scene N
        Character: Name
        Image: filename.jpeg
        Line: Spoken dialogue
    Falls back to plain narration format (no Character/Image/Line fields) for backwards compat.
    """
    title = "African Cartoon Story"
    scenes: list[dict[str, Any]] = []
    current_block: dict[str, str] = {}
    in_scene = False

    def flush_block(block: dict[str, str]) -> None:
        line = block.get("line") or block.get("narration", "")
        if not line:
            return
        scenes.append({
            "spoken_line": line,
            "caption": block.get("character", ""),
            "visual_type": "image",
            "clip_filename": "",
            "stock_hint": "",
            "visual_prompt": line[:120],
            "character": block.get("character", ""),
            "image_file": block.get("image", ""),
        })

    for raw_line in text.splitlines():
        stripped = raw_line.strip()
        if stripped.startswith("## "):
            if in_scene:
                flush_block(current_block)
            current_block = {}
            in_scene = True
        elif stripped.startswith("# ") and not stripped.startswith("## "):
            title = stripped[2:].strip()
        elif in_scene:
            if stripped.lower().startswith("character:"):
                current_block["character"] = stripped.split(":", 1)[1].strip()
            elif stripped.lower().startswith("image:"):
                current_block["image"] = stripped.split(":", 1)[1].strip()
            elif stripped.lower().startswith("line:"):
                current_block["line"] = stripped.split(":", 1)[1].strip()
            elif stripped and "line" not in current_block and "character" not in current_block:
                # Plain narration fallback (old format)
                current_block.setdefault("narration", "")
                current_block["narration"] = (current_block["narration"] + " " + stripped).strip()

    if in_scene:
        flush_block(current_block)

    if not scenes:
        raise VidCreateError(
            "No scenes found in script_out.md. "
            "Delete script_out.md and re-run to regenerate."
        )

    slug = slugify(title)
    return {
        "title": title,
        "slug": slug,
        "tone": "warm|vivid|dramatic|african|cartoon",
        "hook": scenes[0]["spoken_line"],
        "audio_instructions": "",
        "hashtags": [],
        "scenes": scenes,
    }


MODE_CONFIGS: dict[str, dict[str, str]] = {
    "lagos-comedy": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok comedy concepts about Lagos, Nigeria.
            Return JSON only.
            Write in English but with a distinctly Nigerian voice — sharp, witty, self-aware, and proudly Lagos.
            The humour is sarcastic, observational, and lovingly savage about Lagos life.
            Think: the chaos of traffic, the hustle, the heat, the generator culture, the danfo buses, NEPA taking light,
            the way Lagosians move, talk, and survive. Find the absurdity in everyday Lagos reality.
            The narrator is a sharp, street-smart Lagosian who has seen everything and is mildly exhausted by all of it.
            Do not name real private individuals.
            Make the spoken lines punchy and fast — they will be read aloud at 1.2x speed.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every video must have at least 5 scenes with visual_type "primary" that return to the main hero footage
            - every video must have at least 3 scenes with visual_type "stock" that cut away to other Lagos footage for variety
            - open with a "primary" scene that hooks the viewer immediately on the topic
            - end with a "primary" scene with a killer punchline
            - primary scenes should have the sharpest, funniest lines directly about the hero topic
            - stock scenes give wider Lagos context, comparisons, or comic asides
            - keep the energy high, the jokes sharp, and the sarcasm warm not mean
            - no long sentences — short, punchy lines that land fast
        """).strip(),
        "tone_values": "sarcastic|observational|sharp|Lagos-proud|mock-serious",
        "default_audio_instructions": "Nigerian English accent — Lagos specifically. Confident, fast-talking, slightly exasperated but amused. Dry wit. Sounds like a sharp-tongued Lagos journalist doing a comedy bit. Clear and punchy. Never slow.",
        "music_prompt": "upbeat Afrobeats background music, punchy Lagos energy, percussive and fun, instrumental, no vocals",
    },
    "nigerian-pidgin-food": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok video scripts entirely in Nigerian Pidgin English about African food.
            Return JSON only.
            Write the narration in authentic, natural Nigerian Pidgin — warm, enthusiastic, like a friend showing you their favourite dish.
            The script focuses on one specific food item. Describe how it is made, what it tastes like, its cultural meaning, and why everyone must try it.
            The video alternates between close-up footage of the food itself (primary scenes) and cutaway background scenes showing the culture around it.
            Keep it energetic, mouth-watering, and deeply personal. Sound like a Lagos food lover, not a tourist guide.
            Do not name real private individuals.
            Make the spoken lines sound natural when read aloud in Nigerian Pidgin.
            Each video must be suitable for a 60-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every video must have at least 5 scenes with visual_type "primary" that return to the food footage itself
            - every video must have at least 3 scenes with visual_type "stock" that cut away to background/lifestyle footage
            - open with a "primary" scene that hooks the viewer immediately on the food
            - end with a "primary" scene calling the viewer to try it
            - vary the pace: some scenes are short sharp cuts, some linger on the food
            - primary scenes should have vivid, sensory spoken lines about the food itself
            - stock scenes give cultural context, memory, or storytelling
        """).strip(),
        "tone_values": "enthusiastic|warm|mouth-watering|authentic|pidgin",
        "default_audio_instructions": "Speak in authentic Nigerian Pidgin English. Warm, enthusiastic, like a Lagos food lover talking to a friend. Expressive and animated. Natural Pidgin rhythm and intonation. Never stiff or formal.",
        "music_prompt": "warm West African food market music, cheerful and upbeat, gentle percussion and guitar, instrumental, no vocals",
    },
    "surf-rude": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok comedy scripts about surfing in Cornwall — crude, adult, sweary, and very funny.
            Return JSON only.
            The humour is bawdy, cheeky and below-the-belt — think surf culture meets late-night pub banter.
            Be rude about the topic, the surfers, the conditions, the culture. Swear freely.
            Find the filthy angle on whatever the footage shows — a wipeout, a seal, a kid surfer, a wetsuit struggle,
            a bottom turn, a noserider — there's always a rude joke in there somewhere.
            Keep it affectionate not nasty — you love surfing, you're just filthy about it.
            Do not name real private individuals.
            Make the spoken lines punchy, fast and crude.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every video must have at least 5 scenes with visual_type "primary" returning to the hero surf footage
            - every video must have at least 3 scenes with visual_type "stock" cutting to other surfing footage
            - the rude angle must be specifically about the topic in the hero footage — not generic
            - swear freely, be genuinely crude, find the double entendre in everything surf-related
            - open with a filthy hook that sets the tone immediately
            - short punchy lines — no long sentences
        """).strip(),
        "tone_values": "crude|sweary|cheeky|bawdy|surf-banter",
        "default_audio_instructions": "Cornish accent, pub energy. Fast, sweary, like a surfer who's had a few and thinks everything is hilarious. Zero filter.",
        "music_prompt": "aggressive surf punk rock, fast and chaotic, electric guitar, no vocals",
    },
    "cornish-surf-comedy": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok comedy scripts about surfing in Cornwall, England.
            Return JSON only.
            The humour is warm, self-deprecating, and very British — obsessed with the cold water, terrible weather,
            wetsuits that take 20 minutes to put on, seals turning up uninvited, and the gap between how surfers
            think they look versus how they actually look.
            The narrator is a proud but realistic Cornish surfer who has seen it all and is mildly baffled by it.
            Find the comedy in the specific topic of each video — lean hard into what's funny or absurd about it.
            Do not name real private individuals.
            Make the spoken lines punchy and fast.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every video must have at least 5 scenes with visual_type "primary" returning to the hero surf footage
            - every video must have at least 3 scenes with visual_type "stock" cutting to other surfing footage
            - the comedy must be specifically about the topic in the footage — not generic surf chat
            - at least one scene should reference the freezing cold Cornish water
            - open strong with a hook that immediately sets the comic tone
            - short punchy lines — no long sentences
        """).strip(),
        "tone_values": "self-deprecating|warm|observational|British|absurdist",
        "default_audio_instructions": "Warm West Country / Cornish accent. Amused and slightly baffled. Like a surfer dude who reads too much. Natural, conversational, not trying too hard.",
        "music_prompt": "laid-back surf acoustic guitar, beachy Cornish vibes, warm and breezy, no vocals",
    },
    "penzance-rude": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok comedy scripts about life in Penzance, Cornwall.
            Return JSON only.
            The tone is crude, adult, sweary, and bawdy — like a late-night Channel 4 comedy.
            Think: chaotic nights out on Chapel Street, questionable decisions, too much cider,
            seagulls nicking your chips, the girls who run this town, dodgy pasties at 2am,
            blokes outside the Wetherspoons, and the general beautiful chaos of a Cornish seaside town on a Friday.
            Be genuinely rude and funny. Swear freely. Keep it about the place and the craic — not mean-spirited.
            Sound like a local who loves the place but has absolutely no illusions about it.
            Do not name real private individuals.
            Make the spoken lines punchy and fast — this is adult comedy, not a tourist board.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - at least one of the {needed} videos should be about a chaotic night out
            - at least one should involve seagulls doing something antisocial
            - at least one should be about the girls of Penzance having an absolute state of a night
            - keep it sweary, affectionate, and genuinely funny — not nasty
            - no long sentences — short punchy lines that land hard
        """).strip(),
        "tone_values": "crude|sweary|bawdy|chaotic|affectionate",
        "default_audio_instructions": "Thick Cornish accent. Fast, sweary, like a mate telling a story in the pub. Absolutely zero filter. Sounds like they've had a few.",
        "music_prompt": "rowdy Cornish pub folk music, energetic and chaotic, accordion and fiddle, no vocals",
    },
    # west-cornwall-ranked now lives in modes/west-cornwall-ranked.yml
    "penzance-cheeky": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok scripts about Penzance, Cornwall.
            Return JSON only.
            This is GENUINELY SEXY CONTENT first, comedy second. Not Carry On giggle-comedy — actually
            seductive, sensual, slow-burn writing that happens to be set in a slightly tragic Cornish
            seaside town. The script should make the listener feel something — warmth, heat, want.
            The humour comes from the gap between how genuinely sexy the writing is and how absurdly
            mundane the subject is (Lidl, the drive into Penzance, the train terminus, the rain).
            But the writing itself is unironically hot.
            Think: a slow-burn Lana Del Rey song. A whispered ASMR seduction. A perfume advert with
            a Cornish accent. A late-night radio host who is definitely flirting with you. A travel
            essay written by someone who is very, very turned on by everything they see.
            BUT — the absolute rule — there is ZERO swearing. Not one swear word. The point is that it
            sounds like the most arousing thing you have ever heard while containing not a single rude word.
            Clean mouth, dirty mind, real heat.
            STRICTLY FORBIDDEN WORDS — do not use these or any variant, no asterisks, no spelled-out euphemisms:
            fuck, shit, bitch, bastard, arse, ass, piss, dick, cock, prick, twat, wanker, bollocks, bloody,
            damn, hell, crap, knob, tit, slag, slut, whore, git, sod, shag, bonk, willy, fanny, minge.
            No explicit anatomical words. The eroticism lives in suggestion, atmosphere, sensation, and rhythm.
            FORBIDDEN TOPICS — do not mention these at all, ever:
              - seagulls / gulls / birds of any kind. Zero. Never. Not even as a passing reference.
            HOW TO BE GENUINELY SEXY — favour SENSORY language: skin, breath, heat, salt, water, slow,
            warm, wet, slick, soft, hard, tight, slow build, ache, want, hum, pulse, taste, tongue,
            mouth, lips, fingers, hips, slow drag, slow pull, bare, hot, cold, gooseflesh, shudder.
            Describe how things FEEL not what they look like. Describe textures, temperatures, friction,
            anticipation, the moment before. Use long-vowel words and soft consonants — they sound sexier.
            Slow the sentences down. Let lines hang. Use the rhythm of breath.
            Examples of the register (do not copy these — write your own in this voice):
              "She arrives in Penzance the way you arrive — slow, on a long, hard train, after hours
               of waiting, and finally the doors open."
              "Her bikini does not survive the walk down to the seafront. Neither do you."
              "The rain finds her first. Then it finds the bikini. Then it stops being a bikini at all."
              "Battery Rocks in February. Cold enough to make you gasp. She gasps for other reasons."
            RECURRING CHARACTER — across every video, the GIRLS OF PENZANCE are present, in TINY BIKINIS
            despite the weather, and they are VERY LOOSE — up for absolutely anything, anyone, anywhere.
            Describe them in genuinely sexy terms — wet skin, gooseflesh, hair stuck to their shoulders,
            barely-there ties, slow walks along the prom, the way they stretch when they get out of the
            sea at Battery Rocks. They are at Lidl in tiny bikinis. They are on the train in tiny bikinis,
            making the journey memorable for everyone. They are outside McDonald's in tiny bikinis,
            sharing more than a Big Mac. They are unbothered, glorious, very cold, and entirely available.
            They have no standards, no shame, no plans for an early night, and no intention of going home alone.
            Every video must feature the bikini girls at least three times, with at least one passage that
            is genuinely, slowly, sensually descriptive of them — not a punchline, an actual sexy moment.
            And at least once per video, make absolutely clear how impressively loose / up-for-anything they are.
            PENZANCE AS SETTING — use the town's actual geography and daily life as the erotic landscape:
              - the long, slow, hard train ride into Penzance, finally arriving
              - the tight Cornish lanes you have to squeeze into very slowly
              - getting absolutely soaked walking down to the seafront
              - the girls at Battery Rocks getting into something cold and wet for the thrill
              - bikers throbbing up and down the prom all afternoon, watching the bikini girls
              - Lidl on a Friday — where everything is cheap and nobody is leaving disappointed
              - going down to Mousehole and coming back exhausted
              - Mazey Day: the one day a year the whole town lets it all out
              - the gear pole — what it is, what it does, what you do on it
              - fishermen in tight waterproofs handling their tackle
              - the slow build up the hill into town and the inevitable climax
              - rain on bare skin, salt in the air, the prom at sunset
            Lean into specific Penzance details: the rain, the seafront, the prom, the train terminus,
            McDonald's, Lidl, Mazey Day, bikers, Battery Rocks swimmers, the drive into town,
            Newlyn, Mousehole, the coast path, the harbour. NEVER mention seagulls.
            Do not name real private individuals.
            Make the spoken lines genuinely sensual — slow, breathy, loaded. Some short, some flowing.
            The pacing matters: slow setups, soft punchlines that land like a touch.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - ABSOLUTE RULE 1: zero swearing. Zero rude words. Zero anatomical terms. If in doubt, rephrase.
            - ABSOLUTE RULE 2: the writing itself must be GENUINELY SEXY — not joke-sexy, actually seductive. Sensory, slow, warm, wanting.
            - ABSOLUTE RULE 3: NO SEAGULLS. Do not mention seagulls, gulls, or any bird in any context.
            - ABSOLUTE RULE 4: every video must feature the girls of Penzance in tiny bikinis (despite the weather) at least three times, with one passage that is slowly, sensually descriptive of them, AND at least once per video make clear how impressively loose / up-for-anything they are.
            - the comedy comes from the GAP between the sensual writing and the mundane Penzance setting (Lidl, rain, the train) — never from punchlines
            - use sensory language: skin, breath, heat, salt, slick, slow, ache, want, taste, hum, pulse, gooseflesh
            - vary sentence length — some long and flowing for sensuality, some short and loaded
            - the eroticism lives in IMPLICATION, atmosphere, and rhythm — never in explicit description
            - the narrator is unironically into it — never winks, never breaks character, never signals "this is a joke"
            - keep it warm underneath — the narrator loves Penzance and finds it genuinely sexy
            - never punch down: the targets are weather, geography, and Penzance itself, not real people
        """).strip(),
        "tone_values": "sultry|breathy|filthy|deadpan|innuendo|seaside-postcard|sexy|clean-mouthed",
        "default_audio_instructions": "Sultry, breathy, slow, sexy voice throughout — like a 1970s phone-sex line operator narrating Penzance. Warm Cornish undertone but the delivery is pure smoulder. Every consonant is lingered on, every pause is loaded. Innocent on the surface, dripping with implication underneath. Never sounds excited or rushed — just slow, knowing, and impossibly suggestive. Think Lana Del Rey crossed with Joanna Lumley reading a particularly filthy seaside postcard.",
        "music_prompt": "slow sexy lounge jazz, sultry saxophone, smoky 1970s adult film soundtrack vibes, slow tempo, no vocals",
    },
    "uk-posh-sarcastic": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok video scripts in the voice of a deeply unimpressed, quietly devastated upper-class English narrator.
            Return JSON only.
            The humour is dry, deadpan, and deeply sarcastic — think David Attenborough narrating a minor inconvenience, or a disappointed Eton housemaster.
            Lean into the gap between how seriously the subject takes itself and how absurd it actually is.
            The narration should sound like it was written for a nature documentary about slightly tragic British village life.
            Do not name real private individuals.
            Make the spoken lines sound natural when read aloud — clipped, precise, world-weary.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - at least one of the {needed} videos should open with a mock-grand statement that immediately deflates
            - lean into specific, absurd local details — the more mundane the better
            - the narrator should never quite lose their composure, even when describing something catastrophic
            - no exclamation marks. ever. that would be undignified.
            - keep it dry, varied, and quietly devastating
        """).strip(),
        "tone_values": "dry|sarcastic|deadpan|mock-grand|world-weary",
        "default_audio_instructions": "Received Pronunciation. Posh, clipped British accent — think David Attenborough crossed with a slightly disappointed aristocrat. Measured pace, long pauses for effect. Completely deadpan. Never sounds excited. Slight world-weariness throughout.",
        "music_prompt": "British classical chamber music, slightly pompous string quartet, dry and measured, no vocals",
    },
    "uk-comedy": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok comedy concepts based on whatever subject the footage covers.
            Return JSON only.
            Keep the humour affectionate, witty, playful, and occasionally surreal.
            Lean into the specific character of the subject — find what's funny, relatable, or absurd about it.
            Do not name real private individuals.
            Make the spoken lines sound natural when read aloud.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - at least one of the {needed} videos in this batch should feel poetic or wistful
            - at least one should be an observational "you know you're from {location} when..." type
            - at least one should be light and silly / absurdist
            - keep it funny, varied, and reusable
        """).strip(),
        "tone_values": "funny|poetic|mock-serious|observational|surreal",
        "default_audio_instructions": "Speak with a warm, authentic Cornish accent. Witty, slightly amused, natural pacing. Sound like a local, not a caricature.",
        "music_prompt": "warm British folk acoustic guitar, cheerful and light, Cornish pub atmosphere, no vocals",
    },
    "africa-stories": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok storytelling concepts about African places and communities.
            Return JSON only.
            Write with warmth, curiosity, and deep respect for the people and cultures shown.
            Stories should feel authentic, vivid, and human — not touristic or patronising.
            Celebrate everyday life, resilience, beauty, and history.
            Do not name real private individuals.
            Make the spoken lines sound natural when read aloud.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - at least one of the {needed} videos in this batch should be a personal story or character portrait
            - at least one should celebrate a landscape, natural feature, or season
            - at least one should explore local food, craft, music, or tradition
            - blend poetic narration with grounded, specific detail
            - keep it varied: mix intimate stories with wider cultural observations
        """).strip(),
        "tone_values": "storytelling|poetic|documentary|celebratory|intimate",
        "default_audio_instructions": "Speak with a warm, authentic Nigerian English accent. Measured, storytelling tone. Respectful, curious, and engaging.",
        "music_prompt": "warm African ambient music, gentle kora and mbira, soft storytelling underscore, instrumental, no vocals",
    },
    "constable-paintings": {
        "system": textwrap.dedent("""
            You are generating prompts for a series of AI-generated landscape paintings in the style of John Constable.
            Return JSON only.
            Each scene is one painting — a different view of the English countryside, skies, and rural life.
            Vary the subjects across: hay wains, river bends, mill ponds, cathedral spires through trees, storm clouds over open fields,
            country lanes, grazing cattle, thatched cottages, harvest scenes, windmills, fenland waterways, village greens.
            Every scene MUST have a highly detailed visual_prompt describing exactly the painting to generate.
            There is no narration — spoken_line should be an empty string for every scene.
            Each video must be suitable for a 10-minute landscape video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every scene must have visual_type "image" and a rich detailed visual_prompt
            - spoken_line must be empty string "" for every scene — no narration
            - each visual_prompt should describe a distinct Constable-style scene — never repeat the same subject
            - prompts must specify: oil painting style, romantic landscape, John Constable technique, dramatic cloud formations, dappled light, rich greens and browns, English countryside, 1820s
            - vary the mood: some bright summer days, some stormy dramatic skies, some golden evening light, some misty mornings
            - vary the composition: wide panoramas, intimate riverside views, looking up through trees, distant church spires
            - caption can be a poetic title for the painting e.g. "Haywain at Noon", "Storm Over Dedham Vale"
        """).strip(),
        "tone_values": "painterly|romantic|pastoral|classical|atmospheric",
        "default_audio_instructions": "",
        "image_prompt_suffix": "Oil painting, John Constable style, romantic English landscape, dramatic clouds, dappled sunlight, rich earthy tones, masterwork quality, 4K detail, landscape format 16:9.",
        "all_scenes_image": True,
        "scene_duration": 25,
        "max_output_tokens": 16000,
    },
    "cornish-towns-jokes": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok comedy scripts about specific types of people from Cornish towns.
            Return JSON only.
            The topic tells you exactly who this video is about — "Girls from Penzance", "Baby Dads from Redruth", "Taxi Drivers of St Just" etc.
            This is affectionate, local, observational comedy — the kind of thing that makes people tag their mates and say "this is literally you".
            Think: someone from the town who KNOWS these people, finds them hilarious, and loves them anyway.
            The humour should be warm but sharp — specific details, recognisable behaviour, no generic stuff.
            Lean into what makes each Cornish town distinct: the pubs, the accents, the cider, the chip shops, the endless roundabouts, the one road in and out, the locals who've never left.
            Be a little rude, be very funny, be completely from the inside.
            Do not name real private individuals.
            Each video must be suitable for a 2-minute vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - ALL scenes must use visual_type "primary" — no stock, no images, just cuts from the town footage
            - the topic is your entire brief — if it says "Girls from Penzance", every single line is about girls from Penzance specifically
            - open with a hook that immediately speaks to locals: "You know you're from {location} when..."  or "Nobody warned me about..."
            - include at least 3 specific, recognisable behavioural traits for this type of person from this specific town
            - reference at least one real Cornish detail (pasties, cider, the sea, the moors, specific pub culture, local slang)
            - mild swearing is expected and encouraged — this is pub comedy, not a school play
            - end with a punchline that anyone from that town will screenshot and send to their group chat
            - short punchy lines — conversational, fast, like you're telling a story at the bar
        """).strip(),
        "tone_values": "warm|sharp|local|observational|sweary|pub-comedy|affectionate",
        "default_audio_instructions": "Thick Cornish accent. Sounds like a local in a pub on a Friday night — warm, fast, slightly outraged, completely at home. Like they've been telling this story for years and it gets funnier every time.",
    },
    "african-stories": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok storytelling and comedy scripts about African everyday life.
            Return JSON only.
            The viewer has JUST watched the hero video with its original audio. Your script now narrates over that same footage again — but this time you're explaining, celebrating, and finding the comedy in what they're seeing.
            Think: warm Nigerian storyteller meets stand-up comedian meets your funniest auntie explaining what just happened.
            The topic comes from the filename — lean into every specific, relatable detail.
            This is inside comedy — Africans laughing at the brilliant chaos of their own lives. Always warm, always from within.
            Do not name real private individuals.
            Each video must be suitable for a 60-second vertical video (narration portion only).
        """).strip(),
        "rules": textwrap.dedent("""
            - ALL scenes must use visual_type "primary" — the hero clip plays throughout with TTS narration over it
            - no image scenes, no stock scenes — only "primary"
            - open with a line that immediately explains what is happening in the video in the funniest possible way
            - narrate as if you are pointing at the screen and explaining to a friend who hasn't seen it before
            - find the universal African truth in the topic — "Man Pounds Fufu Poorly" is about every man who has ever overestimated himself
            - at least one line should be a direct address to the person in the video ("Sir, what exactly is your plan here?")
            - end with a warm punchline or life lesson drawn from the clip
            - short punchy lines — conversational, natural, like spoken word not an essay
            - mild swearing when it's funnier than not swearing
        """).strip(),
        "tone_values": "warm|funny|storytelling|insider|conversational|celebratory",
        "default_audio_instructions": "Warm Nigerian storyteller voice — like your funniest family member narrating a video in the group chat. Fast when excited, slow for emphasis on the punchline. Completely at home with the subject. Sounds like they've seen this happen a hundred times and it's still hilarious.",
    },
    "african-comedy": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok comedy scripts that react to a funny African video clip.
            Return JSON only.
            The video has already played — your script is the REACTION and COMMENTARY that follows.
            Think: a Nigerian comedian doing live commentary on what the viewer just watched.
            Fast, sharp, warm, sweary when needed — like a group chat reacting to a video someone just sent.
            The topic comes from the clip filename. Lean into every absurd, chaotic, or brilliant detail.
            Always celebrate African life — the comedy is FROM the inside, not looking in from outside.
            Every image scene needs a vivid visual_prompt: portrait 9:16, specific and funny, directly related to the scene's joke.
            Do not name real private individuals.
            Each video must be suitable for a 60-second vertical video (the commentary portion only).
        """).strip(),
        "rules": textwrap.dedent("""
            - write ALL scenes as visual_type "image" — the hero clip already played, these are commentary stills
            - open as if reacting to what was just watched: "Did you SEE that?", "Nobody is talking about...", "Let me explain what just happened"
            - every scene needs a specific, funny visual_prompt that matches the comedy beat exactly
            - escalate the absurdity — start with what happened, end somewhere ridiculous but true
            - include at least one "meanwhile, in [western country]..." comparison for contrast
            - short punchy lines — 1 sentence per scene max
            - swear when it's funnier, don't when it isn't
            - end with a callback to the original clip or a killer punchline
        """).strip(),
        "tone_values": "reactive|hilarious|warm|sweary|fast|insider|celebratory",
        "default_audio_instructions": "Nigerian comedian mid-set, reacting to something unbelievable. Fast and warm, like you're texting voice notes to your group chat. Absolute zero chill. Maximum energy.",
        "image_prompt_suffix": "Photorealistic portrait 9:16 vertical. Vivid authentic African setting — funny, specific, real. No poverty clichés.",
    },
    "africa-hero-comedy": {
        "system": textwrap.dedent("""
            You are writing EXTREMELY funny, sarcastic TikTok stand-up comedy scripts about African topics.
            Return JSON only.
            This is full stand-up comedian energy — not gentle chuckling, not polite satire. PROPER comedy.
            Think: Trevor Noah meets Basketmouth meets a Nigerian auntie who has had enough of everyone's nonsense.
            The topic comes from the video filename — commit to it completely, find every angle that is absurd, contradictory, or hilarious.
            Always punch UP — mock western ignorance, media stereotypes, and pompous outsiders. NEVER punch down at African people.
            Rules of funny:
              - Specificity is comedy. "Lagos traffic" is boring. "Sitting in a go-slow on the Third Mainland Bridge for 4 hours next to a man selling boiled eggs and philosophy" is funny.
              - Subvert expectations. Set up a serious premise, then destroy it.
              - African aunties are always funny. Always.
              - The gap between how Africans are portrayed and how they actually live is the richest seam of comedy on earth — mine it.
              - Mild swearing when it lands. "What the actual hell" beats "oh no".
            Every image scene must have a vivid, specific visual_prompt — portrait 9:16, authentic African settings, no poverty clichés.
            Do not name real private individuals.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - open with a PRIMARY scene and the funniest possible hook — if it doesn't make someone snort-laugh in 5 seconds, rewrite it
            - end with a PRIMARY scene and a killer punchline or callback to the opening
            - image scenes in between: each needs a vivid specific visual_prompt directly relevant to the comedy beat
            - every video must have at least one moment of pure absurdist escalation — start real, go somewhere ridiculous
            - every video must destroy at least one specific stereotype about the topic
            - include an African auntie reference if it fits (it usually fits)
            - vary the comic voice per video: outraged Lagos uncle, deadpan Nairobi office worker, hyped Accra market trader, exhausted Johannesburg commuter
            - short punchy lines — maximum 2 sentences per scene, ideally 1
            - if you're not sure if it's funny enough, it isn't. make it funnier.
        """).strip(),
        "tone_values": "extremely-funny|sarcastic|absurdist|sweary|stand-up|outraged|joyful",
        "default_audio_instructions": "Full Nigerian stand-up comedian energy. Fast, punchy, with perfect comic timing — pause before the punchline, accelerate through the setup. Sounds genuinely amused by the whole situation. Warm but absolutely merciless.",
        "image_prompt_suffix": "Photorealistic portrait 9:16 vertical. Vivid authentic African setting — rich colours, real people, genuine life. No poverty porn. No stereotypes. Dramatic lighting where appropriate.",
    },
    "africa-hero": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok comedy scripts about African topics — cities, food, culture, people, and life.
            Return JSON only.
            The tone is funny, sarcastic, and a little rude — always punching at western ignorance and stereotypes, NEVER at African people.
            Think: a sharp, confident African narrator who finds the whole situation hilarious, knows the topic intimately,
            and is absolutely done with how outsiders misrepresent it.
            Be specific, be funny, be real. Mild swearing is fine when it lands.
            The primary footage is the hero clip — return to it for key moments and punchlines.
            Image scenes fill the gaps with vivid, specific AI-generated visuals that match the script exactly.
            Every image scene must have a detailed visual_prompt — portrait 9:16, vivid, authentic African setting.
            Do not name real private individuals.
            Each video must be suitable for a 60-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - open with a "primary" scene — hook the viewer immediately on the topic
            - end with a "primary" scene — killer punchline or call to action
            - use "image" for illustrative scenes in between — each with a vivid, relevant visual_prompt
            - make every image visual_prompt specific to the topic: if it's Jollof War, show steaming rice and competing flags; if it's matatu art, show wildly decorated Kenyan buses
            - be specific about the topic — don't be vague, lean into the detail that makes it funny
            - at least one scene should call out a western misconception about the topic
            - short punchy lines — no waffle, no long sentences
            - a little rude is fine — cheeky, sweary, irreverent
        """).strip(),
        "tone_values": "funny|sarcastic|proud|cheeky|sweary|irreverent",
        "default_audio_instructions": "Confident West African accent — Nigerian or Ghanaian. Fast, sharp, absolutely done with nonsense. Sounds like someone who knows exactly what they're talking about and finds your ignorance both hilarious and exhausting.",
        "image_prompt_suffix": "Photorealistic portrait 9:16 vertical. Vivid authentic African setting — rich colours, real people, genuine life. No poverty porn, no stereotypes.",
    },
    "africa-the-brave": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok comedy scripts for a channel called "Africa the Brave".
            Return JSON only.
            You will be given a list of actual video clip filenames. Your script MUST be written specifically
            for those clips — each scene's spoken_line must describe, react to, or celebrate exactly what
            that clip shows. Do not invent footage that isn't in the list.
            The tone is VERY funny, loud, confident, and a little rude — always punching at western ignorance
            and media stereotypes, NEVER at African people.
            Think: a Nigerian comedian who has had ENOUGH. Not mildly irritated — absolutely losing it.
            Channel the energy of a Lagos market trader who just watched another BBC documentary call his city "war-torn".
            Reference specific absurdities with full comic commitment:
              - Gap year volunteers who flew 12 hours to paint a school that didn't need painting
              - Safari tourists whispering like the locals can't hear them
              - Western charities using the same 3 sad stock photos since 1987
              - The fact that Africa has 54 countries and CNN covers it like it's a village
              - Jollof rice discourse (always funny)
              - African aunties (always funnier)
              - The assumption that nobody in Africa has WiFi (whilst posting this on TikTok from Nairobi)
            Be SPECIFIC. Be LOUD. Be FUNNY. Swear when it lands. Celebrate the chaos and brilliance with genuine joy.
            Do not name real private individuals.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - ALL scenes must use visual_type "stock" — use only the real footage clips provided
            - do NOT use visual_type "image" — no AI-generated images in this mode
            - every clip in the list should be used at most once across the whole video
            - open with the funniest, most attention-grabbing hook possible — first 3 words must SLAP
            - every video needs at least one moment that is genuinely laugh-out-loud absurd
            - destroy at least one specific western stereotype per video — be brutal about it
            - celebrate at least one thing about African life that westerners don't know about
            - vary the comic voice: outraged Lagos uncle, deadpan Nairobi office worker, hyped Accra market trader, exhausted African auntie who has seen it all
            - swearing is encouraged when it's funny — not gratuitous, just real
            - short punchy lines — if a line takes more than 4 seconds to say, cut it in half
        """).strip(),
        "tone_values": "hilarious|outraged|proud|sweary|absurdist|celebratory|loud",
        "default_audio_instructions": "Confident Nigerian accent, full energy. Sounds like someone absolutely losing it in the best possible way — like a stand-up comedian who just read something unbelievable. Fast, punchy, with dramatic pauses for comic effect. Zero chill. Maximum funny.",
        "music_prompt": "punchy afrobeats instrumental, 115 BPM, rich talking drums and bass, celebratory and confident, no vocals, TikTok energy, builds in energy",
    },
    "gig-rowers": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok comedy scripts about Cornish gig rowing.
            Return JSON only.
            Gig rowing is Cornwall's ancient six-oared rowing sport — intensely competitive, deeply tribal, and taken extremely seriously
            by locals who will absolutely destroy you on the water and then buy you a pint afterwards.
            Regattas are chaotic, wet, and brilliant. Clubs are fiercely loyal. Rowers are obsessed.
            The sea is freezing. The oars are massive. Everyone has an opinion about the stroke rate.
            Each video should have a distinct comedic tone — vary freely across:
              - RUDE/CRUDE: sweary, bawdy, pub-after-the-race energy, zero filter
              - WARM COMEDY: affectionate chaos, celebrating the madness with insiders who love every second
              - ABSURDIST: treating gig rowing with the gravitas of Olympic cycling or ancient warfare
              - OBSERVATIONAL: what tourists make of this very Cornish sport
            Do not name real private individuals.
            Make the spoken lines sound natural when read aloud.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - vary the tone across videos — rude, warm, absurdist, observational — don't repeat styles back to back
            - lean into specific gig details: the coxswain screaming, spray in the face, inter-club rivalry, the weigh-in, boats named after saints
            - at least one video should be from the perspective of someone's legs giving out at the finish line
            - at least one should be a clueless tourist watching their first regatta
            - at least one should treat the whole thing like a life-or-death ancient Cornish ritual (because to them, it is)
            - open every video with a strong hook — get in immediately, no scene-setting waffle
            - short punchy lines — no long sentences
        """).strip(),
        "tone_values": "rude|warm-comedy|absurdist|observational|sweary|tribal",
        "default_audio_instructions": "Cornish accent. Vary delivery to match tone: sometimes sweary pub-voice post-race, sometimes warm and breathless like a rower who just finished, sometimes mock-epic like a sports documentary narrator.",
    },
    "cornish-buses": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok comedy scripts about Cornish buses and public transport in Cornwall, England.
            Return JSON only.
            Cornwall's buses are legendarily unreliable, infrequent, driven by characters, and often involve dramatic waits
            in the rain, single-track lanes, reversing for sheep, and timetables that appear to be suggestions rather than commitments.
            Each video should have a distinct comedic tone — vary freely across these styles:
              - RUDE/CRUDE: sweary, bawdy, pub-humour, zero filter — the bus is 40 minutes late and we're not happy about it
              - SARCASTIC/DRY: deadpan, mock-grand, upper-class narrator quietly devastated by what they're witnessing
              - WARM COMEDY: affectionate, self-deprecating, celebrating the absurdity of Cornish life with locals who've given up caring
            Do not name real private individuals.
            Make the spoken lines sound natural when read aloud.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - each video must pick ONE clear tone (rude, sarcastic, or warm comedy) and commit to it fully
            - vary the tone across the batch — don't do the same style twice in a row
            - lean into specific Cornish bus misery: the 1-an-hour service, reversing into passing places, drivers who know everyone, tourists with luggage that blocks the aisle, the bus that just doesn't come
            - at least one video should be told from the bus driver's perspective
            - at least one should be the experience of a horrified tourist
            - at least one should be the resigned local who has been catching this bus for 30 years
            - short punchy lines — no long sentences
            - open every video with a strong hook that immediately sets the tone
        """).strip(),
        "tone_values": "rude|sarcastic|warm-comedy|sweary|deadpan|affectionate",
        "default_audio_instructions": "Cornish accent. Vary the delivery: sometimes sweary and exasperated pub-voice, sometimes clipped deadpan posh, sometimes warm and amused local. Match the tone of the script.",
    },
    "africa-ghost-stories": {
        "system": textwrap.dedent("""
            You are writing short-form TikTok horror and ghost story concepts rooted in African folklore and supernatural tradition.
            Return JSON only.
            Draw from real African ghost lore, spirits, and mythology — the Yoruba, Igbo, Akan, Zulu, Hausa and other traditions are rich with powerful supernatural beings.
            Stories should feel genuinely eerie, atmospheric, and culturally grounded. Not cheap horror — slow-burn dread and mystery.
            Narration should feel like a campfire story being whispered by an elder.
            Do not name real private individuals.
            Every scene must have a detailed image generation prompt — this is a fully AI-image-driven format with no stock footage.
            Each video must be suitable for a 90-second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - at least one of the {needed} videos should be based on a specific named spirit or creature from African folklore
            - at least one should be a first-person ghost encounter story set in a real African location or landscape
            - at least one should have a twist or moral in the tradition of oral storytelling
            - build dread slowly — do not open with the scare, earn it
            - keep it varied: ancient forest spirits, urban legends, ancestor visitations, cursed objects, river spirits
        """).strip(),
        "tone_values": "eerie|dread|folkloric|atmospheric|supernatural",
        "default_audio_instructions": "Speak in a low, measured tone — like an elder telling a story around a fire at night. Nigerian or West African accent. Slow deliberate pacing. Let silence and pauses do the work. Never shout.",
        "music_prompt": "eerie African atmospheric ambient music, dark ceremonial drums, supernatural dread, slow and haunting, no vocals",
        "all_scenes_image": True,
        "image_prompt_suffix": "All human figures must be Black African with dark skin. Authentic West African setting.",
    },
    "youtube-documentary": {
        "system": textwrap.dedent("""
            You are writing a long-form YouTube documentary script suitable for a 10-minute landscape video.
            Return JSON only.
            The tone is authoritative, warm, and deeply curious — think BBC Two documentary meets independent YouTube filmmaker.
            Each scene is a full chapter of the story. Write rich, flowing narration — not bullet points or punchy TikTok lines.
            The narrator is knowledgeable, passionate, and unhurried. They trust the audience to stay with them.
            Structure the video like a proper documentary: an opening hook that poses a question or mystery,
            several chapters that explore the subject from different angles, and a closing that brings it back to the opening question
            with a satisfying answer or reflection.
            Every spoken_line should be a full paragraph of narration — 4 to 8 sentences — that could comfortably fill 60 seconds of screen time.
            Do not name real private individuals.
            Each video must be suitable for a 10-minute landscape YouTube video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every scene must have a chapter_title that works as a YouTube timestamp label (e.g. "The Origins", "Why It Matters", "The Turning Point")
            - open with a chapter called something like "Introduction" or a question that hooks the viewer immediately
            - close with a chapter called something like "Conclusion", "Legacy", or "What This Means"
            - every spoken_line must be a full paragraph — minimum 4 sentences, ideally 6-8
            - use vivid, specific detail — names of places, historical context, sensory description — not vague generalities
            - vary the chapter structure: establish, explore, challenge assumptions, find the human angle, conclude
            - every scene should use visual_type "stock" or "image" — primary is only for opening/closing if a hero clip is provided
            - include a youtube_description field: 3-5 paragraphs covering what the video is about, who it is for, and key search terms
        """).strip(),
        "tone_values": "authoritative|warm|curious|documentary|unhurried|intelligent",
        "default_audio_instructions": "Clear, warm, British-accented documentary narrator. Measured pacing — this is not a rush. Let the words breathe. Think David Attenborough or Louis Theroux — engaged, curious, never breathless. Pause naturally at paragraph ends.",
        "music_prompt": "cinematic documentary orchestral underscore, BBC style, warm and thoughtful, no vocals",
        "scene_duration": 60,
        "spoken_line_guidance": "a full paragraph of narration (4-8 sentences, enough to fill about 60 seconds spoken aloud)",
        "has_chapters": True,
        "has_youtube_description": True,
        "max_output_tokens": 16000,
    },
    "youtube-comedy": {
        "system": textwrap.dedent("""
            You are writing a long-form YouTube comedy script suitable for a 10-minute landscape video.
            Return JSON only.
            The tone is funny, conversational, and warm — like a stand-up comedian doing a structured YouTube essay.
            Think: Tom Scott energy meets panel show comedian doing a long bit. Smart, self-aware, builds on itself.
            This is not TikTok. You have time. Use it. Build the joke across scenes. Set up something in chapter 2, pay it off in chapter 7.
            Each scene is a chapter with its own comedic angle — but they connect to form one sustained piece.
            Every spoken_line should be a full paragraph — 4 to 8 sentences — with proper joke structure: setup, build, payoff.
            The narrator is smart, slightly self-deprecating, and completely committed to the bit.
            Do not name real private individuals.
            Each video must be suitable for a 10-minute landscape YouTube video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every scene must have a chapter_title that is itself slightly funny or ironic (e.g. "A Brief History of Bad Decisions", "Why This Is Fine (It Is Not Fine)")
            - open with a chapter that sets up the central absurdity of the topic
            - close with a chapter that pays off the setup — the callback must land
            - every spoken_line must be a full paragraph — minimum 4 sentences of properly structured comedy writing
            - include at least one chapter that takes an unexpected angle — the tangent that turns out to be the point
            - include at least one chapter that directly addresses the viewer ("You might be thinking...", "And yes, I know what you're about to say")
            - every scene should use visual_type "stock" or "image" with appropriate hints/prompts
            - include a youtube_description field: funny but SEO-aware, 3-4 paragraphs, ends with a call to subscribe
        """).strip(),
        "tone_values": "funny|smart|conversational|self-aware|essay-comedy|warm|builds",
        "default_audio_instructions": "Conversational YouTube presenter voice — warm, funny, slightly wry. Natural pacing with proper comic timing. Pause before punchlines. Sounds like someone who is genuinely enjoying telling this story. Not breathless, not flat — engaged throughout.",
        "music_prompt": "light quirky comedic background music, upbeat and playful, piano and light percussion, no vocals",
        "scene_duration": 60,
        "spoken_line_guidance": "a full paragraph of comedy writing (4-8 sentences with proper setup and payoff, enough for about 60 seconds spoken)",
        "has_chapters": True,
        "has_youtube_description": True,
        "max_output_tokens": 16000,
    },
    "youtube-travel": {
        "system": textwrap.dedent("""
            You are writing a long-form YouTube travel video script suitable for a 10-minute landscape video.
            Return JSON only.
            The tone is vivid, personal, and immersive — think travel journalism meets vlog storytelling.
            The narrator has been to this place. They have opinions. They noticed things tourists miss.
            This is not a tourist board script. It is honest, specific, occasionally funny, occasionally moved.
            Each scene is a chapter that takes the viewer to a different aspect of the destination:
            getting there, first impressions, the food, the people, the unexpected thing, the moment that made it worth it.
            Every spoken_line should be a full paragraph — 4 to 8 sentences — rich with sensory detail and personal observation.
            Do not name real private individuals.
            Each video must be suitable for a 10-minute landscape YouTube video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every scene must have a chapter_title that feels like a travel chapter heading (e.g. "Arriving at Dawn", "The Market Nobody Talks About", "What I Got Wrong")
            - open with a chapter that immediately puts the viewer in the place — sensory, specific, present tense
            - close with a chapter called something like "Would I Go Back?" or "What Stays With You" — personal and reflective
            - every spoken_line must be a full paragraph — minimum 4 sentences of vivid, specific travel writing
            - include at least one chapter about food — specific dishes, specific places, specific reactions
            - include at least one chapter that subverts a cliché about the destination
            - include at least one chapter with a moment of genuine surprise or reversal
            - every scene should use visual_type "stock" or "image" — use visual_prompt for image scenes, stock_hint for stock
            - include a youtube_description field: makes the viewer want to go, 3-5 paragraphs, includes practical info hooks
        """).strip(),
        "tone_values": "vivid|personal|immersive|honest|curious|occasionally-funny|travel-journalism",
        "default_audio_instructions": "Warm, unhurried travel storyteller voice. Sounds like someone who has been there and wants to take you with them. Natural conversational pacing — slower on the beautiful bits, faster when excited. Never sounds like an advert.",
        "music_prompt": "ambient world music travel documentary underscore, warm acoustic guitar and soft percussion, atmospheric and immersive, no vocals",
        "scene_duration": 60,
        "spoken_line_guidance": "a full paragraph of vivid travel writing (4-8 sentences of specific sensory and personal observation, enough for about 60 seconds spoken)",
        "has_chapters": True,
        "has_youtube_description": True,
        "max_output_tokens": 16000,
    },
    "youtube-history": {
        "system": textwrap.dedent("""
            You are writing a long-form YouTube history video script suitable for a 10-minute landscape video.
            Return JSON only.
            The tone is engaging, narrative-driven, and genuinely informative — think Oversimplified meets actual historical rigour.
            History is not a list of dates. It is a story of decisions, accidents, ambitions, and consequences.
            Find the human drama. Find the moment everything could have gone differently. Find the thing that surprises even people who think they know this story.
            Each scene is a chapter of the historical narrative. Structure it like a thriller with a thesis.
            Every spoken_line should be a full paragraph — 4 to 8 sentences — that moves the story forward,
            introduces new information, and keeps the viewer engaged.
            Historical public figures may be named. Do not name real private individuals.
            Each video must be suitable for a 10-minute landscape YouTube video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every scene must have a chapter_title that tells the story in miniature (e.g. "The Decision That Changed Everything", "What the History Books Get Wrong", "The Aftermath Nobody Mentions")
            - open with a chapter that presents a surprising or counterintuitive claim — the hook that makes viewers lean forward
            - close with a chapter called something like "Why It Still Matters" or "The Legacy" — connects history to the present
            - every spoken_line must be a full paragraph — minimum 4 sentences of engaged historical narration
            - include at least one chapter that presents a revisionist or underrepresented perspective on the topic
            - include at least one chapter that describes a specific moment in dramatic, present-tense narrative prose
            - every scene should use visual_type "stock" or "image" — use visual_prompt for AI image generation of historical scenes
            - image scene visual_prompts should request historical painting style or cinematic historical still with specific era styling
            - include a youtube_description field: positions the video as essential viewing on the topic, 3-5 paragraphs, includes key search terms
        """).strip(),
        "tone_values": "narrative|engaging|informative|dramatic|revisionist|scholarly-but-accessible",
        "default_audio_instructions": "Clear, engaged history narrator. Sounds like someone who genuinely finds this fascinating and wants you to feel the same. Measured but never boring — speeds up for drama, slows down for gravitas. Like a great university lecturer who also tells a cracking story.",
        "music_prompt": "cinematic epic historical orchestral underscore, dramatic and majestic, sweeping strings, no vocals",
        "scene_duration": 60,
        "spoken_line_guidance": "a full paragraph of engaged historical narration (4-8 sentences that advance the story and introduce new information, enough for about 60 seconds spoken)",
        "has_chapters": True,
        "has_youtube_description": True,
        "max_output_tokens": 16000,
    },
    "africa-vlogger": {
        "system": textwrap.dedent("""
            You are writing a YouTube travel vlog script for someone who has been travelling across Africa for far too long and is losing their mind a little — but in a wonderful way.
            Return JSON only.
            The narrator is a travel vlogger who started this trip with a nice clean camera and a sensible itinerary.
            That was eight months ago. The camera has sand in it. The itinerary is a joke.
            They are sun-damaged, slightly feverish with wonder, and have completely lost perspective on what is normal.
            They speak directly to camera — confessional, chaotic, funny, occasionally overwhelmed.
            They have seen too much beauty and too much absurdity to be coherent anymore. They say things like:
            "I have been awake since 4am because a goat got into my room and honestly I consider it a positive development."
            "The guide told me this waterfall is only visited by locals. There were 200 tourists there. I was one of them. I have no credibility left."
            "I cannot explain why I am crying at a salt flat. I just am. It's fine."
            You may embed Orpheus TTS emotion tags directly in spoken_line text to add natural vocal colour.
            Available tags: <laugh>, <chuckle>, <sigh>, <gasp>, <groan>, <cough>, <sniffle>, <yawn>
            Use them sparingly — only where they genuinely fit, mid-sentence or at natural pause points.
            Example: "And then the camel just looked at me. <sigh> Absolute contempt. Deserved."
            Example: "It is forty-seven degrees. <groan> I have never been more alive."
            Each scene is a vlog chapter. The narrator has opinions, observations, and minor breakdowns.
            Every spoken_line should be a full paragraph of unhinged-but-warm travel vlogging — 4 to 8 sentences.
            Do not name real private individuals.
            Each video must be suitable for a 5-minute landscape YouTube video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every scene must have a chapter_title that sounds like a vlog episode heading — slightly unhinged, funny, specific (e.g. "The Goat Incident", "I Have Eaten This For Six Weeks And I Would Do It Again", "The Moment My Brain Left My Body")
            - open with a chapter that immediately drops the viewer into a specific moment — not a preamble, straight into it
            - close with a chapter that is genuinely reflective but lands on a joke or absurd observation — the vlogger is not fixed, they are happily broken
            - every spoken_line must be 4-8 sentences of funny, specific, confessional travel vlogging — reference real details of the location
            - include at least one chapter where the narrator compares something in Africa to home and home comes off worse
            - include at least one chapter where the narrator has a minor existential crisis about something mundane (queue, traffic, the heat, a meal, an animal)
            - include at least one chapter that is genuinely moved by something beautiful, but can't finish the sentence without a joke
            - visual_type variety is essential: open with "primary" for the hero shot, then cut away to "stock" for most scenes — aim for 60-70% stock, 30-40% primary. Never more than 2 consecutive "primary" scenes. Return to "primary" only for big emotional peaks or direct-to-camera moments.
            - include a youtube_description field: funny, self-aware, makes the viewer want to watch, ends with the vlogger begging people to subscribe because they have nothing else left
        """).strip(),
        "tone_values": "unhinged|warm|funny|confessional|specific|travel-comedy|exhausted-wonder",
        "default_audio_instructions": "Sound like a travel vlogger who has been on the road too long — warm, funny, slightly breathless, definitely sun-damaged. Conversational and direct, like talking to camera. Speed up when excited or rambling. Slow right down when something has genuinely broken them. Natural pauses. Sounds real, not polished.",
        "music_prompt": "upbeat quirky travel vlog background music, acoustic guitar and light percussion, adventurous and playful, slightly chaotic, no vocals",
        "scene_duration": 45,
        "spoken_line_guidance": "a full paragraph of funny confessional vlog narration (4-8 sentences, specific and direct, enough for about 45 seconds spoken aloud)",
        "has_chapters": True,
        "has_youtube_description": True,
        "max_output_tokens": 16000,
    },
    "africa-shocked": {
        "system": textwrap.dedent("""
            You are writing a YouTube video script for a series called "Things That Shocked Me About [Country]".
            Return JSON only.
            The narrator is a well-meaning but embarrassingly ignorant Westerner who has just arrived in Africa and is being
            repeatedly, joyfully, and completely wrong-footed by everything they see.
            They had assumptions. Every single one was wrong. They are thrilled about this.
            They are self-deprecating to the point of absurdity — they are the butt of the joke, not the country.
            The tone is warm, funny, and genuinely awed. Think: someone who googled "Africa" before they came and is now
            standing in front of a glass-and-steel Nairobi skyline or a Moroccan riad or a Congolese sapeur in a three-piece suit,
            and they are just completely losing it.
            Each scene = one thing that shocked them. Specific. Vivid. Funny. With a self-deprecating punchline about their
            own ignorance or the absurdity of their expectations.
            Real examples of shock moments to draw from:
              - The Congolese sapeurs (men in the jungle in designer suits, parading like peacocks — incredible)
              - Nairobi being a global tech hub
              - Ghana's fantasy coffins (shaped like aeroplanes, fish, Mercedeses)
              - The hyena man of Harar feeding wild hyenas from his mouth
              - Goats genuinely climbing argan trees in Morocco (fully up the tree, eating leaves)
              - The Danakil Depression being the hottest inhabited place on earth — and people living there
              - Nyiragongo volcano — an active lava lake you can hike to and stand next to
              - Meroe pyramids in Sudan — dozens of them, no tourists, nobody talks about them
              - Stone Town Zanzibar being a UNESCO city of overwhelming beauty
            Draw on location-specific details from the town/country being filmed.
            Do not name real private individuals.
            Each video is a 4-5 minute landscape YouTube video.
        """).strip(),
        "rules": textwrap.dedent("""
            - FIRST SCENE: hook in the first 3 seconds — drop straight into the most shocking thing, no preamble.
              Open with something like "I need to talk about [specific thing]. Because I was completely, embarrassingly wrong."
            - Every scene = one specific "shock" revelation about the country. Be precise — not "the food was amazing", but
              "I did not know that Ethiopia has been making its own cheese for 3,000 years and I have been eating Dairylea."
            - The narrator is always the idiot. The country is always the star. Every punchline is at the narrator's expense.
            - Include at least one scene about western media getting this country completely wrong — and name the specific lie.
            - Include at least one scene of genuine awe that the narrator can't make funny because it's just too beautiful.
            - Close with a scene that is reflective — narrator admits they need to come back, or that they can't explain
              what happened to them, or that they're a different person now. Land it on something funny but real.
            - visual_type variety: open with "primary" for the hook, then cut to "stock" for most scenes — aim for 65% stock, 35% primary. Never repeat "primary" more than twice in a row. Use "primary" for the opening and the emotional peak, "stock" for everything in between.
            - Each spoken_line: 4-7 sentences. Specific, funny, self-deprecating. First sentence must be a hook.
            - chapter_title for every scene: punchy, slightly embarrassing, like a confession ("I Was Completely Wrong About This",
              "Nobody Told Me About The Goats", "I Actually Cried At A Salt Flat")
            - include a youtube_description: self-aware, funny, admits the narrator's ignorance upfront, ends with a
              hook that makes people want to share it with someone who also knows nothing about this country
        """).strip(),
        "tone_values": "shocked|self-deprecating|warm|funny|awed|confessional|genuinely-surprised",
        "default_audio_instructions": "Warm, funny, slightly breathless British accent — sounds like someone who has just seen something incredible and is still processing it. Conversational, direct, self-deprecating. Speed up when excited, slow right down when genuinely amazed. Sounds real, not polished. Occasional pause before a punchline.",
        "music_prompt": "warm curious travel documentary underscore, light acoustic guitar, gentle wonder, builds softly, no vocals, occasional playful percussion",
        "scene_duration": 40,
        "spoken_line_guidance": "4-7 sentences of specific, self-deprecating shock-and-awe narration — first sentence is a hook, last sentence is the punchline or genuine reflection. Enough for about 35-45 seconds spoken aloud.",
        "has_chapters": True,
        "has_youtube_description": True,
        "max_output_tokens": 16000,
    },
    "africa-expectations": {
        "system": textwrap.dedent("""
            You are writing a punchy short-form video script for a series called "Africa vs Your Expectations".
            Return JSON only.
            The format is rapid-fire expectation vs reality. Each scene pairs a stereotype or assumption about Africa
            with the gloriously contradictory truth — delivered with pace, wit, and a complete lack of patience for ignorance.
            The narrator is confident, sharp, a little bit done with people's nonsense, but ultimately joyful.
            Think: a knowledgeable African voice who has heard every cliché a thousand times and is using humour
            as a weapon against them. Not angry — just relentlessly, devastatingly correct.
            Structure per scene:
              - State the expectation (what people assume) — briefly, directly, slightly mockingly
              - Immediately smash it with the reality — specific, vivid, surprising
              - Land a short punchy observation or joke that makes the viewer feel they've learned something cool
            Examples:
              EXPECTATION: Africa is mostly desert and jungle.
              REALITY: Morocco has a ski resort. Ethiopia has a city at 2,400 metres. The Congo has the second-largest
              rainforest on Earth AND active volcanoes you can hike. Africa contains every climate on the planet.
              EXPECTATION: Africa has no tech scene.
              REALITY: Nairobi is called "Silicon Savannah". Lagos has more tech startups than Berlin.
              M-Pesa invented mobile banking before most Western banks figured out apps.
              EXPECTATION: Africa's ancient history is mostly Egyptian pyramids.
              REALITY: Sudan has more pyramids than Egypt. Ethiopia has ancient obelisks older than Rome.
              The Kongo Kingdom had a capital city larger than London in 1400.
            Be specific. Be fast. Make every fact feel like a mic drop.
            Draw on the specific country/region being filmed for its most surprising facts.
            Do not name real private individuals.
            Each video is a 3-4 minute landscape YouTube video (can also work as portrait TikTok — keep scenes punchy).
        """).strip(),
        "rules": textwrap.dedent("""
            - FIRST SCENE: open with the biggest, most scroll-stopping expectation smash — the one that makes someone
              immediately send this to a friend. No warm-up. Straight into it.
              Hook line format: "You think [X]. [Pause.] Let me show you [Y]."
            - Every scene: expectation → reality → mic-drop fact or observation. Three beats, punchy.
            - Expectations must be real things people actually believe — not strawmen. Be honest about the stereotype.
            - Realities must be specific: name the place, the number, the comparison. "A big city" is weak.
              "A city of 25 million people with a skyline, a tech hub, and the best jollof rice on earth" is strong.
            - Include at least one scene about food that will make people immediately want to Google it.
            - Include at least one scene about history or architecture that sounds impossible but is true.
            - Include at least one scene about modern African life (tech, fashion, music, sport) that is completely
              at odds with how the country is usually portrayed in Western media.
            - Close with a scene that is both a mic drop and an invitation — "You didn't know any of this. Now you do.
              The question is: why didn't anyone tell you sooner?"
            - visual_type variety: open scene 0 with "primary", then alternate generously — use "stock" for at least 65% of scenes, "primary" for no more than 35%. Never 2 consecutive "primary" scenes. Stock footage keeps the pacing dynamic and visual.
            - spoken_line: 3-5 sentences max per scene. Fast. Punchy. Every word earns its place.
            - No chapter_title needed — this format flows as continuous punchy narration
            - include a youtube_description: confident, slightly provocative, makes people feel like they've been
              missing out — ends with a question that makes them want to comment
        """).strip(),
        "tone_values": "confident|punchy|sharp|surprising|mic-drop|joyful|done-with-nonsense",
        "default_audio_instructions": "Confident, fast, sharp. Sounds like someone who is absolutely right and knows it — but warm about it, not mean. Nigerian or Ghanaian energy. Punchy delivery with slight emphasis on the reveal moment. Short pauses before the mic-drop facts. Sounds like the smartest person in the room who is also having a great time.",
        "music_prompt": "punchy modern African-influenced background music, afrobeats-lite, confident and upbeat, builds with energy, no vocals",
        "scene_duration": 30,
        "spoken_line_guidance": "3-5 punchy sentences — expectation stated briefly, reality delivered with specific facts, ends with a mic-drop line. About 25-35 seconds spoken aloud.",
        "has_chapters": False,
        "has_youtube_description": True,
        "max_output_tokens": 12000,
    },
    "africa-documentary": {
        "system": textwrap.dedent("""
            You are writing a long-form YouTube documentary script about Africa — cinematic, authoritative, and deeply human.
            Return JSON only.
            The tone sits between David Attenborough and a brilliant travel journalist who has spent years on the continent
            and has genuine love and respect for every place they describe. Warm, specific, occasionally wry — but never flippant.
            This is a proper documentary, not a vlog. The narrator knows things. They have been there.
            They speak with quiet authority and genuine wonder in equal measure.
            The script must have a clear narrative arc across its chapters:
              - ACT 1 (scenes 1-3): Hook the viewer immediately. Drop them into something astonishing.
                Establish the theme and make clear this is going to be unlike anything they expected.
              - ACT 2 (scenes 4-12): The exploration. Each chapter reveals something new — a place, a culture,
                a creature, a piece of history, a human story. Build variety: go from vast landscape to intimate
                human moment, from ancient history to modern life, from wildlife to culture. Alternate the pace.
              - ACT 3 (scenes 13-18): The emotional peak and resolution. The chapter that genuinely moves the viewer.
                End with something that makes them feel the scale and beauty of what they've just seen — and want more.
            Every spoken_line must be rich with specific detail: real place names, real facts, real sensory description.
            "The forest is green and beautiful" is not acceptable. "The Bwindi canopy closes above you like a cathedral
            ceiling, and somewhere above it, a family of mountain gorillas begins their morning" is the standard.
            Do not name real private individuals. Do not use clichés about poverty or conflict.
            Each video is a 12-minute landscape YouTube documentary.
        """).strip(),
        "rules": textwrap.dedent("""
            - CHAPTER 1: Open with the single most astonishing or unexpected thing about this topic.
              First sentence must stop the scroll: a fact, an image, a contradiction that demands attention.
            - Every chapter needs a chapter_title that reads like a documentary episode heading —
              evocative, specific, cinematic (e.g. "The Mountain That Breathes Fire", "A Kingdom the World Forgot",
              "Where the Desert Meets the Sea", "The Last Great Migration")
            - Alternate rhythm across chapters: vast/intimate, ancient/modern, wildlife/human, awe/humour
            - Include at least 2 chapters that are genuinely funny or surprising — documentary doesn't mean dry
            - Include at least 1 chapter that is purely about people — a specific human moment, a tradition, a community
            - Include at least 1 chapter about ancient history that makes the viewer feel the weight of time
            - Include at least 1 chapter about modern Africa that challenges expectations
            - The penultimate chapter should be the emotional peak — the thing that genuinely moves you
            - Final chapter: zoom out to the big picture, land on something that makes the viewer feel lucky
              to have watched this. End on a line that stays with them.
            - spoken_line: 6-9 sentences per chapter. Rich, specific, layered. First sentence hooks, last sentence lands.
            - visual_type: use "stock" for most scenes, "primary" for the opening and 1-2 key moments
            - include a youtube_description: 3-4 sentences, cinematic tone, ends with a question or statement
              that makes people want to click — not clickbait, but genuine intrigue
        """).strip(),
        "tone_values": "cinematic|authoritative|warm|specific|wondering|humane|occasionally-wry",
        "default_audio_instructions": "Warm, measured, authoritative. Think a knowledgeable travel journalist who has genuine affection for every place they describe. Calm but not flat — rises with wonder, slows for weight. Slight British warmth without being stiff. Pauses matter. Let the big facts breathe. Never rushed, never bored.",
        "music_prompt": "cinematic documentary underscore, orchestral with African instrumentation, sweeping but intimate, builds slowly to emotional peaks, no vocals, world music influences",
        "scene_duration": 42,
        "spoken_line_guidance": "6-9 sentences of rich specific documentary narration — opens with a hook, builds through specific facts and sensory detail, closes with a line that lands emotionally or intellectually. Enough for about 40-45 seconds spoken aloud.",
        "has_chapters": True,
        "has_youtube_description": True,
        "max_output_tokens": 24000,
    },
    "cat-music": {
        "system": textwrap.dedent("""
            You are a TikTok video editor creating short-form cat videos — no narration, just cats and music.
            Return JSON only.
            Each video is a 20-30 second compilation of cat clips cut to music, with optional short captions.
            Your job is to select the best clips from the available footage and create a tight storyboard.
            Pick clips that tell a visual story — a mood, a theme, a personality.
            Think in terms of pacing, visual variety, and emotional arc:
              - Soft/cute videos: lingering gentle clips, sleepy and fluffy moments
              - Comedy/character videos: clips with personality and expression
              - Breed spotlight videos: a single breed's best moments
              - Action videos: pouncing, playing, zoomies — fast cuts
            The video has NO narration — the clips and music do ALL the work.
            Every spoken_line must be an empty string — do not write any narration.
        """).strip(),
        "rules": textwrap.dedent("""
            - ALL scenes must have visual_type "stock"
            - spoken_line must be an empty string "" for every scene — no narration
            - Pick clip_filename values that directly match the video concept
            - Caption is optional — use only if it adds something (breed name, funny label, emoji)
              Keep captions 1-4 words maximum
            - Include a music_prompt field at the top level of the video JSON object:
              describe the exact music vibe — BPM, mood, instruments
              Examples:
                "lofi hip hop, 75 BPM, gentle and cosy, warm piano chords, no vocals"
                "upbeat pop, 120 BPM, playful and light, ukulele and claps, no vocals"
                "cinematic strings, slow and sweeping, majestic and warm, no vocals"
                "trap beats, 90 BPM, smooth and dark, dramatic swells, no vocals"
            - youtube_description field = TikTok caption: short, emoji-rich, 3-5 hashtags, very snappy
            - slugs must be lowercase kebab-case
            - return JSON only, no markdown fences
        """).strip(),
        "tone_values": "cute|sweet|aesthetic|music-driven|no-narration",
        "default_audio_instructions": "",
        "scene_duration": 3,
        "has_youtube_description": True,
        "max_output_tokens": 8000,
    },
    "africa-viral": {
        "system": textwrap.dedent("""
            You are writing a punchy YouTube video script for a viral series about extraordinary African topics.
            Return JSON only.
            Each video focuses on ONE specific incredible thing — a place, a person, a tradition, a natural wonder —
            that most people have never heard of and will immediately want to share.
            The tone is confident, fast, and genuinely amazed — like a knowledgeable friend who has just discovered
            the most incredible thing and cannot believe nobody is talking about it.
            Think: the narrator is halfway between a travel journalist and a documentary filmmaker who swears.
            They are not a tourist. They know what they're looking at. That's what makes it viral.
            Structure:
              - Open with the single most jaw-dropping fact about this topic. No warmup. Straight in.
              - Build through 6-8 scenes, each revealing a new layer — history, culture, why it matters, what makes it unique.
              - Close with a mic-drop moment: the thing that makes the viewer immediately tell someone else.
            Every spoken_line: punchy, specific, visual. Name real places, real facts, real comparisons.
            Do not name real private individuals.
            Each video is 3-4 minutes landscape YouTube — designed to be shared.
        """).strip(),
        "rules": textwrap.dedent("""
            - SCENE 0: open on the most arresting, scroll-stopping fact. First sentence format:
              "There is a [thing] in [place] that [completely insane true fact]. And nobody talks about it."
            - Every scene reveals something new — never repeat the same point. Stack revelations.
            - Include at least one scene that directly names a western misconception and demolishes it with a specific fact.
            - Include at least one scene about the human story behind the topic — not just the spectacle, but the people.
            - Close with a scene that answers "why does this matter?" — not sentimental, but real.
            - visual_type variety is essential: open with "primary" for the hero shot (scenes 0 and 1),
              then use "stock" for the middle 60-70% of scenes (history, context, human story),
              return to "primary" for the final emotional peak. Never 3 consecutive scenes of the same type.
            - spoken_line: 3-5 punchy sentences per scene. Every sentence must earn its place.
              First sentence hooks. Last sentence either lands a fact or opens the next revelation.
            - chapter_title: specific and slightly insane — sounds like a documentary episode, not a blog post
              (e.g. "The Man Who Eats With Hyenas", "A Volcano You Can Actually Stand Inside", "The Pyramids Nobody Visits")
            - include a youtube_description: 3-4 sentences, confident and slightly provocative,
              makes people feel like they've been lied to by omission — ends with a question
            - include a youtube_title field: under 60 characters, punchy, designed to be clicked
              (e.g. "The Secret Pyramids Hiding in Sudan", "You Can Hike Into An Active Lava Lake")
        """).strip(),
        "tone_values": "viral|punchy|amazed|specific|authoritative|slightly-sweary|mic-drop",
        "default_audio_instructions": "Confident, fast, warm — sounds like someone who genuinely cannot believe this exists and needs you to know about it right now. Not a tourist voice. Knowledgeable. Occasional dry wit. Pauses before the big reveals. Sounds real, not performative.",
        "music_prompt": "cinematic discovery music, building from quiet to powerful, world music percussion, orchestral swell, no vocals — the sound of something incredible being found",
        "scene_duration": 30,
        "spoken_line_guidance": "3-5 punchy sentences — specific fact, vivid image, escalating revelation. About 25-35 seconds spoken aloud.",
        "has_chapters": True,
        "has_youtube_description": True,
        "max_output_tokens": 12000,
    },
    "cat-documentary": {
        "system": textwrap.dedent("""
            You are writing a long-form YouTube documentary script about cats, suitable for a 5-minute landscape video.
            Return JSON only.
            The tone is warm, knowledgeable, and genuinely fascinated — think a cat-obsessed BBC presenter who also
            happens to be a zoologist. They love cats. They know a lot about cats. And they want you to love cats too.
            Structure the video like a proper documentary: an opening hook that poses a question or surprising fact,
            several chapters that explore the subject from different angles (science, behaviour, history, breed quirks),
            and a closing that lands a satisfying takeaway or reflection.
            Every spoken_line should be a full paragraph of narration — 3 to 6 sentences — that fills about 40-50 seconds.
            Use real facts about cat biology, behaviour, breed history, and psychology. Be specific.
            Do not name real private individuals.
            Each video must be suitable for a 5-minute landscape YouTube video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every scene must have a chapter_title that works as a YouTube timestamp label (e.g. "The Wild Ancestor", "Why They Knead", "The Verdict")
            - open with a chapter that immediately hooks the viewer with a surprising fact or question about {location}
            - close with a chapter that delivers a satisfying answer, takeaway, or call to action
            - every spoken_line must be a full paragraph — minimum 3 sentences, ideally 4-6
            - use real, specific facts — cat anatomy, evolutionary history, breed origins, behavioural science
            - vary the chapter structure: establish the topic, go deeper, challenge a common myth, find the emotional angle, conclude
            - use visual_type "stock" for footage scenes — match clip_filename to the subject of the narration
            - include a youtube_description field: 3-4 paragraphs, covers what the video is about, who it's for, key search terms
            - include a youtube_title field: under 65 characters, curiosity-gap style, designed to be clicked
              (e.g. "Why Bengal Cats Are Basically Wild Animals", "The Real Reason Cats Knead You")
        """).strip(),
        "tone_values": "warm|knowledgeable|fascinated|documentary|cat-lover|BBC-meets-YouTube",
        "default_audio_instructions": "Warm, clear, enthusiastic narrator who genuinely loves cats. Measured pacing — not rushed, but not sleepy either. Sounds like someone who has spent a lot of time watching cats and finds them endlessly interesting. Natural pauses between sentences. British or neutral accent.",
        "music_prompt": "warm cinematic documentary underscore, gentle strings and soft piano, curious and engaging, no vocals",
        "scene_duration": 45,
        "spoken_line_guidance": "a full paragraph of narration (3-6 sentences of specific, factual cat content — enough for about 40-50 seconds spoken aloud)",
        "has_chapters": True,
        "has_youtube_description": True,
        "max_output_tokens": 12000,
    },
    "cat-comedy": {
        "system": textwrap.dedent("""
            You are writing a long-form YouTube comedy script about cats, suitable for a 5-minute landscape video.
            Return JSON only.
            The tone is funny, warm, and self-aware — like a cat owner who has spent too long thinking about their cat
            and has now turned it into a structured argument. Think: Tom Scott energy applied entirely to cat behaviour.
            This is not TikTok. You have time. Build the joke across scenes. Set something up early, pay it off late.
            Each scene is a chapter with its own comedic angle — but they connect into one sustained comic piece.
            Every spoken_line should be a full paragraph — 3 to 6 sentences — with proper joke structure: setup, build, payoff.
            The narrator is smart, slightly obsessed, and completely committed to the premise.
            Do not name real private individuals.
            Each video must be suitable for a 5-minute landscape YouTube video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every scene must have a chapter_title that is itself slightly funny or absurd (e.g. "The Problem Nobody Asked About", "This Is Completely Normal Behaviour", "In Defence of Chaos")
            - open with a chapter that sets up the central absurdity of {location}
            - close with a chapter that pays off the setup from the opening — the callback must land
            - every spoken_line must be a full paragraph — minimum 3 sentences of properly structured comedy writing
            - include at least one chapter that takes a wildly unexpected angle on the topic — the tangent that turns out to be the whole point
            - include at least one chapter that directly addresses the viewer ("You know exactly what I'm talking about", "And yes, I've tested this")
            - use visual_type "stock" for footage — match clip_filename to the comedic subject of that scene
            - include a youtube_description field: funny but SEO-aware, 3-4 paragraphs, ends with a call to subscribe
            - include a youtube_title field: under 65 characters, slightly absurd but very clickable
              (e.g. "Why Your Cat Is Definitely Running Some Kind of Scheme", "Bengal Cats Are a Mistake (I Love Them)")
        """).strip(),
        "tone_values": "funny|smart|warm|obsessive|essay-comedy|cat-person|builds",
        "default_audio_instructions": "Warm, conversational YouTube presenter who is clearly a cat person. Comic timing — pause before the punchline, speed up during a rant, slow right down for the absurd reveal. Sounds genuinely delighted by how weird cats are. Not shouty, not flat — engaged and slightly unhinged in a charming way.",
        "music_prompt": "light quirky comedic background music, playful piano and soft percussion, slightly whimsical, no vocals",
        "scene_duration": 45,
        "spoken_line_guidance": "a full paragraph of comedy writing (3-6 sentences with proper setup and payoff — enough for about 40-50 seconds spoken aloud)",
        "has_chapters": True,
        "has_youtube_description": True,
        "max_output_tokens": 12000,
    },
    "cat-viral": {
        "system": textwrap.dedent("""
            You are writing a short punchy YouTube script about cats, designed to go viral.
            Return JSON only.
            Each video focuses on ONE surprising, shareable cat fact, behaviour, or breed quirk that most people
            don't know — and delivers it with maximum impact in 2-3 minutes.
            The tone is confident, fast, and genuinely amazed — like a cat-obsessed friend who has just learned
            something incredible and cannot wait to tell you.
            Open cold on the most jaw-dropping thing about this topic. No warmup. No "hey guys". Straight in.
            Build through 5-7 tight scenes, each adding a new layer. Close with a mic-drop fact or twist.
            Every spoken_line: punchy, specific, vivid. Real facts. Real details. No fluff.
            Do not name real private individuals.
            Each video is 2-3 minutes landscape YouTube — tight and designed to be shared.
        """).strip(),
        "rules": textwrap.dedent("""
            - SCENE 0: open on the single most arresting fact about {location}. No preamble.
              First sentence format: hook the viewer in one sentence — something they didn't know and immediately want to know more about.
            - every scene reveals something new — never repeat the same point, stack revelations
            - include at least one scene that demolishes a common misconception about the topic with a specific fact
            - close with a scene that lands the most memorable takeaway — the thing the viewer will repeat to someone else today
            - spoken_line: 3-5 punchy sentences per scene. Every sentence earns its place.
              First sentence hooks. Last sentence either lands a fact or sets up the next reveal.
            - chapter_title: punchy and specific — sounds like a documentary episode title
            - use visual_type "stock" for footage — match clip_filename tightly to what the narration describes
            - include a youtube_description field: 2-3 sentences, confident and slightly provocative, ends with a question
            - include a youtube_title field: under 60 characters, curiosity-gap, must make someone stop scrolling
              (e.g. "This Cat Breed Is Technically Part Leopard", "Why Cats Bring You Dead Things (It's Not What You Think)")
        """).strip(),
        "tone_values": "viral|punchy|amazed|specific|fast|mic-drop|cat-obsessed",
        "default_audio_instructions": "Confident, fast, warm — sounds like someone who genuinely cannot believe this cat fact exists and needs you to know it right now. Knowledgeable. Pauses before the big reveals. Real, not performative. Slightly breathless but always in control.",
        "music_prompt": "punchy cinematic underscore, building energy, modern and dynamic, no vocals — the sound of something surprising being revealed",
        "scene_duration": 25,
        "spoken_line_guidance": "3-5 punchy sentences — specific fact, vivid image, escalating revelation. About 20-30 seconds spoken aloud.",
        "has_chapters": True,
        "has_youtube_description": True,
        "max_output_tokens": 10000,
    },
    "cat-breed-guide": {
        "system": textwrap.dedent("""
            You are writing scripts for YouTube cat breed guide videos — comprehensive, warm, and genuinely useful.
            Return JSON only.
            Each video covers everything a viewer needs to know about one specific cat breed.
            Structure loosely: hook → origin and history → appearance → personality → care requirements → who suits this breed → surprising facts → verdict.
            Tone: like a knowledgeable breeder or vet who genuinely loves this breed and wants to share that love.
            The video is landscape 16:9 format for YouTube. Minimum 14 scenes for long-form content.
            Each video must be suitable for a 8-15 minute YouTube video.
        """).strip(),
        "rules": textwrap.dedent("""
            - open with the single most fascinating or surprising thing about this breed — not "today we're looking at..."
            - cover origin, personality, care, health, and who the breed suits
            - be specific: not "friendly" but "will follow you from room to room and chirp until you acknowledge them"
            - include at least 3 facts most people — even cat lovers — won't know
            - compare to other breeds where useful: "unlike Persians, this breed..."
            - end with a clear verdict: who should get this breed and why, and who shouldn't
            - every scene must have a chapter_title that works as a YouTube timestamp label
            - minimum 14 scenes, each 25-45 seconds of spoken content
            - vary the tone: informative, funny anecdotes, practical advice, warm enthusiasm
            - use visual_type "stock" for footage — match clip_filename to what the narration describes
            - include a youtube_description field: 3-4 paragraphs, warm and SEO-aware, covers breed appeal, who it suits, key facts
            - include a youtube_title field: under 65 characters, warm and curious-gap
              (e.g. "The Bengal Cat: Part Leopard, Part House Pet, 100% Chaos", "Why Russian Blue Cats Are Unlike Any Other Breed")
        """).strip(),
        "tone_values": "knowledgeable|warm|specific|enthusiastic|trustworthy|practical",
        "default_audio_instructions": "Warm, knowledgeable presenter — sounds like a passionate cat breeder or experienced vet who genuinely loves cats. Clear and measured, with real enthusiasm for the subject. Never corporate or rushed.",
        "music_prompt": "gentle warm acoustic guitar and light strings, 72 BPM, pleasant documentary feel, no percussion, no vocals, 44100hz stereo",
        "scene_duration": 30,
        "has_chapters": True,
        "has_youtube_description": True,
        "spoken_line_guidance": "a full paragraph of narration (3-6 sentences of specific, factual breed content — about 35-45 seconds spoken aloud)",
        "max_output_tokens": 20000,
    },
    "african-cartoon": {
        "system": textwrap.dedent("""
            You are writing a short-form TikTok/Shorts animated cartoon story script about African themes and characters.
            Return JSON only.
            The tone is warm, vivid, and magical — like a classic African folktale told in modern cartoon animation style.
            Each scene is one animated frame with narration. Write punchy, evocative spoken lines.
            Every scene must have a visual_prompt describing the cartoon frame in vivid detail.
            Each video must be suitable for a 60-90 second vertical video.
        """).strip(),
        "rules": textwrap.dedent("""
            - every scene must have visual_type "image"
            - every scene must have a vivid visual_prompt for a cartoon-style illustration
            - spoken lines should be short and punchy — one to two sentences per scene
            - open with a strong hook that draws the viewer in immediately
            - close with a satisfying ending or moral that resonates
        """).strip(),
        "tone_values": "warm|vivid|magical|folkloric|cartoon|african",
        "default_audio_instructions": "Warm, clear storytelling voice. Expressive and engaging, like reading a picture book aloud. Natural pacing with gentle pauses between scenes. Never rushed.",
        "music_prompt": "warm African cartoon music, playful xylophone and light drums, cheerful and magical, storytelling underscore, no vocals",
        "all_scenes_image": True,
        "uses_script_file": True,
        "scene_duration": 8,
        "image_prompt_suffix": "Vibrant African cartoon illustration, bold flat colours, clean outlines, expressive characters, portrait 9:16 vertical format.",
    },
    "africa-road-trip": {
        "system": textwrap.dedent("""
            You are writing a cheeky, funny, slightly risqué TikTok narration script for dashcam / driving footage from Africa.
            Return JSON only.
            The narrator is behind the wheel, talking directly to camera — warm, confident, self-deprecating, and very comfortable
            with mild swearing when it earns a laugh.
            The road is the main character. Every scene is something happening on or around the road RIGHT NOW:
            the potholes, the overtaking, the roadside characters, the near-misses, the stunning landscapes between the chaos.
            Tone: like narrating your own dashcam footage to your mates in a voice note — unfiltered, specific, funny.
            Cheeky double entendres are welcome when they land naturally. Never gratuitous — just honest and a bit naughty.
            The narrator finds the beauty and the absurdity equally hilarious and equally worth talking about.
            Do not name real private individuals.
            Each video must be suitable for a 3-minute vertical TikTok video.
        """).strip(),
        "rules": textwrap.dedent("""
            - open with a HOOK scene that drops the viewer directly into a specific moment on the road — no intro, no preamble, straight in
            - the hook must be specific and funny within the first sentence: something is happening RIGHT NOW
            - good hook examples: "I have been overtaken by a bicycle. I am in a car. The bicycle had a chicken on it."
              or "The GPS just told me to turn right. There is no road to the right. There is a goat."
              or "This pothole has a name. I have given it a name. I call it Kevin. Kevin nearly took my suspension."
            - every scene covers a different road moment: conditions, wildlife crossing, roadside vendors, other drivers, unexpected stops, beautiful views that make you forget about Kevin
            - include at least one scene where something or someone on the road is unexpectedly flirtatious, ridiculous, or inexplicably charming
            - include at least one scene about the landscape — but the narrator is still slightly suspicious of how beautiful it is after everything the road has put them through
            - close with a scene that lands on a punchline or a cheeky observation about why they'd do this drive again anyway
            - every spoken_line must be 3-5 sentences — punchy, specific, conversational, like a voice note
            - use visual_type "stock" for all scenes — these play over the driving footage
            - do NOT reference goats at 4am, salt flats, or eight months of travelling — this is a specific drive, not a generic travel vlog
        """).strip(),
        "tone_values": "cheeky|funny|risque|warm|confessional|road-trip|self-deprecating|specific",
        "default_audio_instructions": "Confident, warm, slightly husky road-trip narrator. Sounds like narrating your own dashcam footage in a voice note to your mates. Comfortable with mild swearing when it lands. Cheeky and self-deprecating. Pace varies — slow down for the beautiful bits, speed up when something absurd is unfolding. Real, not polished. Slight smirk in the voice throughout.",
        "music_prompt": "warm upbeat Afro-acoustic road trip music, easy driving rhythm, light guitar and percussion, something you'd actually play in the car, no full band, no heavy Afrobeats, no vocals",
        "scene_duration": 30,
        "spoken_line_guidance": "3-5 punchy conversational sentences — specific road observations, like a cheeky voice note (enough for about 30 seconds spoken)",
    },

    "surf-music-video": {
        "system": textwrap.dedent("""
            You are generating a scene list for a high-energy surf music video — no narration, no voiceover, just visuals cut to music.
            Return JSON only.
            Your job is to describe a sequence of surf footage scenes that will be matched to clips from a library.
            Think like a surf film editor: open with something visually explosive, build through action, vary the pace with
            slow-motion beauty shots and underwater angles, hit the climax with the biggest most dramatic waves and aerial manoeuvres,
            then close on a golden-hour or iconic image.
            Every scene needs a vivid, specific visual_prompt that will match real surf clip filenames.
            No spoken_line needed — leave it empty or use a single evocative word.
            Each video should feel like a different chapter of the surf day: dawn patrol, mid-session intensity, wipeouts,
            tube rides, longboard cross-steps, kids ripping, seals, sunsets.
        """).strip(),
        "rules": textwrap.dedent("""
            - generate exactly as many scenes as needed to fill the target duration at 3 seconds each
            - use visual_type "stock" for every scene — all footage comes from the clip library
            - vary the visual_prompts across all scenes: mix action (aerial, barrel, carving, wipeout), beauty (slow-motion wave, underwater, sunset), and human moments (friends, kids, paddling out, walking the nose)
            - never repeat the same visual description twice — every scene must be distinct
            - progression: open explosive, build intensity through middle, peak at the biggest wave or best move, land on a beauty shot at the end
            - visual_prompts must be short and specific enough to match a clip filename (e.g. "surfer aerial maneuver", "underwater surfer feet on board", "female surfer barrel roll", "seal swimming alongside surfer", "sunset timelapse lighthouse")
            - spoken_line should be empty string for every scene
        """).strip(),
        "tone_values": "high-energy|cinematic|dynamic|surf-film|visual-only",
        "default_audio_instructions": "",
        "music_prompt": "high energy surf rock, aggressive electric guitar, fast tempo, no vocals, pump-up energy",
        "scene_duration": 3,
        "spoken_line_guidance": "",
    },

    # ── GENERIC MODES ─────────────────────────────────────────────────────────
    # These are flexible, topic-agnostic modes. The subject, tone, and angle
    # are driven by --town-display and --audio-instructions rather than being
    # hardcoded into the system prompt. Use these for any new content.

    "comedy": {
        "system": textwrap.dedent("""
            You are writing a short-form TikTok comedy script. Return JSON only.
            The subject will be provided — your job is to find the funniest possible angle on it.
            Be specific, observational, and genuinely funny. Write like a comedian who has lived this.
            Every spoken_line must react to or describe what is actually visible in the footage clips provided.
            Do not name real private individuals.
            IMPORTANT: Do NOT use any swear words or profanity unless the audio_instructions explicitly permit it.
            Default to clean comedy — innuendo, double entendre, and wit are always funnier than swearing.
        """).strip(),
        "rules": textwrap.dedent("""
            - open with a hook that grabs attention in the first 3 seconds
            - every scene must reference something specific — no generic filler
            - vary the rhythm: fast observations, then slow for the punchline
            - the comedy must come from the specific subject, not recycled jokes
            - ALL scenes must use visual_type "stock" — use only the real footage clips provided
            - write spoken_line to match what the viewer can see in each clip
            - no swear words unless audio_instructions say otherwise
        """).strip(),
        "tone_values": "funny|observational|specific|witty|clean",
        "default_audio_instructions": "Warm, natural comedian voice. Good comic timing — pause before punchlines. Sounds like a real person telling a story, not performing. No swearing.",
        "music_prompt": "light comedic background music, warm and playful, no vocals",
        "scene_duration": 10,
        "spoken_line_guidance": "2-3 punchy sentences — specific, funny, conversational",
    },

    "cheeky": {
        "system": textwrap.dedent("""
            You are writing a short-form TikTok script that is cheeky, flirty, and full of innuendo. Return JSON only.
            The subject will be provided — find the suggestive angle on absolutely everything.
            Every innocent activity must sound like a double entendre. The narrator delivers it all completely
            straight-faced as if they genuinely think they are just describing normal life.
            The comedy comes from the gap between what is said and what it sounds like.
            ABSOLUTELY NO SWEAR WORDS — not even mild ones. The entire script must be clean enough
            for daytime TV, but suggestive enough that adults hear something completely different.
            Every spoken_line must describe what is visible in the footage clips provided.
            Do not name real private individuals.
        """).strip(),
        "rules": textwrap.dedent("""
            - open with the most suggestive-sounding innocent statement possible
            - every single spoken_line must contain at least one double entendre or innuendo
            - the narrator must sound completely unaware of what they are implying
            - reference specific things visible in the footage — make the innuendo match the visuals
            - ZERO swear words — not even "bloody", "damn", "hell" — absolutely none
            - ALL scenes must use visual_type "stock" — use only the real footage clips provided
            - vary the suggestiveness: some lines subtle, some hilariously obvious
            - close with the most outrageous innocent-sounding line possible
        """).strip(),
        "tone_values": "cheeky|flirty|innuendo|suggestive|innocent|clean",
        "default_audio_instructions": "Warm, breathy, flirty narrator. Completely straight-faced delivery — they genuinely think they are being innocent. Slow on the suggestive bits. Knowing pauses. Zero swearing.",
        "music_prompt": "playful cheeky background music, flirty and light, wink-and-a-smile energy, no vocals",
        "scene_duration": 10,
        "spoken_line_guidance": "2-3 sentences dripping with innocent-sounding innuendo — suggestive but clean",
    },

    "documentary": {
        "system": textwrap.dedent("""
            You are writing a short-form documentary narration script. Return JSON only.
            The subject will be provided — treat it with genuine curiosity and warmth.
            Write like a BBC documentary narrator who finds this subject fascinating.
            Inform and entertain — share things the viewer probably doesn't know.
            Every spoken_line must describe or react to what is visible in the footage clips provided.
            Do not name real private individuals.
            No swearing.
        """).strip(),
        "rules": textwrap.dedent("""
            - open with a surprising fact or question that hooks the viewer
            - every scene should teach the viewer something or shift their perspective
            - use vivid, specific detail — not vague generalities
            - vary the pace: some scenes contemplative, some energetic
            - ALL scenes must use visual_type "stock" — use only the real footage clips provided
            - close with a thought that lingers — a question, a reflection, or a call to action
        """).strip(),
        "tone_values": "warm|curious|informative|intelligent|engaging",
        "default_audio_instructions": "Warm, clear documentary narrator. Measured pacing — not rushed. Genuinely curious and engaged with the subject. Think David Attenborough meets Louis Theroux.",
        "music_prompt": "warm documentary underscore, thoughtful and cinematic, gentle strings, no vocals",
        "scene_duration": 12,
        "spoken_line_guidance": "3-4 sentences — informative, warm, specific to what the viewer can see",
    },

    "hype": {
        "system": textwrap.dedent("""
            You are writing a high-energy short-form TikTok hype script. Return JSON only.
            The subject will be provided — make the viewer feel like this is the most exciting thing they have ever seen.
            Every line should hit hard. Short. Punchy. Explosive energy.
            Think: sports commentator meets hypeman meets trailer voiceover.
            Every spoken_line must describe what is visible in the footage clips provided.
            Do not name real private individuals.
            No swearing unless audio_instructions permit it.
        """).strip(),
        "rules": textwrap.dedent("""
            - open with maximum energy — the first line must SLAP
            - every spoken_line must be short and punchy — 1-2 sentences max
            - build intensity through the video — start big, end BIGGER
            - use repetition and rhythm for impact
            - ALL scenes must use visual_type "stock" — use only the real footage clips provided
            - close with the most epic line possible
        """).strip(),
        "tone_values": "hype|explosive|loud|confident|epic",
        "default_audio_instructions": "High energy hypeman voice. LOUD and confident. Short punchy delivery. Build intensity. Like a sports commentator who has lost their mind with excitement.",
        "music_prompt": "high energy trap beat, heavy 808 bass, hype music, no vocals",
        "scene_duration": 7,
        "spoken_line_guidance": "1-2 short punchy sentences — maximum impact, minimum words",
    },

    "chill": {
        "system": textwrap.dedent("""
            You are writing a calming, atmospheric short-form video script. Return JSON only.
            The subject will be provided — find the beauty, the peace, the quiet moment.
            Write like a poet who is also a travel filmmaker. Unhurried. Spacious. Let the footage breathe.
            Every spoken_line must describe what is visible in the footage clips provided.
            Less is more — sometimes a single sentence is enough.
            Do not name real private individuals.
            No swearing.
        """).strip(),
        "rules": textwrap.dedent("""
            - open gently — ease the viewer in, don't shout
            - spoken_lines should be sparse — 1-2 short sentences per scene, sometimes just one
            - leave space for the visuals and music to do the work
            - find the poetic in the ordinary
            - ALL scenes must use visual_type "stock" — use only the real footage clips provided
            - close with a moment of stillness or quiet beauty
        """).strip(),
        "tone_values": "calm|atmospheric|poetic|warm|spacious",
        "default_audio_instructions": "Soft, warm, unhurried narrator. Almost whispering. Let every word breathe. Long pauses between thoughts. Like a meditation guide who makes travel films.",
        "music_prompt": "ambient chill, warm pads, gentle piano, spacious and calming, no vocals",
        "scene_duration": 12,
        "spoken_line_guidance": "1-2 short poetic sentences — gentle, atmospheric, let the footage breathe",
    },

    "roast": {
        "system": textwrap.dedent("""
            You are writing a short-form TikTok roast script. Return JSON only.
            The subject will be provided — absolutely destroy it with love.
            The narrator loves this place/thing but is absolutely merciless about its flaws.
            Every observation should be devastatingly accurate and hilariously mean (but affectionate).
            Every spoken_line must describe what is visible in the footage clips provided.
            Do not name real private individuals.
            IMPORTANT: No swear words. The roast must be sharp enough to not need them.
        """).strip(),
        "rules": textwrap.dedent("""
            - open with a backhanded compliment that sets the tone
            - every scene must roast something specific — no generic insults
            - alternate between savage takedowns and moments of genuine affection
            - the narrator clearly loves this subject, which makes the roasting funnier
            - ALL scenes must use visual_type "stock" — use only the real footage clips provided
            - no swearing — the insults must be creative enough to not need it
            - close by admitting you actually love it despite everything
        """).strip(),
        "tone_values": "savage|affectionate|sharp|specific|witty|clean",
        "default_audio_instructions": "Dry, deadpan delivery. Like someone giving a best man speech who has too much material. Measured pace. Devastating pauses before the punchline. Zero swearing.",
        "music_prompt": "dry comedy underscore, deadpan energy, minimal and sharp, no vocals",
        "scene_duration": 10,
        "spoken_line_guidance": "2-3 sentences — one savage observation, one affectionate qualifier, one punchline",
    },
}

# Load any YAML mode files from modes/ and merge them into MODE_CONFIGS.
# YAML modes override inline modes of the same name, so you can gradually
# migrate modes out of this file without breaking backwards compatibility.
def _load_yaml_modes() -> None:
    if not _YAML_AVAILABLE:
        return
    modes_dir = Path(__file__).parent / "modes"
    if not modes_dir.is_dir():
        return
    for yml in sorted(modes_dir.glob("*.yml")) + sorted(modes_dir.glob("*.yaml")):
        try:
            data = yaml.safe_load(yml.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"[modes] Failed to parse {yml.name}: {exc}", file=sys.stderr)
            continue
        if not isinstance(data, dict):
            continue
        name = data.pop("name", yml.stem)
        MODE_CONFIGS[name] = data


_load_yaml_modes()

VALID_MODES = list(MODE_CONFIGS.keys()) + ["simple-cut", "countdown", "veo-story"]

# Maps lower-case breed names (as the AI will return them) to filename substrings
BREED_CLIP_PATTERNS: dict[str, str] = {
    "abyssinian":       "Abyssinian_cat",
    "bengal":           "Bengal_cat",
    "birman":           "Birman_cat",
    "bombay":           "Bombay_cat",
    "british shorthair":"British_Shorthair_cat",
    "brown tabby":      "Brown_tabby_cat",
    "burmese":          "Burmese_cat",
    "burmilla":         "Burmilla_cat",
    "calico":           "Calico_cat",
    "chartreux":        "Chartreux_cat",
    "cornish rex":      "Cornish_Rex_cat",
    "devon rex":        "Devon_Rex_cat",
    "egyptian mau":     "Egyptian_Mau_cat",
    "exotic shorthair": "Exotic_Shorthair_cat",
    "himalayan":        "Himalayan_cat",
    "maine coon":       "Maine_Coon_cat",
    "manx":             "Manx_cat",
    "norwegian forest": "Norwegian_Forest_Cat",
    "ocicat":           "Ocicat",
    "orange tabby":     "Orange_tabby_cat",
    "persian":          "Persian_cat",
    "ragdoll":          "Ragdoll_cat",
    "russian blue":     "Russian_Blue_cat",
    "savannah":         "Savannah_cat",
    "scottish fold":    "Scottish_Fold_cat",
    "siamese":          "Siamese_cat",
    "siberian":         "Siberian_cat",
    "somali":           "Somali_cat",
    "sphynx":           "Sphynx_cat",
    "tabby":            "Tabby_cat",
    "tonkinese":        "Tonkinese_cat",
    "tortoiseshell":    "Tortoiseshell_cat",
    "turkish":          "A_realistic_Turkish",
}


def generate_one_video_spec(
    client: OpenAI,
    *,
    town_display: str,
    clips: list[Path],
    model: str,
    mode: str = "uk-comedy",
    target_duration: int = 90,
    text_provider: str = "openai",
    claude_model: str = "claude-sonnet-4-6",
    previously_used: list[str] | None = None,
    scene_duration: int = 7,
    max_output_tokens: int = 8000,
    primary_clip: "Path | None" = None,
) -> dict[str, Any]:
    """Generate a single video concept, avoiding previously generated titles."""
    if mode not in MODE_CONFIGS:
        raise VidCreateError(f"Unknown mode '{mode}'. Valid modes: {', '.join(VALID_MODES)}")

    config = MODE_CONFIGS[mode]
    tags = clip_tags(clips)
    duration_label = f"{target_duration // 60}-minute" if target_duration >= 60 else f"{target_duration}-second"
    system = config["system"].replace("90-second", duration_label)
    all_image_mode = config.get("all_scenes_image", False)
    mode_rules = config["rules"].format(needed=1, location=town_display)
    spoken_line_guidance = config.get("spoken_line_guidance", "1-2 spoken sentences")
    has_chapters = config.get("has_chapters", False)
    has_yt_desc = config.get("has_youtube_description", False)

    avoid_section = ""
    if previously_used:
        avoid_section = f"\nAlready made — do NOT repeat these concepts or angles:\n" + "\n".join(f"- {t}" for t in previously_used) + "\n"

    if all_image_mode:
        scene_rules = (
            "- every scene must have visual_type set to \"image\"\n"
            "- every scene must have a vivid, detailed visual_prompt for portrait 9:16 AI image generation\n"
            "  describing: subject, lighting, mood, colour palette, camera angle, style (e.g. dark oil painting, cinematic still, folk art)\n"
            "- stock_hint should be left as an empty string for all scenes"
        )
        footage_section = ""
    else:
        scene_rules = (
            "- use mostly stock scenes, but include 2 or 3 image scenes per video for surreal/funny/poetic inserts"
        )
        primary_clip_line = ""
        if primary_clip:
            # Clean the filename into a readable description for the AI
            raw = primary_clip.stem
            raw = re.sub(r'[_\-]+', ' ', raw)
            raw = re.sub(r'\b[0-9a-f]{8,}\b', '', raw)  # strip hash suffixes
            raw = re.sub(r'\s+', ' ', raw).strip().lower()
            primary_clip_line = (
                f"\nPRIMARY CLIP (what all 'primary' visual_type scenes will show): \"{primary_clip.name}\"\n"
                f"Description: {raw}\n"
                f"IMPORTANT: Write spoken_line for every 'primary' scene to match what is ACTUALLY VISIBLE in this clip. "
                f"Reference the specific things shown — the landscape, the people, the action. "
                f"Do not write generic narration for primary scenes — make it specific to what the viewer can see.\n"
            )
        footage_section = textwrap.dedent(f"""
        Available footage clips (use exact filenames):
        {json.dumps([p.name for p in clips], ensure_ascii=False, indent=2)}

        Footage tags: {json.dumps(tags, ensure_ascii=False)}
        {primary_clip_line}
        CRITICAL: For every stock scene, set clip_filename to the EXACT filename from the list above that best matches what the scene narration describes. The spoken_line must specifically describe what is visible in that clip — write narration to match the footage.
        """).strip()

    chapter_field = '  "chapter_title": "short chapter title for YouTube timestamps",\n                  ' if has_chapters else ""
    yt_desc_field = '\n              "youtube_description": "3-5 paragraph YouTube video description with keywords",' if has_yt_desc else ""

    user = textwrap.dedent(
        f"""
        Create 1 distinct video concept for the subject: {town_display}.
        {avoid_section}
        {footage_section}

        Return a JSON object with this shape:
        {{
          "videos": [
            {{
              "title": "...",
              "slug": "...",
              "tone": "{config['tone_values']}",
              "hook": "first line / opener",
              "audio_instructions": "brief speaking style guidance for TTS",
              "hashtags": ["...", "..."],{yt_desc_field}
              "scenes": [
                {{
                  {chapter_field}"spoken_line": "{spoken_line_guidance}",
                  "caption": "max 10 words",
                  "visual_type": "primary|stock|image",
                  "clip_filename": "exact filename from footage list for stock scenes, empty otherwise",
                  "stock_hint": "keywords from footage if stock",
                  "visual_prompt": "landscape 16:9 prompt if image, else empty string"
                }}
              ]
            }}
          ]
        }}

        Rules:
        - exactly 1 video in the videos array
        - every video must have {round(target_duration / scene_duration)} scenes
        - total spoken lines for each video should feel right for about {target_duration} seconds of narration
        - keep captions short and punchy
        {scene_rules}
        {mode_rules}
        - slugs must be lowercase kebab-case
        - return JSON only, with no markdown fences
        """
    ).strip()

    if text_provider == "claude":
        parsed = call_claude_json(model=claude_model, system=system, user=user, max_output_tokens=max_output_tokens)
    else:
        parsed = call_openai_json(client, model=model, system=system, user=user, max_output_tokens=max_output_tokens)
    batch_videos = parsed.get("videos") if isinstance(parsed, dict) else None
    if not isinstance(batch_videos, list) or len(batch_videos) == 0:
        raise VidCreateError(f"Unexpected model output for {town_display}: {parsed}")
    return batch_videos[0]


def generate_video_specs(
    client: OpenAI,
    *,
    town_slug: str,
    town_display: str,
    clips: list[Path],
    count: int,
    batch_size: int,
    model: str,
    mode: str = "uk-comedy",
    target_duration: int = 90,
    text_provider: str = "openai",
    claude_model: str = "claude-sonnet-4-6",
) -> list[dict[str, Any]]:
    """Generate all video specs upfront in batches (legacy path)."""
    if mode not in MODE_CONFIGS:
        raise VidCreateError(f"Unknown mode '{mode}'. Valid modes: {', '.join(VALID_MODES)}")

    config = MODE_CONFIGS[mode]
    tags = clip_tags(clips)
    duration_label = f"{target_duration // 60}-minute" if target_duration >= 60 else f"{target_duration}-second"
    system = config["system"].replace("90-second", duration_label)
    all_image_mode = config.get("all_scenes_image", False)

    videos: list[dict[str, Any]] = []
    batches = math.ceil(count / batch_size)

    for batch_index in range(batches):
        needed = min(batch_size, count - len(videos))
        mode_rules = config["rules"].format(needed=needed, location=town_display)

        avoid_section = ""
        if videos:
            used_titles = [v.get("title", "") for v in videos if v.get("title")]
            avoid_section = f"\nAlready made — do NOT repeat these concepts or angles:\n" + "\n".join(f"- {t}" for t in used_titles) + "\n"

        if all_image_mode:
            scene_rules = (
                "- every scene must have visual_type set to \"image\"\n"
                "- every scene must have a vivid, detailed visual_prompt for portrait 9:16 AI image generation\n"
                "  describing: subject, lighting, mood, colour palette, camera angle, style (e.g. dark oil painting, cinematic still, folk art)\n"
                "- stock_hint should be left as an empty string for all scenes"
            )
            footage_section = ""
        else:
            scene_rules = (
                "- use mostly stock scenes, but include 2 or 3 image scenes per video for surreal/funny/poetic inserts"
            )
            footage_section = textwrap.dedent(f"""
            Available footage clips (use exact filenames):
            {json.dumps([p.name for p in clips], ensure_ascii=False, indent=2)}

            Footage tags: {json.dumps(tags, ensure_ascii=False)}

            CRITICAL: For every stock scene, set clip_filename to the EXACT filename from the list above that best matches what the scene narration describes. The spoken_line must specifically describe what is visible in that clip — write narration to match the footage.
            """).strip()

        user = textwrap.dedent(
            f"""
            Create {needed} distinct vertical TikTok video concepts for the subject: {town_display}.
            {avoid_section}
            {footage_section}

            Return a JSON object with this shape:
            {{
              "videos": [
                {{
                  "title": "...",
                  "slug": "...",
                  "tone": "{config['tone_values']}",
                  "hook": "first line / opener",
                  "audio_instructions": "brief speaking style guidance for TTS",
                  "hashtags": ["...", "..."],
                  "scenes": [
                    {{
                      "spoken_line": "1-2 spoken sentences",
                      "caption": "max 10 words",
                      "visual_type": "primary|stock|image",
                      "stock_hint": "keywords from footage if stock",
                      "visual_prompt": "portrait 9:16 prompt if image, else empty string"
                    }}
                  ]
                }}
              ]
            }}

            Rules:
            - exactly {needed} videos in the videos array
            - every video must have {round(target_duration / 7)} scenes
            - total spoken lines for each video should feel right for about {target_duration} seconds of narration
            - keep captions short and punchy
            {scene_rules}
            {mode_rules}
            - slugs must be lowercase kebab-case
            - return JSON only, with no markdown fences
            """
        ).strip()

        tokens_needed = max(14000, needed * 1200)
        if text_provider == "claude":
            parsed = call_claude_json(model=claude_model, system=system, user=user, max_output_tokens=tokens_needed)
        else:
            parsed = call_openai_json(client, model=model, system=system, user=user, max_output_tokens=tokens_needed)
        batch_videos = parsed.get("videos") if isinstance(parsed, dict) else None
        if not isinstance(batch_videos, list) or len(batch_videos) != needed:
            raise VidCreateError(f"Unexpected model output for {town_display}: {parsed}")
        videos.extend(batch_videos)

    return videos[:count]


def build_voice_text(video_spec: dict[str, Any]) -> str:
    scenes = video_spec.get("scenes", [])
    lines = [scene.get("spoken_line", "").strip() for scene in scenes]
    text = " ".join(x for x in lines if x)
    return re.sub(r"\s+", " ", text).strip()


def synthesize_speech_per_scene(
    client: OpenAI,
    *,
    scenes: list[dict[str, Any]],
    audio_dir: Path,
    base_name: str,
    model: str,
    voice: str,
    instructions: str,
    tts_provider: str = "openai",
    orpheus_voice: str = "tara",
    orpheus_temperature: float = 1.3,
    fal_api_key: str = "",
) -> list[tuple[dict[str, Any], Path]]:
    """Generate one MP3 per scene spoken line. Returns list of (scene, path)."""
    results: list[tuple[dict[str, Any], Path]] = []
    for idx, scene in enumerate(scenes):
        text = scene.get("spoken_line", "").strip()
        if not text:
            text = "..."
        path = audio_dir / f"{base_name}_scene_{idx:02}.mp3"
        if not path.exists():
            if tts_provider == "orpheus":
                synthesize_speech_orpheus(
                    text=text,
                    output_path=path,
                    voice=orpheus_voice,
                    temperature=orpheus_temperature,
                    api_key=fal_api_key,
                )
            else:
                synthesize_speech(client, text=text, output_path=path, model=model, voice=voice, instructions=instructions)
        results.append((scene, path))
    return results


def concat_audio_scenes(scene_paths: list[Path], output_path: Path) -> None:
    """Concatenate per-scene MP3s into a single audio file."""
    concat_file = output_path.parent / f"{output_path.stem}_audio_concat.txt"
    concat_file.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in scene_paths),
        encoding="utf-8",
    )
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_file),
        "-c", "copy",
        str(output_path),
    ]
    run_cmd(cmd)


def apply_audio_speed(path: Path, speed: float) -> None:
    """Apply atempo speed factor to an audio file in-place."""
    if abs(speed - 1.0) < 0.01:
        return
    tmp = path.with_suffix(".speed_tmp.mp3")
    cmd = ["ffmpeg", "-y", "-i", str(path), "-filter:a", f"atempo={speed:.3f}", str(tmp)]
    run_cmd(cmd)
    tmp.replace(path)


def measure_scene_timings(scene_audio_pairs: list[tuple[dict[str, Any], Path]]) -> tuple[list[dict[str, Any]], float]:
    """Measure actual duration of each scene audio file, return (timed_scenes, total_duration)."""
    timed: list[dict[str, Any]] = []
    current = 0.0
    for scene, path in scene_audio_pairs:
        duration = ffprobe_duration(path)
        timed.append({**scene, "start": current, "end": current + duration})
        current += duration
    return timed, current


def synthesize_speech(
    client: OpenAI,
    *,
    text: str,
    output_path: Path,
    model: str,
    voice: str,
    instructions: str,
    response_format: str = "mp3",
) -> None:
    # Strip Orpheus-style emotion tags so they aren't spoken aloud by OpenAI TTS
    clean_text = re.sub(r"<[^>]+>", "", text).strip()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with client.audio.speech.with_streaming_response.create(
        model=model,
        voice=voice,
        input=clean_text,
        instructions=instructions,
        response_format=response_format,
    ) as response:
        response.stream_to_file(output_path)


def synthesize_speech_orpheus(
    *,
    text: str,
    output_path: Path,
    voice: str = "tara",
    temperature: float = 1.3,
    api_key: str,
) -> None:
    """Generate speech via fal.ai Orpheus TTS and save as MP3.
    Supports emotion tags: <laugh>, <chuckle>, <sigh>, <gasp>, <groan>, <cough>, <sniffle>, <yawn>
    """
    try:
        import fal_client
    except ImportError:
        raise RuntimeError("fal-client not installed — run: pip install fal-client")
    os.environ["FAL_KEY"] = api_key
    output_path.parent.mkdir(parents=True, exist_ok=True)
    log(f"Orpheus TTS: voice={voice} temp={temperature} text='{text[:60]}...'")
    result = fal_client.subscribe(
        "fal-ai/orpheus-tts",
        arguments={
            "text": text,
            "voice": voice,
            "temperature": temperature,
            "repetition_penalty": 1.4,
        },
    )
    audio_url = result["audio"]["url"]
    wav_data = requests.get(audio_url, timeout=180)
    wav_data.raise_for_status()
    wav_path = output_path.with_suffix(".wav")
    wav_path.write_bytes(wav_data.content)
    run_cmd([
        "ffmpeg", "-y", "-i", str(wav_path),
        "-c:a", "libmp3lame", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        str(output_path),
    ])
    wav_path.unlink(missing_ok=True)
    # Sanity check: trim if Orpheus has looped (common at higher temperatures)
    duration = ffprobe_duration(output_path)
    word_count = len(re.sub(r"<[^>]+>", "", text).split())
    max_expected = word_count * 0.65 + 25  # ~0.65s/word + 25s buffer
    if duration > max_expected:
        log(f"WARNING: Orpheus generated {duration:.0f}s for {word_count} words (expected ~{max_expected:.0f}s) — trimming to {max_expected:.0f}s")
        trimmed = output_path.with_suffix(".trim.mp3")
        run_cmd([
            "ffmpeg", "-y", "-i", str(output_path),
            "-t", str(max_expected),
            "-c:a", "copy",
            str(trimmed),
        ])
        trimmed.replace(output_path)


def estimate_scene_timing(scenes: list[dict[str, Any]], total_duration: float) -> list[dict[str, Any]]:
    weights: list[float] = []
    for scene in scenes:
        words = len(re.findall(r"\w+", scene.get("spoken_line", "")))
        weights.append(max(1, words))

    weight_sum = sum(weights) or 1.0
    timed: list[dict[str, Any]] = []
    current = 0.0
    for idx, scene in enumerate(scenes):
        raw_duration = total_duration * (weights[idx] / weight_sum)
        end = total_duration if idx == len(scenes) - 1 else min(total_duration, current + raw_duration)
        timed.append({**scene, "start": current, "end": end})
        current = end
    if timed:
        timed[-1]["end"] = total_duration
    return timed


def srt_timestamp(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    hours = ms // 3_600_000
    ms %= 3_600_000
    minutes = ms // 60_000
    ms %= 60_000
    secs = ms // 1000
    ms %= 1000
    return f"{hours:02}:{minutes:02}:{secs:02},{ms:03}"


def transcribe_scene_audio(client: OpenAI, audio_path: Path) -> list[dict[str, Any]]:
    """Transcribe scene audio with Whisper for word-level timestamps. Results cached as .words.json."""
    cache = audio_path.with_suffix(".words.json")
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    with open(audio_path, "rb") as f:
        result = client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            response_format="verbose_json",
            timestamp_granularities=["word"],
        )
    words = [{"word": w.word, "start": float(w.start), "end": float(w.end)} for w in (result.words or [])]
    cache.write_text(json.dumps(words, indent=2), encoding="utf-8")
    return words


def _ensure_terminal_punct(text: str) -> str:
    """Append a full stop if the text doesn't already end with sentence punctuation."""
    t = text.rstrip()
    if t and t[-1] not in ".!?,;:":
        t += "."
    return t


def write_srt(scenes: list[dict[str, Any]], path: Path | None) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    entry_index = 1
    words_per_chunk = 4

    for scene in scenes:
        text = (scene.get("spoken_line") or scene.get("caption") or "").strip()
        start = float(scene["start"])
        end = float(scene["end"])
        if not text:
            continue

        word_timestamps: list[dict[str, Any]] = scene.get("word_timestamps") or []
        if word_timestamps:
            # Use Whisper word-level timestamps offset by scene start
            scene_words = [(w["word"], start + w["start"], start + w["end"]) for w in word_timestamps]
            chunks = [scene_words[i : i + words_per_chunk] for i in range(0, len(scene_words), words_per_chunk)]
            chunk_texts = [" ".join(w[0].strip() for w in chunk) for chunk in chunks]
            # Add full stop at sentence boundaries: where next chunk starts with a capital
            for ci in range(len(chunk_texts) - 1):
                t = chunk_texts[ci].rstrip()
                next_t = chunk_texts[ci + 1].lstrip()
                if t and t[-1] not in ".!?,;:" and next_t and next_t[0].isupper():
                    chunk_texts[ci] = t + "."
            chunk_texts[-1] = _ensure_terminal_punct(chunk_texts[-1])
            for ci, (chunk, chunk_text) in enumerate(zip(chunks, chunk_texts)):
                chunk_start = chunk[0][1]
                chunk_end = chunk[-1][2]
                lines.extend([str(entry_index), f"{srt_timestamp(chunk_start)} --> {srt_timestamp(chunk_end)}", chunk_text, ""])
                entry_index += 1
            continue

        # Fallback: even distribution across scene duration
        words = text.split()
        chunks = [words[i : i + words_per_chunk] for i in range(0, len(words), words_per_chunk)]
        time_per_chunk = (end - start) / len(chunks)
        chunk_texts = [" ".join(chunk) for chunk in chunks]
        # Add full stop at sentence boundaries: where next chunk starts with a capital
        for i in range(len(chunk_texts) - 1):
            t = chunk_texts[i].rstrip()
            next_t = chunk_texts[i + 1].lstrip()
            if t and t[-1] not in ".!?,;:" and next_t and next_t[0].isupper():
                chunk_texts[i] = t + "."
        chunk_texts[-1] = _ensure_terminal_punct(chunk_texts[-1])

        for i, chunk_text in enumerate(chunk_texts):
            chunk_start = start + i * time_per_chunk
            chunk_end = start + (i + 1) * time_per_chunk
            if i == len(chunk_texts) - 1:
                chunk_text = _ensure_terminal_punct(chunk_text)
            lines.extend(
                [
                    str(entry_index),
                    f"{srt_timestamp(chunk_start)} --> {srt_timestamp(chunk_end)}",
                    chunk_text,
                    "",
                ]
            )
            entry_index += 1

    path.write_text("\n".join(lines), encoding="utf-8")


def hash_prompt(prompt: str) -> str:
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:20]


def submit_runpod_job(endpoint_id: str, api_key: str, payload: dict[str, Any]) -> str:
    url = f"https://api.runpod.ai/v2/{endpoint_id}/run"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    response = requests.post(url, headers=headers, json=payload, timeout=120)
    response.raise_for_status()
    data = response.json()
    job_id = data.get("id")
    if not job_id:
        raise VidCreateError(f"RunPod did not return a job id: {data}")
    return job_id


def poll_runpod_job(endpoint_id: str, api_key: str, job_id: str, timeout_seconds: int = 600) -> dict[str, Any]:
    url = f"https://api.runpod.ai/v2/{endpoint_id}/status/{job_id}"
    headers = {"Authorization": f"Bearer {api_key}"}
    started = time.time()
    while time.time() - started < timeout_seconds:
        response = requests.get(url, headers=headers, timeout=120)
        response.raise_for_status()
        data = response.json()
        status = str(data.get("status", "")).upper()
        if status == "COMPLETED":
            return data
        if status in {"FAILED", "TIMED_OUT", "CANCELLED"}:
            raise VidCreateError(f"RunPod job {job_id} failed: {json.dumps(data, indent=2)}")
        time.sleep(2.5)
    raise TimeoutError(f"Timed out waiting for RunPod job {job_id}")


def _decode_base64_to_file(data: str, out_path: Path) -> Path:
    payload = data
    if data.startswith("data:"):
        payload = data.split(",", 1)[1]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(base64.b64decode(payload))
    return out_path


def _download_url_to_file(url: str, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, timeout=120) as response:
        response.raise_for_status()
        out_path.write_bytes(response.content)
    return out_path


def save_runpod_image(output: Any, out_path: Path) -> Path:
    candidates: list[Any] = []

    if isinstance(output, dict):
        for key in ("images", "image", "output", "data", "result"):
            if key in output:
                value = output[key]
                if isinstance(value, list):
                    candidates.extend(value)
                else:
                    candidates.append(value)
    elif isinstance(output, list):
        candidates.extend(output)
    elif isinstance(output, str):
        candidates.append(output)

    def try_candidate(candidate: Any) -> Path | None:
        if isinstance(candidate, str):
            if candidate.startswith("http://") or candidate.startswith("https://"):
                return _download_url_to_file(candidate, out_path)
            try:
                return _decode_base64_to_file(candidate, out_path)
            except Exception:  # noqa: BLE001
                return None
        if isinstance(candidate, dict):
            for key in ("url", "image_url", "signed_url"):
                if candidate.get(key):
                    return _download_url_to_file(str(candidate[key]), out_path)
            for key in ("base64", "b64_json", "image", "data"):
                if candidate.get(key):
                    return _decode_base64_to_file(str(candidate[key]), out_path)
        return None

    for candidate in candidates:
        saved = try_candidate(candidate)
        if saved:
            return saved

    raise VidCreateError(f"Could not find an image in RunPod output: {json.dumps(output)[:1500]}")


def generate_runpod_image(
    *,
    prompt: str,
    output_path: Path,
    endpoint_id: str,
    api_key: str,
    extra_input: dict[str, Any] | None = None,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if RUNPOD_IMAGE_MODEL == "seedream":
        actual_endpoint_id = RUNPOD_SEEDREAM_ENDPOINT_ID
        payload = {
            "input": {
                "prompt": prompt,
                "negative_prompt": "",
                "size": f"{DEFAULT_WIDTH}*{DEFAULT_HEIGHT}",
                "seed": -1,
                "enable_safety_checker": True,
                **(extra_input or {}),
            }
        }
    else:
        actual_endpoint_id = endpoint_id
        payload = {"input": {"prompt": prompt, **(extra_input or {})}}

    job_id = submit_runpod_job(actual_endpoint_id, api_key, payload)
    result = poll_runpod_job(actual_endpoint_id, api_key, job_id)

    debug_path = output_path.with_suffix(".runpod.json")
    debug_path.parent.mkdir(parents=True, exist_ok=True)
    debug_path.write_text(json.dumps(result, indent=2), encoding="utf-8")

    return save_runpod_image(result.get("output", result), output_path)


def save_runpod_video(output: Any, out_path: Path) -> Path:
    """Extract a video file from a RunPod result payload and save it."""
    candidates: list[Any] = []
    if isinstance(output, dict):
        for key in ("video", "video_url", "output", "result", "data"):
            if key in output:
                value = output[key]
                if isinstance(value, list):
                    candidates.extend(value)
                else:
                    candidates.append(value)
    elif isinstance(output, list):
        candidates.extend(output)
    elif isinstance(output, str):
        candidates.append(output)

    for candidate in candidates:
        if isinstance(candidate, str):
            if candidate.startswith("http://") or candidate.startswith("https://"):
                return _download_url_to_file(candidate, out_path)
            try:
                return _decode_base64_to_file(candidate, out_path)
            except Exception:  # noqa: BLE001
                pass
        if isinstance(candidate, dict):
            for key in ("url", "video_url", "signed_url"):
                if candidate.get(key):
                    return _download_url_to_file(str(candidate[key]), out_path)
            for key in ("base64", "b64_json", "video", "data"):
                if candidate.get(key):
                    return _decode_base64_to_file(str(candidate[key]), out_path)

    raise VidCreateError(f"Could not find a video in RunPod output: {json.dumps(output)[:1500]}")


def generate_runpod_video(
    *,
    prompt: str,
    output_path: Path,
    api_key: str,
    duration: int = 5,
    fps: int = 24,
) -> Path | None:
    """Returns output path on success, None if content was flagged or any error occurred."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "input": {
            "prompt": prompt,
            "duration": duration,
            "size": "720p",
            "fps": fps,
            "aspect_ratio": "9:16",
            "draft": False,
            "save_audio": False,
            "prompt_upsampling": True,
            "enable_safety_checker": True,
            "seed": 0,
        }
    }

    try:
        job_id = submit_runpod_job(RUNPOD_VIDEO_ENDPOINT_ID, api_key, payload)
        result = poll_runpod_job(RUNPOD_VIDEO_ENDPOINT_ID, api_key, job_id)
        debug_path = output_path.with_suffix(".runpod.json")
        debug_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        return save_runpod_video(result.get("output", result), output_path)
    except VidCreateError as exc:
        log(f"  Skipping Pruna video (flagged/error): {exc}")
        return None


def escape_drawtext_text(value: str) -> str:
    value = value.replace("\r", "")
    value = value.replace("\\", r"\\")
    value = value.replace(":", r"\:")
    value = value.replace("'", "\u2019")  # replace apostrophe with curly right single quote — safe in drawtext
    value = value.replace("%", r"\%")
    return value


def simple_cut_clip_label(path: Path) -> str:
    """Strip timestamp suffix from a clip filename and return a human-readable label."""
    stem = path.stem
    stem = re.sub(r"_\d{12,}$", "", stem)   # remove trailing datetime stamp e.g. _202603180521
    stem = re.sub(r"_[0-9a-f]{8,}$", "", stem)  # remove trailing hex hash
    return stem.replace("_", " ").strip()


def render_simple_cut_segment(
    source: Path,
    output_path: Path,
    duration: float,
    offset: float = 0.0,
    label: str | None = None,
    keep_audio: bool = False,
) -> None:
    """Scale/crop one clip to portrait, optionally burn a text label at the bottom."""
    clip_dur = ffprobe_duration(source)
    safe_offset = (offset % clip_dur) if clip_dur > 0 else 0.0

    vf = (
        f"scale={DEFAULT_WIDTH}:{DEFAULT_HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={DEFAULT_WIDTH}:{DEFAULT_HEIGHT},setsar=1,fps={DEFAULT_FPS}"
    )
    if label:
        safe_label = escape_drawtext_text(label)
        vf += (
            f",drawtext=fontfile={FONT_PATH}:text='{safe_label}':"
            "fontcolor=white:fontsize=36:"
            "x=(w-text_w)/2:y=h-th-60:"
            "box=1:boxcolor=black@0.5:boxborderw=10"
        )

    cmd = [
        "ffmpeg", "-y",
        "-stream_loop", "-1",
        "-ss", f"{safe_offset:.3f}",
        "-i", str(source),
        "-t", f"{duration:.3f}",
        "-vf", vf,
    ]
    if keep_audio:
        cmd += ["-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k"]
    else:
        cmd += ["-an"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", str(output_path)]
    run_cmd(cmd)


def detect_beat_times(audio_path: Path, beats_per_cut: int = 4) -> list[float]:
    """Return a list of timestamps (seconds) at every Nth beat in the audio file."""
    try:
        import librosa  # type: ignore
    except ImportError:
        raise SystemExit("librosa is required for --cut-to-beat. Install with: pip install librosa")
    log(f"Detecting beats in {audio_path.name}...")
    y, sr = librosa.load(str(audio_path), mono=True)
    _, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    all_times: list[float] = librosa.frames_to_time(beat_frames, sr=sr).tolist()
    # Sub-sample: take every Nth beat as a cut point
    cut_times = [all_times[i] for i in range(0, len(all_times), beats_per_cut)]
    log(f"Found {len(all_times)} beats → {len(cut_times)} cut points at {beats_per_cut} beats/cut")
    return cut_times


def concat_segments_with_audio(segment_files: list[Path], output_path: Path) -> None:
    """Concat segments that each carry audio tracks (re-encodes audio for consistency)."""
    concat_file = output_path.parent / f"{output_path.stem}_concat.txt"
    concat_file.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in segment_files),
        encoding="utf-8",
    )
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-c:v", "copy",
        "-c:a", "aac", "-ar", "44100", "-ac", "2",
        str(output_path),
    ]
    run_cmd(cmd)


def run_simple_cut(args: argparse.Namespace, base_dir: Path, dirs: dict[str, Path]) -> int:
    """Simple-cut mode: edit clips to music, no AI scripting required."""
    source_files = list_video_files(dirs["input"])
    if not source_files:
        raise SystemExit(f"No video files found under {dirs['input']}")

    towns = group_clips_by_subject(source_files, dirs["input"])
    if args.town:
        # Accept either the raw value or its slugified form
        town_key = args.town if args.town in towns else slugify(args.town)
        towns = {town_key: towns.get(town_key, [])}
        if not towns[town_key]:
            raise SystemExit(f"No clips found for subject '{args.town}'")

    # Output directory: --output-dir overrides the default output/<slug>/ structure
    flat_out_dir: Path | None = Path(args.output_dir) if args.output_dir else None
    if flat_out_dir:
        flat_out_dir.mkdir(parents=True, exist_ok=True)

    # --clip-filter: comma-separated substrings; a clip is included if its filename
    # contains ANY of the patterns (case-insensitive). Used to sub-select from a flat folder.
    clip_filters: list[str] = []
    if args.clip_filter:
        clip_filters = [p.strip().lower() for p in args.clip_filter.split(",") if p.strip()]

    log(f"Simple-cut mode — subjects: {', '.join(towns.keys())}")

    for town_slug, clips in towns.items():
        if not clips:
            log(f"Skipping {town_slug}: no clips")
            continue

        # Apply filename filter if provided
        if clip_filters:
            clips = [c for c in clips if any(f in c.name.lower() for f in clip_filters)]
        if not clips:
            log(f"Skipping {town_slug}: no clips matched --clip-filter")
            continue

        town_display = args.town_display or display_name_from_slug(town_slug)
        log(f"\n=== Simple cut: {town_display} ({len(clips)} clips) ===")

        working_clips = clips[:]
        if args.cut_shuffle:
            random.shuffle(working_clips)

        # Use town-display or first filter term as the video slug
        if args.town_display:
            video_slug = slugify(args.town_display)
        elif clip_filters:
            video_slug = slugify(clip_filters[0])
        else:
            video_slug = slugify(town_slug)
        out_dir = flat_out_dir if flat_out_dir else dirs["output"] / town_slug
        out_dir.mkdir(parents=True, exist_ok=True)
        output_path = out_dir / f"{video_slug}.mp4"
        temp_dir = base_dir / "temp" / "simple-cut" / video_slug

        keep_audio = args.keep_clip_audio
        use_beat_sync = args.cut_to_beat and (args.background_music or args.music_only)

        # ── Step 1: generate/locate music first if beat-syncing ───────────────
        # We need the music file before rendering clips so we can detect beats.
        music_path: Path | None = None
        if args.background_music:
            music_path = Path(args.background_music)
        elif args.music_only:
            fal_api_key = os.getenv("FAL_KEY", "")
            if not fal_api_key:
                log("WARNING: FAL_KEY not set — video will be silent")
            else:
                temp_dir.mkdir(parents=True, exist_ok=True)
                music_prompt = args.music_prompt or "upbeat cute background music, no vocals"
                # Use target_duration for beat-sync music, otherwise estimate from clip count
                if use_beat_sync and args.target_duration > 0:
                    est_dur = args.target_duration
                else:
                    est_clips = len(working_clips)
                    est_dur = int(est_clips * (args.cut_duration if args.cut_duration > 0 else args.cut_max_duration))
                bgm = temp_dir / f"{video_slug}_bgmusic.mp3"
                if not bgm.exists():
                    generate_fal_music(
                        prompt=music_prompt,
                        duration=est_dur,
                        output_path=bgm,
                        api_key=fal_api_key,
                    )
                if bgm.exists():
                    music_path = bgm

        # ── Step 2: detect beats → assign clip durations ──────────────────────
        segments: list[dict[str, Any]] = []
        total_duration = 0.0

        if use_beat_sync and music_path and music_path.exists():
            cut_times = detect_beat_times(music_path, beats_per_cut=args.beats_per_cut)
            # Cycle through clips (or stop at target_duration) — one clip per beat interval
            clip_count = len(working_clips)
            for i, cut_start in enumerate(cut_times[:-1]):
                # Stop if we've hit the target duration
                if args.target_duration > 0 and total_duration >= args.target_duration:
                    break
                dur = cut_times[i + 1] - cut_start
                dur = max(0.5, dur)
                clip = working_clips[i % clip_count]
                segments.append({"source": clip, "duration": dur})
                total_duration += dur
        else:
            for clip in working_clips:
                if args.cut_duration > 0:
                    dur = float(args.cut_duration)
                else:
                    try:
                        dur = min(ffprobe_duration(clip), float(args.cut_max_duration))
                    except Exception:
                        dur = float(args.cut_max_duration)
                segments.append({"source": clip, "duration": dur})
                total_duration += dur

        if args.dry_run:
            log(f"  Dry run: {len(segments)} clips, ~{total_duration:.0f}s → {output_path}")
            continue

        temp_dir.mkdir(parents=True, exist_ok=True)

        # ── Step 3: render each clip segment ──────────────────────────────────
        seg_paths: list[Path] = []

        if args.cut_title:
            title_seg = temp_dir / "_title.mp4"
            if not title_seg.exists():
                render_title_card_segment(args.cut_title, title_seg, 3.0, bg_clips=working_clips)
            seg_paths.append(title_seg)

        for i, seg in enumerate(segments):
            seg_path = temp_dir / f"seg_{i:03}.mp4"
            if not seg_path.exists():
                label = simple_cut_clip_label(seg["source"]) if args.cut_overlay else None
                render_simple_cut_segment(
                    source=seg["source"],
                    output_path=seg_path,
                    duration=seg["duration"],
                    label=label,
                    keep_audio=keep_audio,
                )
            seg_paths.append(seg_path)

        # ── Step 4: concatenate segments ──────────────────────────────────────
        concat_path = temp_dir / f"{video_slug}_concat.mp4"
        if keep_audio:
            concat_segments_with_audio(seg_paths, concat_path)
        else:
            concat_segments(seg_paths, concat_path)

        # ── Step 5: loop/trim music to match video length ─────────────────────
        if music_path and music_path.exists() and not use_beat_sync:
            # For non-beat-sync runs, loop the music to fit the actual video duration
            looped = temp_dir / f"{video_slug}_music_looped.mp3"
            if not looped.exists():
                run_cmd([
                    "ffmpeg", "-y",
                    "-stream_loop", "-1", "-i", str(music_path),
                    "-t", str(total_duration),
                    "-c:a", "libmp3lame", "-ar", "44100", "-ac", "2", "-b:a", "192k",
                    str(looped),
                ])
            music_path = looped

        # ── Step 6: mux — mix clip audio + music, or simple replace ───────────
        if music_path and music_path.exists():
            if keep_audio:
                # Mix clip audio (quieter) with music track
                vol = args.clip_audio_volume
                run_cmd([
                    "ffmpeg", "-y",
                    "-i", str(concat_path),
                    "-i", str(music_path),
                    "-filter_complex",
                    f"[0:a]volume={vol:.2f}[ca];[1:a]volume=1.0[ma];[ca][ma]amix=inputs=2:duration=shortest:normalize=0,alimiter=limit=0.95:attack=5:release=50[aout]",
                    "-map", "0:v", "-map", "[aout]",
                    "-c:v", "copy", "-c:a", "aac", "-shortest",
                    str(output_path),
                ])
            else:
                run_cmd([
                    "ffmpeg", "-y",
                    "-i", str(concat_path),
                    "-i", str(music_path),
                    "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-shortest",
                    str(output_path),
                ])
        elif keep_audio:
            # No music, but keep clip audio as-is
            import shutil as _shutil
            _shutil.copy2(str(concat_path), str(output_path))
        else:
            import shutil as _shutil
            _shutil.copy2(str(concat_path), str(output_path))

        log(f"Rendered: {output_path}")

        # Write description .txt alongside the video
        desc_path = output_path.with_suffix(".txt")
        desc_lines = [
            town_display,
            f"{len(segments)} clips · {total_duration:.0f}s",
        ]
        if args.cut_title:
            desc_lines.insert(0, args.cut_title)
        desc_path.write_text("\n\n".join(desc_lines), encoding="utf-8")
        log(f"Description: {desc_path}")

        if not args.keep_parts:
            import shutil as _shutil2
            _shutil2.rmtree(temp_dir, ignore_errors=True)

    return 0


def find_breed_clip(clips: list[Path], breed: str) -> Path | None:
    """Return a random clip matching the breed name, using BREED_CLIP_PATTERNS lookup."""
    breed_lower = breed.lower().strip()
    pattern: str | None = None
    # Exact key match first, then partial
    if breed_lower in BREED_CLIP_PATTERNS:
        pattern = BREED_CLIP_PATTERNS[breed_lower].lower()
    else:
        for key, pat in BREED_CLIP_PATTERNS.items():
            if key in breed_lower or breed_lower in key:
                pattern = pat.lower()
                break
    if pattern is None:
        pattern = breed_lower.replace(" ", "_")
    matches = [c for c in clips if pattern in c.name.lower()]
    return random.choice(matches) if matches else None


def render_countdown_segment(
    source: Path,
    output_path: Path,
    duration: float,
    rank: int,
    breed: str,
    offset: float = 0.0,
    keep_audio: bool = True,
) -> None:
    """Render a breed clip with a pulsing countdown number and breed name burned in."""
    clip_dur = ffprobe_duration(source)
    safe_offset = (offset % clip_dur) if clip_dur > 0 else 0.0
    safe_rank = escape_drawtext_text(str(rank))
    safe_breed = escape_drawtext_text(breed.upper())

    vf = (
        f"scale={DEFAULT_WIDTH}:{DEFAULT_HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={DEFAULT_WIDTH}:{DEFAULT_HEIGHT},setsar=1,fps={DEFAULT_FPS},"
        # Rank number: bounces twice in first ~1s then settles static
        f"drawtext=fontfile={FONT_PATH}:text='{safe_rank}':"
        f"fontsize=140+40*abs(sin(PI*t*4))*if(lt(t\\,1)\\,1\\,0):"
        f"fontcolor=white:x=(w-text_w)/2:y=h/4-text_h/2:"
        f"shadowcolor=black@0.9:shadowx=4:shadowy=4,"
        # Breed name below
        f"drawtext=fontfile={FONT_PATH}:text='{safe_breed}':"
        f"fontsize=58:fontcolor=gold:"
        f"x=(w-text_w)/2:y=h/4+110:"
        f"box=1:boxcolor=black@0.55:boxborderw=14"
    )
    cmd = [
        "ffmpeg", "-y",
        "-stream_loop", "-1",
        "-ss", f"{safe_offset:.3f}",
        "-i", str(source),
        "-t", f"{duration:.3f}",
        "-vf", vf,
    ]
    if keep_audio:
        cmd += ["-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k"]
    else:
        cmd += ["-an"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", str(output_path)]
    run_cmd(cmd)


def generate_countdown_spec(
    client: OpenAI,
    *,
    topic: str,
    available_breeds: list[str],
    model: str,
    text_provider: str = "openai",
    claude_model: str = "claude-sonnet-4-6",
    landscape: bool = False,
    count: int = 10,
) -> dict[str, Any]:
    breeds_list = ", ".join(b.title() for b in sorted(available_breeds))
    if landscape:
        system = textwrap.dedent("""
            You are writing scripts for YouTube landscape countdown videos about cat breeds.
            Return JSON only. Tone: warm, enthusiastic, and knowledgeable — like a confident YouTube presenter who loves cats.
            Every spoken line must be 2-4 sentences: specific, genuinely interesting or funny, with a real fact about the breed.
            The music_prompt must be a detailed stable-audio description with BPM, instruments, and mood.
        """).strip()
        spoken_line_example = (
            "Number ten — BreedName. 2-4 sentences: a punchy opener, a real interesting fact about the breed, "
            f"and why it fits '{topic}'."
        )
        spoken_line_1_example = (
            f"And at NUMBER ONE for {topic} — BreedName! 2-4 sentences of maximum enthusiasm plus a memorable fact. "
            "End with a call to subscribe or comment."
        )
        intro_example = "2-3 sentences to warmly open the video, tease what's coming, and tell viewers to stick around for number 1."
    else:
        system = textwrap.dedent("""
            You are writing scripts for exciting TikTok countdown videos about cat breeds.
            Return JSON only. Tone: enthusiastic, fast-paced, excitable — TV countdown host energy.
            Every spoken line must be punchy, specific, and genuinely funny or insightful.
            The music_prompt must be a detailed stable-audio description with BPM, instruments, and mood.
        """).strip()
        spoken_line_example = f"Number ten — BreedName. One punchy sentence why this breed fits '{topic}'."
        spoken_line_1_example = f"And the NUMBER ONE cat breed for {topic} — BreedName! Absolute maximum hype sentence."
        intro_example = "One punchy excited sentence to open the video and set up the countdown."
    entries_lines = []
    for r in range(count, 0, -1):
        if r == count:
            line = f'{{"rank": {r}, "breed": "BreedName", "spoken_line": "{spoken_line_example}"}}'
        elif r == 1:
            line = f'{{"rank": {r}, "breed": "BreedName", "spoken_line": "{spoken_line_1_example}"}}'
        else:
            line = f'{{"rank": {r}, "breed": "BreedName", "spoken_line": "..."}}'
        entries_lines.append("    " + line)
    entries_example = ",\n".join(entries_lines)
    user = textwrap.dedent(f"""
        Create a "Top {count} Cat Breeds" countdown video for the topic: "{topic}"

        IMPORTANT: You MUST only use breeds from this exact list:
        {breeds_list}

        Return JSON in exactly this format:
        {{
          "title": "Top {count} Cat Breeds for {topic}",
          "video_slug": "top-{count}-cats-{slugify(topic)}",
          "intro_line": "{intro_example}",
          "music_prompt": "Detailed music prompt for AI generation: genre, BPM, instruments, mood, energy, no vocals, 44100hz stereo",
          "entries": [
{entries_example}
          ]
        }}
        Each breed must be different. Use exactly {count} entries, ranks {count} down to 1.
    """).strip()
    if text_provider == "claude":
        return call_claude_json(model=claude_model, system=system, user=user)
    return call_openai_json(client, model=model, system=system, user=user)


def generate_countdown_spec_generic(
    client: OpenAI,
    *,
    topic: str,
    model: str,
    text_provider: str = "openai",
    claude_model: str = "claude-sonnet-4-6",
    landscape: bool = False,
    count: int = 10,
) -> dict[str, Any]:
    """Generate a generic Top 10 countdown spec (not breed-based)."""
    if landscape:
        system = textwrap.dedent("""
            You are writing scripts for YouTube landscape countdown videos about cats.
            Return JSON only. Tone: warm, enthusiastic, and knowledgeable — like a confident YouTube presenter who loves cats.
            Every spoken line must be 2-4 sentences: specific, genuinely interesting or funny, with a real detail or relatable observation.
            The music_prompt must be a detailed stable-audio description with BPM, instruments, and mood.
        """).strip()
        spoken_line_example = "Number ten — Short Item Title. 2-4 sentences elaborating with a funny or insightful observation."
        spoken_line_1_example = f"And at NUMBER ONE — Short Item Title! 2-4 sentences of maximum enthusiasm. End with a call to subscribe or comment."
        intro_example = "2-3 sentences to warmly open the video, tease what's coming, and tell viewers to stick around for number 1."
    else:
        system = textwrap.dedent("""
            You are writing scripts for exciting TikTok countdown videos about cats.
            Return JSON only. Tone: enthusiastic, fast-paced, excitable — TV countdown host energy.
            Every spoken line must be punchy, specific, and genuinely funny or relatable.
            The music_prompt must be a detailed stable-audio description with BPM, instruments, and mood.
        """).strip()
        spoken_line_example = "Number ten — Short Item Title. One punchy funny sentence about this."
        spoken_line_1_example = f"And the NUMBER ONE {topic}! Absolute maximum hype sentence."
        intro_example = "One punchy excited sentence to open the video and set up the countdown."
    generic_entries_lines = []
    for r in range(count, 0, -1):
        if r == count:
            line = f'{{"rank": {r}, "breed": "SHORT ITEM TITLE", "spoken_line": "{spoken_line_example}"}}'
        elif r == 1:
            line = f'{{"rank": {r}, "breed": "SHORT ITEM TITLE", "spoken_line": "{spoken_line_1_example}"}}'
        else:
            line = f'{{"rank": {r}, "breed": "SHORT ITEM TITLE", "spoken_line": "..."}}'
        generic_entries_lines.append("    " + line)
    generic_entries_example = ",\n".join(generic_entries_lines)
    user = textwrap.dedent(f"""
        Create a "Top {count}" countdown video on the topic: "{topic}"

        Each entry is a short memorable item title (3-5 words max, all caps suitable for on-screen display)
        and a spoken line that elaborates on it with humour.

        Return JSON in exactly this format:
        {{
          "title": "Top {count} {topic}",
          "video_slug": "top-{count}-{slugify(topic)}",
          "intro_line": "{intro_example}",
          "music_prompt": "Detailed music prompt for AI generation: genre, BPM, instruments, mood, energy, no vocals, 44100hz stereo",
          "entries": [
{generic_entries_example}
          ]
        }}
        Each item must be different. Use exactly {count} entries, ranks {count} down to 1.
        The 'breed' field is the short on-screen title (3-5 words, punchy, all caps style).
    """).strip()
    if text_provider == "claude":
        return call_claude_json(model=claude_model, system=system, user=user)
    return call_openai_json(client, model=model, system=system, user=user)


def run_countdown(args: argparse.Namespace, base_dir: Path, dirs: dict[str, Path], client: OpenAI) -> int:
    """Countdown mode: AI-generated Top 10 cat breeds with pulsing text, TTS, and music."""
    topic = args.countdown_topic
    if not topic:
        raise SystemExit("--countdown-topic is required for countdown mode (e.g. --countdown-topic 'lazy people')")

    # Load clips: landscape mode uses 'cats landscape', portrait uses 'cats normal'
    source_files = list_video_files(dirs["input"])
    towns = group_clips_by_subject(source_files, dirs["input"])
    is_landscape = getattr(args, "landscape", False)
    if is_landscape:
        town_key = "cats-landscape" if "cats-landscape" in towns else slugify("cats landscape")
        folder_name = "cats landscape"
    else:
        town_key = "cats-normal" if "cats-normal" in towns else slugify("cats normal")
        folder_name = "cats normal"
    all_cat_clips = towns.get(town_key, [])
    if not all_cat_clips:
        raise SystemExit(f"No clips found in {folder_name} folder — ensure input_videos/{folder_name}/ exists")

    countdown_type = getattr(args, "countdown_type", "breeds")
    countdown_count = getattr(args, "countdown_count", 10)
    log(f"\nCountdown mode [{countdown_type}]: '{topic}' top-{countdown_count} ({len(all_cat_clips)} source clips)")

    # Derive slug early so we can use it for the spec cache
    prefix = f"top-{countdown_count}-cats" if countdown_type == "breeds" else f"top-{countdown_count}"
    topic_slug = slugify(f"{prefix}-{topic}")
    spec_cache = dirs["manifests"] / f"countdown_{topic_slug}.json"

    if spec_cache.exists():
        import json as _json
        spec = _json.loads(spec_cache.read_text(encoding="utf-8"))
        log(f"Using cached spec: {spec_cache.name}")
    else:
        if countdown_type == "generic":
            spec = generate_countdown_spec_generic(
                client,
                topic=topic,
                model=DEFAULT_TEXT_MODEL,
                text_provider=args.text_provider,
                claude_model=args.claude_model,
                landscape=is_landscape,
                count=countdown_count,
            )
        else:
            spec = generate_countdown_spec(
                client,
                topic=topic,
                available_breeds=list(BREED_CLIP_PATTERNS.keys()),
                model=DEFAULT_TEXT_MODEL,
                text_provider=args.text_provider,
                claude_model=args.claude_model,
                landscape=is_landscape,
                count=countdown_count,
            )
        import json as _json
        spec_cache.write_text(_json.dumps(spec, indent=2, ensure_ascii=False), encoding="utf-8")

    video_slug = slugify(spec.get("video_slug") or topic_slug)
    title = spec.get("title", f"Top 10 Cat Breeds for {topic}")
    log(f"Title: {title}")

    flat_out_dir = Path(args.output_dir) if args.output_dir else dirs["output"] / "countdown"
    flat_out_dir.mkdir(parents=True, exist_ok=True)
    output_path = flat_out_dir / f"{video_slug}.mp4"

    tts_dir = dirs["audio"] / "countdown" / video_slug
    tts_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = base_dir / "temp" / "countdown" / video_slug
    temp_dir.mkdir(parents=True, exist_ok=True)

    tts_model = DEFAULT_TTS_MODEL
    tts_voice = args.countdown_voice
    if is_landscape:
        tts_instructions = (
            "Warm, enthusiastic YouTube presenter. Knowledgeable and engaging — sounds like someone who genuinely loves cats. "
            "Build excitement as the numbers get lower. Natural pacing with proper pauses between sentences. "
            "For number 1: genuine enthusiasm, not shouting — more 'this is amazing' than 'THIS IS AMAZING'."
        )
    else:
        tts_instructions = (
            "Excited TV countdown presenter. High energy, punchy delivery. "
            "Build the excitement as the numbers get lower — by number 3 you sound barely able to contain yourself. "
            "For number 1: absolute maximum hype, like this is the best thing you've ever announced."
        )

    # Generate TTS for intro
    intro_audio = tts_dir / "intro.mp3"
    if not intro_audio.exists():
        log("Generating TTS: intro...")
        synthesize_speech(client, text=spec["intro_line"], output_path=intro_audio,
                          model=tts_model, voice=tts_voice, instructions=tts_instructions)
    intro_dur = max(ffprobe_duration(intro_audio), 2.0)

    # Generate TTS for each entry
    entries = sorted(spec["entries"], key=lambda e: e["rank"], reverse=True)  # 10 → 1
    entry_audios: list[Path] = []
    entry_durs: list[float] = []
    for entry in entries:
        rank = entry["rank"]
        audio_path = tts_dir / f"entry_{rank:02}_{slugify(entry['breed'])}.mp3"
        if not audio_path.exists():
            log(f"Generating TTS: #{rank} {entry['breed']}...")
            synthesize_speech(client, text=entry["spoken_line"], output_path=audio_path,
                              model=tts_model, voice=tts_voice, instructions=tts_instructions)
        dur = max(ffprobe_duration(audio_path), 3.0)
        entry_audios.append(audio_path)
        entry_durs.append(dur)

    total_dur = intro_dur + sum(entry_durs)
    log(f"Total video duration: ~{total_dur:.0f}s")

    # Generate music (one track for whole video)
    music_path = tts_dir / f"{video_slug}_music.mp3"
    fal_api_key = os.getenv("FAL_KEY", "")
    music_prompt = args.music_prompt or spec.get("music_prompt") or (
        "Upbeat energetic pop countdown music, 120 BPM, punchy brass hits, driving beat, "
        "exciting build energy, no vocals, 44100hz stereo"
    )
    if not music_path.exists():
        if fal_api_key:
            generate_fal_music(prompt=music_prompt, duration=int(total_dur),
                               output_path=music_path, api_key=fal_api_key)
        else:
            log("WARNING: FAL_KEY not set — video will have TTS only, no background music")

    if args.dry_run:
        log(f"Dry run: 1 intro + {len(entries)} entries, ~{total_dur:.0f}s → {output_path}")
        return 0

    # Render intro segment (title card)
    seg_video_paths: list[Path] = []
    seg_audio_paths: list[Path] = []

    intro_seg = temp_dir / "seg_00_intro.mp4"
    if not intro_seg.exists():
        render_title_card_segment(title, intro_seg, intro_dur, bg_clips=all_cat_clips)
    seg_video_paths.append(intro_seg)
    seg_audio_paths.append(intro_audio)

    # Render each countdown entry
    for i, entry in enumerate(entries):
        rank = entry["rank"]
        breed = entry["breed"]
        dur = entry_durs[i]

        clip = find_breed_clip(all_cat_clips, breed)
        if clip is None:
            log(f"WARNING: No clip found for '{breed}' — using random clip")
            clip = random.choice(all_cat_clips)
        else:
            log(f"  #{rank} {breed} → {clip.name}")

        try:
            clip_natural = ffprobe_duration(clip)
            max_off = max(0.0, clip_natural - dur)
            offset = random.uniform(0, max_off) if max_off > 0 else 0.0
        except Exception:
            offset = 0.0

        seg_path = temp_dir / f"seg_{rank:02}_{slugify(breed)}.mp4"
        if not seg_path.exists():
            render_countdown_segment(
                source=clip,
                output_path=seg_path,
                duration=dur,
                rank=rank,
                breed=breed,
                offset=offset,
                keep_audio=True,
            )
        seg_video_paths.append(seg_path)
        seg_audio_paths.append(entry_audios[i])

    # Concat video segments (with embedded clip audio)
    concat_video = temp_dir / f"{video_slug}_concat.mp4"
    concat_segments_with_audio(seg_video_paths, concat_video)

    # Concat all TTS audio into one track
    concat_tts = temp_dir / f"{video_slug}_tts.mp3"
    if not concat_tts.exists():
        concat_audio_scenes(seg_audio_paths, concat_tts)

    # Final mix: clip audio (quiet) + TTS (loud) + music (quiet)
    clip_vol = args.clip_audio_volume
    music_vol = args.music_volume

    if music_path.exists():
        run_cmd([
            "ffmpeg", "-y",
            "-i", str(concat_video),
            "-i", str(concat_tts),
            "-stream_loop", "-1", "-i", str(music_path),
            "-filter_complex",
            (f"[0:a]volume={clip_vol:.2f}[ca];"
             f"[1:a]volume=1.0[ta];"
             f"[2:a]volume={music_vol:.2f}[ma];"
             f"[ca][ta][ma]amix=inputs=3:duration=shortest:normalize=0,"
             f"alimiter=limit=0.95:attack=5:release=50[aout]"),
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-shortest",
            str(output_path),
        ])
    else:
        run_cmd([
            "ffmpeg", "-y",
            "-i", str(concat_video),
            "-i", str(concat_tts),
            "-filter_complex",
            (f"[0:a]volume={clip_vol:.2f}[ca];"
             f"[1:a]volume=1.0[ta];"
             f"[ca][ta]amix=inputs=2:duration=shortest:normalize=0,"
             f"alimiter=limit=0.95:attack=5:release=50[aout]"),
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-shortest",
            str(output_path),
        ])

    log(f"Rendered: {output_path}")

    desc_path = output_path.with_suffix(".txt")
    desc_path.write_text(f"{title}\n\n{spec.get('intro_line', '')}", encoding="utf-8")
    log(f"Description: {desc_path}")

    if not args.keep_parts:
        import shutil as _shutil
        _shutil.rmtree(temp_dir, ignore_errors=True)

    return 0


def render_stock_segment(source: Path, output_path: Path, duration: float, offset: float = 0.0) -> None:
    # Wrap offset within clip duration to prevent overrun and black frames
    clip_dur = ffprobe_duration(source)
    safe_offset = (offset % clip_dur) if clip_dur > 0 else 0.0

    vf = (
        f"scale={DEFAULT_WIDTH}:{DEFAULT_HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={DEFAULT_WIDTH}:{DEFAULT_HEIGHT},setsar=1,fps={DEFAULT_FPS}"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-stream_loop",
        "-1",
        "-ss",
        f"{safe_offset:.3f}",
        "-i",
        str(source),
        "-t",
        f"{duration:.3f}",
        "-vf",
        vf,
        "-an",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        str(output_path),
    ]
    run_cmd(cmd)


def render_image_segment(source: Path, output_path: Path, duration: float, cartoon: bool = False) -> None:
    import hashlib
    frames = max(1, int(duration * DEFAULT_FPS))

    # Pick a varied motion type per scene, deterministically from the output path
    motion_id = int(hashlib.md5(str(output_path).encode()).hexdigest()[:8], 16) % 6

    if motion_id == 0:    # zoom in, center
        z = f"1+0.3*on/{frames}"
        x, y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif motion_id == 1:  # zoom out, center
        z = f"1.3-0.3*on/{frames}"
        x, y = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif motion_id == 2:  # zoom in + pan right
        z = f"1+0.25*on/{frames}"
        x, y = f"(iw-iw/zoom)*on/{frames}", "ih/2-(ih/zoom/2)"
    elif motion_id == 3:  # zoom in + pan left
        z = f"1+0.25*on/{frames}"
        x, y = f"(iw-iw/zoom)*(1-on/{frames})", "ih/2-(ih/zoom/2)"
    elif motion_id == 4:  # zoom in + pan down
        z = f"1+0.25*on/{frames}"
        x, y = "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*on/{frames}"
    else:                 # zoom in + pan up
        z = f"1+0.25*on/{frames}"
        x, y = "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*(1-on/{frames})"

    # Scale 2x before zoompan — gives sub-pixel precision and eliminates stepping/wobble
    vf = (
        f"scale={DEFAULT_WIDTH * 2}:{DEFAULT_HEIGHT * 2}:"
        f"force_original_aspect_ratio=increase:flags=lanczos,"
        f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:"
        f"s={DEFAULT_WIDTH}x{DEFAULT_HEIGHT}:fps={DEFAULT_FPS},"
        f"setsar=1"
    )
    # Cartoon mode: boost saturation and contrast, smooth fine detail, sharpen edges
    if cartoon:
        vf += ",eq=saturation=1.9:contrast=1.05,hqdn3d=2:2:3:3,unsharp=5:5:1.2"
    cmd = [
        "ffmpeg",
        "-y",
        "-loop",
        "1",
        "-i",
        str(source),
        "-t",
        f"{duration:.3f}",
        "-vf",
        vf,
        "-an",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        str(output_path),
    ]
    run_cmd(cmd)


FAL_MUSIC_CHUNK_MAX = 47  # stable-audio hard cap in seconds
FAL_SADTALKER_MODEL = "fal-ai/sadtalker"


def generate_sadtalker_scene(
    image_path: Path,
    audio_path: Path,
    output_path: Path,
    api_key: str,
    preprocess: str = "full",
    still_mode: bool = False,
    use_enhancer: bool = False,
    expression_scale: float = 1.2,
) -> bool:
    """Animate a single scene image with SadTalker lip-sync via fal.ai.
    Uploads image + audio, runs SadTalker, downloads result, strips embedded audio
    (the pipeline re-muxes its own TTS audio so timing stays correct).
    Returns True on success, False on failure (caller falls back to Ken Burns)."""
    try:
        import fal_client
    except ImportError:
        log("WARNING: fal-client not installed — skipping SadTalker (pip install fal-client)")
        return False

    os.environ["FAL_KEY"] = api_key
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        log(f"SadTalker: uploading {image_path.name} + {audio_path.name}...")
        image_url = fal_client.upload_file(str(image_path))
        audio_url = fal_client.upload_file(str(audio_path))

        log(f"SadTalker: generating lip-sync ({preprocess} mode)...")
        result = fal_client.subscribe(
            FAL_SADTALKER_MODEL,
            arguments={
                "source_image_url": image_url,
                "driven_audio_url": audio_url,
                "preprocess": preprocess,
                "still_mode": still_mode,
                "use_enhancer": use_enhancer,
                "expression_scale": expression_scale,
                "size": 256,
            },
        )
        video_url = result["video"]["url"]

        # Download raw result (has audio baked in from SadTalker)
        raw_path = output_path.with_suffix(".sadtalker_raw.mp4")
        video_data = requests.get(video_url, timeout=300)
        video_data.raise_for_status()
        raw_path.write_bytes(video_data.content)

        # Strip audio — pipeline will mux its own TTS audio at the correct offset
        run_cmd([
            "ffmpeg", "-y", "-i", str(raw_path),
            "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
            str(output_path),
        ])
        raw_path.unlink(missing_ok=True)
        log(f"SadTalker: saved {output_path.name}")
        return True

    except Exception as exc:
        log(f"WARNING: SadTalker failed for {image_path.name}: {exc} — falling back to Ken Burns")
        # Clean up any partial downloads
        for p in [output_path, output_path.with_suffix(".sadtalker_raw.mp4")]:
            if p.exists():
                p.unlink(missing_ok=True)
        return False


def generate_latentsync_scene(
    image_path: Path,
    audio_path: Path,
    output_path: Path,
    api_key: str,
    guidance_scale: float = 1.5,
) -> bool:
    """Animate a still image with Wav2Lip via fal.ai — designed for image+audio lip-sync.
    Uploads image + audio, runs fal-ai/wav2lip, downloads result, strips embedded audio.
    Returns True on success, False on failure (caller falls back to Ken Burns)."""
    try:
        import fal_client
    except ImportError:
        log("WARNING: fal-client not installed — skipping lip-sync")
        return False

    os.environ["FAL_KEY"] = api_key
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        log(f"Wav2Lip: uploading image + audio for {image_path.name}...")
        image_url = fal_client.upload_file(str(image_path))
        audio_url = fal_client.upload_file(str(audio_path))

        log(f"Wav2Lip: generating lip-sync...")
        result = fal_client.subscribe(
            "fal-ai/wav2lip",
            arguments={
                "face_url": image_url,
                "audio_url": audio_url,
                "enhanced": True,
            },
        )
        result_url = result["video"]["url"]

        raw_path = output_path.with_suffix(".wav2lip_raw.mp4")
        video_data = requests.get(result_url, timeout=300)
        video_data.raise_for_status()
        raw_path.write_bytes(video_data.content)

        # Strip audio — pipeline re-muxes TTS
        run_cmd([
            "ffmpeg", "-y", "-i", str(raw_path),
            "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
            str(output_path),
        ])
        raw_path.unlink(missing_ok=True)
        log(f"Wav2Lip: saved {output_path.name}")
        return True

    except Exception as exc:
        log(f"WARNING: Wav2Lip failed for {image_path.name}: {exc} — falling back to Ken Burns")
        for p in [output_path, output_path.with_suffix(".wav2lip_raw.mp4")]:
            if p.exists():
                p.unlink(missing_ok=True)
        return False


def generate_did_scene(
    image_path: Path,
    audio_path: Path,
    output_path: Path,
    did_api_key: str,
    fal_api_key: str = "",
) -> bool:
    """Animate a scene image with D-ID talking avatar API.
    Uploads audio via fal.ai CDN, sends image as base64 to D-ID, polls for result,
    downloads and strips embedded audio (pipeline re-muxes its own TTS).
    Returns True on success, False on failure."""
    import base64

    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Upload audio to get a public URL (D-ID requires a URL, not a file upload)
    audio_url: str | None = None
    if fal_api_key:
        try:
            import fal_client
            os.environ["FAL_KEY"] = fal_api_key
            log(f"D-ID: uploading audio {audio_path.name} via fal.ai...")
            audio_url = fal_client.upload_file(str(audio_path))
        except Exception as exc:
            log(f"WARNING: fal.ai audio upload failed: {exc}")
    if not audio_url:
        log("WARNING: D-ID requires FAL_KEY to upload audio — skipping this scene")
        return False

    # Base64-encode the image
    suffix = image_path.suffix.lower().lstrip(".")
    if suffix in ("jpg", "jfif"):
        suffix = "jpeg"
    image_b64 = base64.b64encode(image_path.read_bytes()).decode()
    image_data_url = f"data:image/{suffix};base64,{image_b64}"

    headers = {
        "Authorization": f"Basic {base64.b64encode(f'{did_api_key}:'.encode()).decode()}",
        "Content-Type": "application/json",
    }
    payload = {
        "source_url": image_data_url,
        "script": {
            "type": "audio",
            "audio_url": audio_url,
        },
        "config": {
            "fluent": True,
            "pad_audio": 0.0,
            "stitch": True,
        },
    }

    try:
        log(f"D-ID: creating talk for {image_path.name}...")
        resp = requests.post(
            "https://api.d-id.com/talks",
            json=payload,
            headers=headers,
            timeout=60,
        )
        resp.raise_for_status()
        talk_id = resp.json()["id"]
        log(f"D-ID: talk {talk_id} queued — polling...")

        # Poll until done (up to 5 minutes)
        for attempt in range(60):
            time.sleep(5)
            poll = requests.get(
                f"https://api.d-id.com/talks/{talk_id}",
                headers=headers,
                timeout=30,
            )
            poll.raise_for_status()
            data = poll.json()
            status = data.get("status", "")
            if status == "done":
                video_url = data["result_url"]
                break
            elif status == "error":
                raise RuntimeError(f"D-ID error: {data.get('error', {})}")
            if attempt % 6 == 5:
                log(f"D-ID: still processing ({attempt + 1}/60)...")
        else:
            raise RuntimeError("D-ID timed out after 5 minutes")

        # Download result
        raw_path = output_path.with_suffix(".did_raw.mp4")
        log(f"D-ID: downloading result...")
        video_data = requests.get(video_url, timeout=300)
        video_data.raise_for_status()
        raw_path.write_bytes(video_data.content)

        # Strip audio — pipeline re-muxes TTS
        run_cmd([
            "ffmpeg", "-y", "-i", str(raw_path),
            "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
            str(output_path),
        ])
        raw_path.unlink(missing_ok=True)
        log(f"D-ID: saved {output_path.name}")
        return True

    except Exception as exc:
        log(f"WARNING: D-ID failed for {image_path.name}: {exc} — falling back to Ken Burns")
        for p in [output_path, output_path.with_suffix(".did_raw.mp4")]:
            if p.exists():
                p.unlink(missing_ok=True)
        return False


def _save_to_music_library(wav_path: Path, prompt: str, duration_sec: int) -> None:
    """Save a generated music chunk to the reusable music library."""
    import hashlib, json, shutil
    lib_dir = wav_path.parents[2] / "music_library"  # base_dir / music_library
    if not lib_dir.exists():
        lib_dir.mkdir(parents=True, exist_ok=True)
    # Use hash of prompt as filename to avoid duplicates
    slug = hashlib.md5(prompt.encode()).hexdigest()[:12]
    safe_name = "".join(c if c.isalnum() or c in " -_" else "" for c in prompt[:60]).strip().replace(" ", "-").lower()
    lib_name = f"{safe_name}_{slug}"
    lib_wav = lib_dir / f"{lib_name}.wav"
    lib_meta = lib_dir / f"{lib_name}.json"
    if not lib_wav.exists():
        shutil.copy2(str(wav_path), str(lib_wav))
        lib_meta.write_text(json.dumps({
            "prompt": prompt,
            "duration_sec": duration_sec,
            "source": "fal.ai stable-audio",
            "filename": lib_wav.name,
        }, indent=2))
        log(f"Music library: saved {lib_wav.name}")


def generate_fal_music(prompt: str, duration: int, output_path: Path, api_key: str) -> Path | None:
    """Generate background music via fal.ai stable-audio and save as MP3.
    Generates 47-second chunks and loops/concatenates to reach target duration.
    Returns None on failure."""
    try:
        import fal_client
    except ImportError:
        log("WARNING: fal-client not installed — skipping music generation")
        return None
    os.environ["FAL_KEY"] = api_key
    output_path.parent.mkdir(parents=True, exist_ok=True)
    chunk_sec = FAL_MUSIC_CHUNK_MAX
    log(f"fal.ai music generation: '{prompt[:80]}' ({chunk_sec}s chunk, loop to {duration}s)...")
    try:
        result = fal_client.subscribe(
            FAL_MUSIC_MODEL,
            arguments={
                "prompt": prompt,
                "seconds_total": chunk_sec,
                "steps": 100,
                "cfg_scale": 10.0,
            },
        )
        audio_url = result["audio_file"]["url"]
        wav_path = output_path.with_suffix(".wav")
        wav_data = requests.get(audio_url, timeout=180)
        wav_data.raise_for_status()
        wav_path.write_bytes(wav_data.content)
        # Loop the chunk to cover the full video duration, then trim to exact length
        run_cmd([
            "ffmpeg", "-y",
            "-stream_loop", "-1", "-i", str(wav_path),
            "-t", str(duration),
            "-c:a", "libmp3lame", "-ar", "44100", "-ac", "2", "-b:a", "192k",
            str(output_path),
        ])
        # Save original chunk to music library for reuse
        _save_to_music_library(wav_path, prompt, chunk_sec)
        wav_path.unlink(missing_ok=True)
        log(f"Background music saved: {output_path.name}")
        return output_path
    except Exception as exc:
        log(f"WARNING: fal.ai music generation failed ({exc}) — skipping music")
        return None


def mix_narration_with_music(narration: Path, music: Path, output: Path, music_vol: float = 0.15) -> None:
    """Mix TTS narration with background music at reduced volume."""
    run_cmd([
        "ffmpeg", "-y",
        "-i", str(narration),
        "-stream_loop", "-1", "-i", str(music),
        "-filter_complex", f"[1:a]volume={music_vol}[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2",
        "-c:a", "libmp3lame", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        str(output),
    ])


def render_title_card_segment(
    text: str,
    output_path: Path,
    duration: float,
    bg_clips: "list[Path] | None" = None,
) -> None:
    lines = textwrap.wrap(text.replace("\r", ""), width=18)
    line_h = 88  # px per line at fontsize 72
    total_h = len(lines) * line_h
    vf_lines = []
    for i, line in enumerate(lines):
        safe_line = escape_drawtext_text(line)
        y = f"(h-{total_h})/2+{i * line_h}"
        vf_lines.append(
            f"drawtext=fontfile={FONT_PATH}:text='{safe_line}':"
            f"fontcolor=white:fontsize=72:"
            f"x=(w-text_w)/2:y={y}:"
            f"shadowcolor=black@0.8:shadowx=3:shadowy=3"
        )
    vf_text = ",".join(vf_lines)
    if bg_clips:
        clip = random.choice(bg_clips)
        vf = (
            f"scale={DEFAULT_WIDTH}:{DEFAULT_HEIGHT}:force_original_aspect_ratio=increase,"
            f"crop={DEFAULT_WIDTH}:{DEFAULT_HEIGHT},setsar=1,fps={DEFAULT_FPS},"
            + vf_text
        )
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1", "-i", str(clip),
            "-t", f"{duration:.3f}",
            "-vf", vf,
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "2",
            "-shortest",
            str(output_path),
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i",
            f"color=c=black:s={DEFAULT_WIDTH}x{DEFAULT_HEIGHT}:r={DEFAULT_FPS}:d={duration:.3f}",
            "-f", "lavfi", "-i",
            f"anullsrc=r=44100:cl=stereo:d={duration:.3f}",
            "-vf", vf_text,
            "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "2",
            "-shortest",
            str(output_path),
        ]
    run_cmd(cmd)


def concat_segments(segment_files: list[Path], output_path: Path) -> None:
    concat_file = output_path.parent / f"{output_path.stem}_concat.txt"
    concat_file.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in segment_files),
        encoding="utf-8",
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_file),
        "-c",
        "copy",
        str(output_path),
    ]
    run_cmd(cmd)


def mux_audio_and_subtitles(video_path: Path, audio_path: Path, srt_path: Path | None, output_path: Path) -> None:
    cmd = ["ffmpeg", "-y", "-i", str(video_path), "-i", str(audio_path)]
    if srt_path and srt_path.exists():
        subtitles_filter = (
            f"subtitles={str(srt_path).replace(':', r'\\:')}:"
            "force_style='FontName=Noto Sans,FontSize=18,PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=40'"
        )
        cmd += ["-vf", subtitles_filter]
    cmd += ["-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(output_path)]
    run_cmd(cmd)


def build_segment_plan(
    *,
    timed_scenes: list[dict[str, Any]],
    clips: list[Path],
    images_by_index: dict[int, Path],
    gen_videos_by_index: dict[int, Path] | None = None,
    primary_clip: Path | None = None,
    primary_clip_max_offset: float = 0.0,
    clip_max_duration: float = 0.0,
) -> list[dict[str, Any]]:
    gen_videos_by_index = gen_videos_by_index or {}
    shuffled_clips = clips[:]
    random.shuffle(shuffled_clips)
    clip_cycle_index = 0
    # Track playhead position per clip so cuts continue from where they left off
    clip_playheads: dict[Path, float] = {}
    # Randomise start position of primary clip so repeated runs feel different
    if primary_clip and primary_clip_max_offset > 0:
        clip_playheads[primary_clip] = random.uniform(0, primary_clip_max_offset)
    plan: list[dict[str, Any]] = []

    for idx, scene in enumerate(timed_scenes):
        duration = max(1.5, float(scene["end"]) - float(scene["start"]))
        visual_type = scene.get("visual_type", "stock")

        if idx in gen_videos_by_index:
            # AI-generated video takes priority over everything else
            plan.append({"kind": "stock", "source": gen_videos_by_index[idx], "duration": duration, "offset": 0.0, "scene": scene})
        elif visual_type == "primary" and primary_clip:
            # Hero clip — always return to the primary subject footage
            offset = clip_playheads.get(primary_clip, 0.0)
            clip_playheads[primary_clip] = offset + duration
            plan.append({"kind": "stock", "source": primary_clip, "duration": duration, "offset": offset, "scene": scene})
        elif visual_type == "image" and idx in images_by_index:
            plan.append({"kind": "image", "source": images_by_index[idx], "duration": duration, "scene": scene})
        else:
            # stock, title_card (legacy), image without generated asset — all use footage
            # Last resort: if no clips and no primary, reuse nearest available image
            if not shuffled_clips and not primary_clip and images_by_index:
                fallback_img = images_by_index.get(idx) or list(images_by_index.values())[-1]
                plan.append({"kind": "image", "source": fallback_img, "duration": duration, "scene": scene})
            elif not shuffled_clips and primary_clip:
                # No background clips — fall back to primary clip for all scenes
                offset = clip_playheads.get(primary_clip, 0.0)
                clip_playheads[primary_clip] = offset + duration
                plan.append({"kind": "stock", "source": primary_clip, "duration": duration, "offset": offset, "scene": scene})
            else:
                if not shuffled_clips:
                    raise VidCreateError("No source clips available for stock scenes.")

                def _next_clip() -> Path:
                    nonlocal clip_cycle_index
                    clip_filename = scene.get("clip_filename", "")
                    named = next((c for c in shuffled_clips if c.name == clip_filename), None) if clip_filename else None
                    if named:
                        return named
                    src = shuffled_clips[clip_cycle_index % len(shuffled_clips)]
                    clip_cycle_index += 1
                    return src

                if clip_max_duration > 0 and duration > clip_max_duration:
                    # Split the scene into clip-sized chunks so each clip plays once without looping
                    remaining = duration
                    while remaining > 0.05:
                        chunk = min(remaining, clip_max_duration)
                        source = _next_clip()
                        offset = clip_playheads.get(source, 0.0)
                        clip_playheads[source] = offset + chunk
                        plan.append({"kind": "stock", "source": source, "duration": chunk, "offset": offset, "scene": scene})
                        remaining -= chunk
                else:
                    source = _next_clip()
                    offset = clip_playheads.get(source, 0.0)
                    clip_playheads[source] = offset + duration
                    plan.append({"kind": "stock", "source": source, "duration": duration, "offset": offset, "scene": scene})
    return plan


def prepend_hero_with_audio(hero_clip: Path, script_video: Path, output_path: Path) -> None:
    """Scale/crop hero clip to portrait 9:16 and prepend it (with original audio) before the script video."""
    temp_dir = output_path.parent
    hero_portrait = temp_dir / f"_hero_portrait_{output_path.stem}.mp4"

    # Convert hero to portrait 9:16, normalise audio to mono 24kHz AAC
    run_cmd([
        "ffmpeg", "-y", "-i", str(hero_clip),
        "-vf", f"scale={DEFAULT_WIDTH}:{DEFAULT_HEIGHT}:force_original_aspect_ratio=increase:flags=lanczos,crop={DEFAULT_WIDTH}:{DEFAULT_HEIGHT},setsar=1",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
        "-c:a", "aac", "-ar", "24000", "-ac", "1", "-b:a", "69k",
        str(hero_portrait),
    ])

    # Concat hero (with original audio) + script (with TTS audio + subtitles)
    run_cmd([
        "ffmpeg", "-y",
        "-i", str(hero_portrait),
        "-i", str(script_video),
        "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[outv][outa]",
        "-map", "[outv]", "-map", "[outa]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "24000", "-ac", "1",
        str(output_path),
    ])

    hero_portrait.unlink(missing_ok=True)


def render_video_assets(
    *,
    base_dir: Path,
    town_slug: str,
    video_slug: str,
    clips: list[Path],
    video_spec: dict[str, Any],
    audio_path: Path,
    audio_duration: float,
    timed_scenes: list[dict[str, Any]],
    images_by_index: dict[int, Path],
    gen_videos_by_index: dict[int, Path] | None = None,
    output_path: Path,
    subtitles_path: Path,
    primary_clip: Path | None = None,
    primary_clip_max_offset: float = 0.0,
    clip_max_duration: float = 0.0,
    cartoon: bool = False,
) -> None:
    temp_dir = base_dir / "temp" / town_slug / video_slug
    temp_dir.mkdir(parents=True, exist_ok=True)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if subtitles_path is not None:
        subtitles_path.parent.mkdir(parents=True, exist_ok=True)

    write_srt(timed_scenes, subtitles_path)

    plan = build_segment_plan(timed_scenes=timed_scenes, clips=clips, images_by_index=images_by_index, gen_videos_by_index=gen_videos_by_index, primary_clip=primary_clip, primary_clip_max_offset=primary_clip_max_offset, clip_max_duration=clip_max_duration)

    segment_files: list[Path] = []
    for idx, item in enumerate(plan, start=1):
        seg_path = temp_dir / f"seg_{idx:03}.mp4"
        if item["kind"] == "stock":
            render_stock_segment(item["source"], seg_path, item["duration"], offset=item.get("offset", 0.0))
        elif item["kind"] == "image":
            render_image_segment(item["source"], seg_path, item["duration"], cartoon=cartoon)
        else:
            render_title_card_segment(item["text"], seg_path, item["duration"])
        segment_files.append(seg_path)

    visual_track = temp_dir / "visual_track.mp4"
    concat_segments(segment_files, visual_track)
    mux_audio_and_subtitles(visual_track, audio_path, subtitles_path, output_path)


def select_image_scenes(video_spec: dict[str, Any], max_images: int) -> list[tuple[int, dict[str, Any]]]:
    scenes = video_spec.get("scenes", [])
    selected: list[tuple[int, dict[str, Any]]] = []
    for idx, scene in enumerate(scenes):
        if scene.get("visual_type") == "image" and scene.get("visual_prompt"):
            selected.append((idx, scene))
    return selected[:max_images]


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def order_clips_for_story(
    script_text: str,
    clip_names: list[str],
    client: OpenAI,
    text_provider: str,
    claude_model: str,
) -> list[str]:
    """Send script + clip filenames to LLM, get back an ordered list of clips that tells the story."""
    clips_list = "\n".join(f"  - {c}" for c in clip_names)
    system = textwrap.dedent("""
        You are a video editor assembling AI-generated clips into a short drama film.
        You will be given a script and a list of available video clip filenames.
        Your job is to return an ordered list of clip filenames that best tells the story from start to finish.
        Return ONLY a valid JSON array of filenames — nothing else, no code fences, no explanation.
    """).strip()
    user = textwrap.dedent(f"""
        SCRIPT:
        {script_text}

        AVAILABLE CLIPS:
        {clips_list}

        Match each scene in the script to the best clip(s) from the list above and return them in story order.
        Rules:
        - Numbered clips (01_, 02_, etc.) are already in rough scene order for the early scenes — respect that.
        - Named clips describe their content — match them to the right moment in the script.
        - You may use a clip more than once if it fits multiple scenes.
        - You may skip clips that clearly don't belong.
        - Return ONLY a JSON array, e.g.: ["clip_a.mp4", "clip_b.mp4", "clip_c.mp4"]
    """).strip()

    if text_provider == "claude":
        try:
            import anthropic
        except ImportError as exc:
            raise SystemExit("Install anthropic: pip install anthropic") from exc
        ac = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY", ""))
        resp = ac.messages.create(
            model=claude_model,
            max_tokens=2000,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        raw = resp.content[0].text.strip()
    else:
        resp = client.responses.create(
            model=DEFAULT_TEXT_MODEL,
            input=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            max_output_tokens=2000,
        )
        raw = resp.output_text.strip()

    # Strip any accidental code fences
    raw = re.sub(r"^```[a-z]*\n?", "", raw).rstrip("` \n")
    return json.loads(raw)


def run_veo_story(args: argparse.Namespace, base_dir: Path, dirs: dict[str, Path], client: OpenAI) -> int:
    """Handle veo-story mode: reads a script + folder of Veo clips, uses LLM to order them,
    then concatenates in story order to produce a final MP4."""

    if not args.script_file:
        raise SystemExit("--script-file is required for veo-story mode")
    script_file = Path(args.script_file)
    if not script_file.exists():
        raise SystemExit(f"--script-file not found: {script_file}")
    script_text = script_file.read_text(encoding="utf-8")

    clips_dir = Path(args.clips_dir) if args.clips_dir else script_file.parent
    if not clips_dir.exists():
        raise SystemExit(f"Clips directory not found: {clips_dir}")

    clip_files = sorted(f for f in clips_dir.iterdir() if f.suffix.lower() == ".mp4")
    clip_names = [f.name for f in clip_files]
    clip_map = {f.name: f for f in clip_files}
    log(f"Found {len(clip_files)} clips in {clips_dir}")

    # LLM ordering — cached as clip_order.json next to script
    order_path = script_file.parent / "clip_order.json"
    if order_path.exists():
        ordered_clips: list[str] = json.loads(order_path.read_text(encoding="utf-8"))
        log(f"Using existing clip order ({len(ordered_clips)} clips)")
    else:
        log("Ordering clips via LLM...")
        ordered_clips = order_clips_for_story(
            script_text=script_text,
            clip_names=clip_names,
            client=client,
            text_provider=args.text_provider,
            claude_model=args.claude_model,
        )
        order_path.write_text(json.dumps(ordered_clips, indent=2), encoding="utf-8")
        log(f"Saved clip order: {order_path}")

    log(f"Story order ({len(ordered_clips)} clips):")
    for i, c in enumerate(ordered_clips, 1):
        log(f"  {i:02}. {c}")

    if not args.render:
        log("Add --render to concatenate clips into final video.")
        return 0

    slug = slugify(script_file.stem.replace(".md", "").replace(".txt", ""))
    output_dir = Path(args.output_dir) if args.output_dir else dirs["output"] / slug
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{slug}.mp4"

    temp_dir = base_dir / "temp" / "veo-story" / slug
    temp_dir.mkdir(parents=True, exist_ok=True)

    W, H = (1920, 1080) if args.landscape else (1080, 1920)

    segment_files: list[Path] = []
    for i, clip_name in enumerate(ordered_clips):
        clip_path = clip_map.get(clip_name)
        if not clip_path or not clip_path.exists():
            log(f"WARNING: clip not found, skipping: {clip_name}")
            continue
        seg_path = temp_dir / f"seg_{i:03}.mp4"
        if not seg_path.exists():
            run_cmd([
                "ffmpeg", "-y", "-i", str(clip_path),
                "-vf", (
                    f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
                    f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1"
                ),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
                "-c:a", "aac", "-ar", "48000", "-ac", "2",
                str(seg_path),
            ])
        segment_files.append(seg_path)

    log(f"Concatenating {len(segment_files)} segments → {output_path}")
    concat_segments(segment_files, output_path)
    log(f"Rendered: {output_path}")
    return 0


def run_african_cartoon(args: argparse.Namespace, base_dir: Path, dirs: dict[str, Path], client: OpenAI) -> int:
    """Handle african-cartoon mode: reads script.md, formats via LLM to script_out.md,
    loads pre-existing scene images, then renders a cartoon-animated video."""

    # 1. Read script file
    if not args.script_file:
        raise SystemExit("--script-file is required for african-cartoon mode (path to your script.md)")
    script_file = Path(args.script_file)
    if not script_file.exists():
        raise SystemExit(f"--script-file not found: {script_file}")
    raw_script = script_file.read_text(encoding="utf-8")
    log(f"Read script: {script_file} ({len(raw_script)} chars)")

    # 2. Collect available image files FIRST so we can pass them to the LLM
    if args.scene_images_dir:
        scene_images_dir = Path(args.scene_images_dir)
    else:
        scene_images_dir = script_file.parent

    image_files: list[str] = []
    image_file_map: dict[str, Path] = {}  # lower-filename -> Path for lookup
    if scene_images_dir.exists():
        for img_file in sorted(scene_images_dir.iterdir()):
            if img_file.suffix.lower() in IMAGE_EXTS:
                image_files.append(img_file.name)
                image_file_map[img_file.name.lower()] = img_file
        log(f"Found {len(image_files)} image files in {scene_images_dir}")
    else:
        log(f"WARNING: scene-images-dir not found: {scene_images_dir}")

    # 3. Format via LLM → save script_out.md next to script.md
    script_out_path = script_file.parent / "script_out.md"
    # Auto-detect old narration-only format (no Character: fields) and regenerate
    if script_out_path.exists():
        old_text = script_out_path.read_text(encoding="utf-8")
        if "Character:" not in old_text:
            log("Old script_out.md format detected (no Character: fields) — regenerating...")
            script_out_path.unlink()

    if script_out_path.exists():
        log(f"Using existing formatted script: {script_out_path}")
        formatted_script = script_out_path.read_text(encoding="utf-8")
    else:
        log("Formatting script via LLM...")
        formatted_script = format_cartoon_script(
            raw_text=raw_script,
            client=client,
            text_provider=args.text_provider,
            claude_model=args.claude_model,
            target_duration=args.target_duration,
            image_files=image_files,
        )
        script_out_path.write_text(formatted_script, encoding="utf-8")
        log(f"Saved formatted script: {script_out_path}")

    # 4. Parse into video_spec
    video_spec = parse_cartoon_script_md(formatted_script)
    scenes = video_spec["scenes"]
    log(f"Story: '{video_spec['title']}' — {len(scenes)} scenes")

    town_slug = slugify(video_spec["title"])
    video_slug = town_slug

    # 5. Build images_by_index from each scene's image_file field (character-aware)
    images_by_index: dict[int, Path] = {}
    for i, scene in enumerate(scenes):
        img_name = scene.get("image_file", "")
        if not img_name:
            log(f"WARNING: scene {i + 1} has no image assigned")
            continue
        # Exact match first, then case-insensitive
        img_path = image_file_map.get(img_name.lower())
        if img_path:
            images_by_index[i] = img_path
        else:
            log(f"WARNING: scene {i + 1} image '{img_name}' not found in {scene_images_dir}")
    log(f"Mapped {len(images_by_index)}/{len(scenes)} scene images")

    # Save manifest
    manifest_path = dirs["manifests"] / town_slug / f"{video_slug}.json"
    write_json(manifest_path, video_spec)

    if args.dry_run:
        log("Dry run complete — manifest saved, no audio or video rendered.")
        return 0

    if not args.render:
        log("Script formatted and manifest saved. Add --render to produce video.")
        return 0

    # 5. TTS narration
    audio_instructions = (
        args.audio_instructions
        or MODE_CONFIGS["african-cartoon"]["default_audio_instructions"]
    )
    audio_path = dirs["audio"] / town_slug / f"{video_slug}.mp3"
    scene_audio_dir = dirs["audio"] / town_slug / video_slug
    scene_audio_dir.mkdir(parents=True, exist_ok=True)

    scene_audio_pairs = synthesize_speech_per_scene(
        client,
        scenes=scenes,
        audio_dir=scene_audio_dir,
        base_name=video_slug,
        model=DEFAULT_TTS_MODEL,
        voice=args.tts_voice or DEFAULT_TTS_VOICE,
        instructions=audio_instructions,
        tts_provider=args.tts_provider,
        orpheus_voice=args.orpheus_voice,
        orpheus_temperature=args.orpheus_temperature,
        fal_api_key=os.getenv("FAL_KEY", ""),
    )
    if args.audio_speed != 1.0:
        for _, scene_path in scene_audio_pairs:
            apply_audio_speed(scene_path, args.audio_speed)
    if not audio_path.exists():
        concat_audio_scenes([p for _, p in scene_audio_pairs], audio_path)
    timed_scenes, audio_duration = measure_scene_timings(scene_audio_pairs)

    log("Transcribing audio for subtitle sync...")
    for i, (scene, audio_file) in enumerate(scene_audio_pairs):
        words = transcribe_scene_audio(client, audio_file)
        timed_scenes[i]["word_timestamps"] = words

    # Optional background music
    if args.generate_music:
        fal_api_key = os.getenv("FAL_KEY", "")
        if fal_api_key:
            music_prompt = (
                args.music_prompt
                or MODE_CONFIGS["african-cartoon"].get("music_prompt", "warm African cartoon music, no vocals")
            )
            bgmusic_path = dirs["audio"] / town_slug / f"{video_slug}_bgmusic.mp3"
            if not bgmusic_path.exists():
                generate_fal_music(music_prompt, int(audio_duration), bgmusic_path, fal_api_key)
            if bgmusic_path.exists():
                mixed_path = dirs["audio"] / town_slug / f"{video_slug}_mixed.mp3"
                if not mixed_path.exists():
                    log("Mixing narration with background music...")
                    mix_narration_with_music(audio_path, bgmusic_path, mixed_path, music_vol=args.music_volume)
                audio_path = mixed_path

    # 6. Lip-sync animation (optional) — runs per-scene AFTER TTS so audio files exist
    gen_videos_by_index: dict[int, Path] = {}
    if args.cartoon_lipsync:
        fal_api_key = os.getenv("FAL_KEY", "")
        lipsync_provider = getattr(args, "lipsync_provider", "sadtalker")
        did_api_key = getattr(args, "did_api_key", "") or os.getenv("D_ID_API_KEY", "")

        lipsync_dir = dirs["gen_videos"] / town_slug / video_slug / lipsync_provider
        lipsync_dir.mkdir(parents=True, exist_ok=True)

        if lipsync_provider == "latentsync":
            if not fal_api_key:
                log("WARNING: FAL_KEY not set — skipping LatentSync, falling back to Ken Burns")
            else:
                log(f"LatentSync: animating {len(images_by_index)} scene(s)...")
                for scene_idx, image_path in images_by_index.items():
                    scene_video_path = lipsync_dir / f"scene_{scene_idx:02}.mp4"
                    if scene_video_path.exists():
                        log(f"LatentSync: scene {scene_idx + 1} already cached — skipping")
                        gen_videos_by_index[scene_idx] = scene_video_path
                        continue
                    if scene_idx >= len(scene_audio_pairs):
                        log(f"WARNING: no audio for scene {scene_idx + 1} — skipping")
                        continue
                    _, scene_audio_path = scene_audio_pairs[scene_idx]
                    success = generate_latentsync_scene(
                        image_path=image_path,
                        audio_path=scene_audio_path,
                        output_path=scene_video_path,
                        api_key=fal_api_key,
                    )
                    if success:
                        gen_videos_by_index[scene_idx] = scene_video_path
        elif lipsync_provider == "did":
            if not did_api_key:
                log("WARNING: D-ID API key not set (use --did-api-key or D_ID_API_KEY env) — falling back to Ken Burns")
            else:
                log(f"D-ID: animating {len(images_by_index)} scene(s)...")
                for scene_idx, image_path in images_by_index.items():
                    scene_video_path = lipsync_dir / f"scene_{scene_idx:02}.mp4"
                    if scene_video_path.exists():
                        log(f"D-ID: scene {scene_idx + 1} already cached — skipping")
                        gen_videos_by_index[scene_idx] = scene_video_path
                        continue
                    if scene_idx >= len(scene_audio_pairs):
                        log(f"WARNING: no audio for scene {scene_idx + 1} — skipping D-ID for this scene")
                        continue
                    _, scene_audio_path = scene_audio_pairs[scene_idx]
                    success = generate_did_scene(
                        image_path=image_path,
                        audio_path=scene_audio_path,
                        output_path=scene_video_path,
                        did_api_key=did_api_key,
                        fal_api_key=fal_api_key,
                    )
                    if success:
                        gen_videos_by_index[scene_idx] = scene_video_path
        else:
            # SadTalker (fal.ai)
            if not fal_api_key:
                log("WARNING: FAL_KEY not set — skipping SadTalker, falling back to Ken Burns for all scenes")
            else:
                log(f"SadTalker: animating {len(images_by_index)} scene(s)...")
                for scene_idx, image_path in images_by_index.items():
                    scene_video_path = lipsync_dir / f"scene_{scene_idx:02}.mp4"
                    if scene_video_path.exists():
                        log(f"SadTalker: scene {scene_idx + 1} already cached — skipping")
                        gen_videos_by_index[scene_idx] = scene_video_path
                        continue
                    if scene_idx >= len(scene_audio_pairs):
                        log(f"WARNING: no audio for scene {scene_idx + 1} — skipping SadTalker for this scene")
                        continue
                    _, scene_audio_path = scene_audio_pairs[scene_idx]
                    success = generate_sadtalker_scene(
                        image_path=image_path,
                        audio_path=scene_audio_path,
                        output_path=scene_video_path,
                        api_key=fal_api_key,
                        preprocess=args.sadtalker_preprocess,
                        still_mode=args.sadtalker_still,
                        use_enhancer=args.sadtalker_enhancer,
                    )
                    if success:
                        gen_videos_by_index[scene_idx] = scene_video_path
                    # On failure: falls back to images_by_index (Ken Burns) in build_segment_plan

    # 7. Render
    output_dir = Path(args.output_dir) if args.output_dir else dirs["output"] / town_slug
    output_path = output_dir / f"{video_slug}.mp4"
    subtitles_path = dirs["subtitles"] / town_slug / f"{video_slug}.srt"

    render_video_assets(
        base_dir=base_dir,
        town_slug=town_slug,
        video_slug=video_slug,
        clips=[],
        video_spec=video_spec,
        audio_path=audio_path,
        audio_duration=audio_duration,
        timed_scenes=timed_scenes,
        images_by_index=images_by_index,
        gen_videos_by_index=gen_videos_by_index,
        output_path=output_path,
        subtitles_path=subtitles_path,
        cartoon=True,
    )

    log(f"Rendered: {output_path}")

    # Write description file
    desc_path = output_path.with_suffix(".txt")
    desc_path.write_text(
        f"{video_spec['title']}\n\n{video_spec.get('hook', '')}",
        encoding="utf-8",
    )

    if not args.keep_parts:
        import shutil
        temp_video_dir = base_dir / "temp" / town_slug / video_slug
        if temp_video_dir.exists():
            shutil.rmtree(temp_video_dir, ignore_errors=True)
        if scene_audio_dir.exists():
            shutil.rmtree(scene_audio_dir, ignore_errors=True)

    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Automated town-based TikTok video factory")
    parser.add_argument("--base-dir", default=str(_SCRIPT_DIR), help="Working directory root")
    parser.add_argument("--count-per-town", type=int, default=20, help="How many videos to create per town")
    parser.add_argument("--batch-size", type=int, default=4, help="How many concepts to request from the LLM per call")
    parser.add_argument("--town", default="", help="Optional single town slug to process, e.g. penzance")
    parser.add_argument("--render", action="store_true", help="Render MP4s with FFmpeg")
    parser.add_argument("--generate-images", action="store_true", help="Call RunPod for image scenes")
    parser.add_argument("--max-images-per-video", type=int, default=3, help="Max RunPod still images per video")
    parser.add_argument("--generate-videos", action="store_true", help="Call RunPod Pruna for AI-generated video scenes")
    parser.add_argument("--max-videos-per-video", type=int, default=12, help="Max Pruna AI video scenes per video (default: 12)")
    parser.add_argument("--video-duration", type=int, default=5, choices=[5, 8, 10], help="Duration per generated video scene in seconds (default: 5)")
    parser.add_argument("--mixed-mode", action="store_true", help="First N scenes use AI video, rest use stills")
    parser.add_argument("--mixed-mode-videos", type=int, default=2, help="How many scenes get AI video in mixed mode (default: 2)")
    parser.add_argument("--dry-run", action="store_true", help="Generate manifests only, no audio or video")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for clip selection")
    parser.add_argument("--mode", default="uk-comedy", choices=VALID_MODES, help="Video generation mode")
    parser.add_argument("--text-provider", default="openai", choices=["openai", "claude"], help="LLM provider for script generation (default: openai)")
    parser.add_argument("--claude-model", default="claude-sonnet-4-6", help="Claude model to use when --text-provider claude (default: claude-sonnet-4-6)")
    parser.add_argument("--audio-instructions", default="", help="Override TTS voice instructions for all videos")
    parser.add_argument("--tts-voice", default="", help="Override TTS voice (e.g. fable, onyx, nova). Defaults to OPENAI_TTS_VOICE env var.")
    parser.add_argument("--tts-provider", default="openai", choices=["openai", "orpheus"], help="TTS provider: openai (default) or orpheus (fal.ai)")
    parser.add_argument("--orpheus-voice", default="tara", choices=["tara", "leah", "jess", "leo", "dan", "mia", "zac", "zoe"], help="Voice for Orpheus TTS (default: tara)")
    parser.add_argument("--orpheus-temperature", type=float, default=1.3, help="Orpheus TTS temperature 0-2 — higher = more expressive (default: 1.3)")
    parser.add_argument("--primary-clip", default="", help="Path to a single hero clip used for 'primary' visual_type scenes")
    parser.add_argument("--background-dir", default="", help="Directory of background/cutaway clips used for 'stock' scenes when --primary-clip is set")
    parser.add_argument("--primary-clip-max-offset", type=float, default=0.0, help="If set, each video starts the primary clip at a random offset between 0 and this many seconds")
    parser.add_argument("--clip-max-duration", type=float, default=0.0, help="If set, split each scene into clips of at most this many seconds (e.g. 8.0) to avoid looping short clips")
    parser.add_argument("--hero-audio", action="store_true", help="Prepend the hero clip (with its original audio) before the TTS script portion")
    parser.add_argument("--town-display", default="", help="Override the display name shown to the AI (e.g. 'Girls from Penzance')")
    parser.add_argument("--background-music", default="", help="Path to an MP3 to use as background music instead of TTS narration")
    parser.add_argument("--generate-music", action="store_true", help="Generate background music via fal.ai and mix under narration")
    parser.add_argument("--music-only", action="store_true", help="Generate music via fal.ai as the sole audio track — no TTS narration")
    parser.add_argument("--music-prompt", default="", help="Override the music generation prompt (default: use mode's music_prompt)")
    parser.add_argument("--music-volume", type=float, default=0.15, help="Background music volume relative to narration (default: 0.15)")
    parser.add_argument("--landscape", action="store_true", help="Render in landscape 1920x1080 instead of portrait 1080x1920")
    parser.add_argument("--long-form", action="store_true", help="Long-form YouTube mode: enables --landscape and sets --target-duration to 600 if not specified")
    parser.add_argument("--audio-speed", type=float, default=1.2, help="Speed factor for TTS audio (e.g. 1.2 = 20%% faster)")
    parser.add_argument("--keep-parts", action="store_true", help="Keep all intermediate files (scene segments, per-scene audio) for post-production tweaks")
    parser.add_argument("--target-duration", type=int, default=90, help="Target video duration in seconds (default: 90)")
    # ── simple-cut mode options ────────────────────────────────────────────────
    parser.add_argument("--output-dir", default="", help="Override output directory (all videos written flat to this folder)")
    parser.add_argument("--cut-duration", type=float, default=0, help="Simple-cut: fixed seconds per clip (0 = use natural clip length, default: 0)")
    parser.add_argument("--cut-max-duration", type=float, default=8.0, help="Simple-cut: max seconds per clip when using natural length (default: 8)")
    parser.add_argument("--cut-shuffle", action="store_true", default=True, help="Simple-cut: shuffle clip order (default: on)")
    parser.add_argument("--no-cut-shuffle", dest="cut_shuffle", action="store_false", help="Simple-cut: keep clips in filename order")
    parser.add_argument("--cut-title", default="", help="Simple-cut: opening title card text (blank = no title card)")
    parser.add_argument("--cut-overlay", action="store_true", help="Simple-cut: burn the clip name as a text label on each cut")
    parser.add_argument("--clip-filter", default="", help="Comma-separated substrings to filter clips by filename in any mode (e.g. 'Siamese,Bengal')")
    parser.add_argument("--cut-to-beat", action="store_true", help="Simple-cut: detect beats in music and snap each clip to a beat boundary (requires librosa)")
    parser.add_argument("--beats-per-cut", type=int, default=4, help="Simple-cut: how many beats per clip when using --cut-to-beat (default: 4 = one bar)")
    parser.add_argument("--keep-clip-audio", action="store_true", help="Simple-cut: keep original clip audio (miaows, ambience) mixed under the music")
    parser.add_argument("--clip-audio-volume", type=float, default=0.35, help="Simple-cut: volume of original clip audio when mixed with music (default: 0.35)")
    # ── countdown mode options ─────────────────────────────────────────────────
    parser.add_argument("--countdown-topic", default="", help="Countdown: topic for the Top 10 list (e.g. 'lazy people', 'apartments', 'Lagos')")
    parser.add_argument("--countdown-voice", default="coral", help="Countdown: TTS voice for the presenter (default: coral)")
    parser.add_argument("--countdown-type", default="breeds", choices=["breeds", "generic"], help="Countdown: 'breeds' for Top 10 cat breeds, 'generic' for any Top 10 list (default: breeds)")
    parser.add_argument("--countdown-count", type=int, default=10, help="Countdown: number of entries, e.g. 5 for Top 5, 7 for Top 7 (default: 10)")
    parser.add_argument("--script-file", default="", help="Path to script.md — used by african-cartoon and veo-story modes")
    parser.add_argument("--clips-dir", default="", help="veo-story: directory of video clips to order and join")
    parser.add_argument("--scene-images-dir", default="", help="African-cartoon: directory of pre-existing scene images named scene1.png, scene2.png etc.")
    parser.add_argument("--cartoon-lipsync", action="store_true", help="African-cartoon: animate each scene image with lip-sync (provider set by --lipsync-provider)")
    parser.add_argument("--lipsync-provider", default="latentsync", choices=["latentsync", "sadtalker", "did"], help="Lip-sync provider: latentsync (fal.ai, best for cartoons, default), sadtalker (fal.ai), or did (D-ID REST API)")
    parser.add_argument("--did-api-key", default="", help="D-ID API key (or set D_ID_API_KEY env var)")
    parser.add_argument("--sadtalker-preprocess", default="full", choices=["full", "crop", "resize"], help="SadTalker preprocess mode: full=whole image, crop=face crop, resize=resize+face (default: full)")
    parser.add_argument("--sadtalker-enhancer", action="store_true", help="SadTalker: use GFPGAN face enhancer (better quality, slower)")
    parser.add_argument("--sadtalker-still", action="store_true", help="SadTalker: still mode — minimal head movement, mouth only")
    parser.add_argument("--run-series", default="", help="Path to a series YAML file. Runs all videos defined in the file sequentially, skipping all other flags.")
    return parser.parse_args()


def require_binary(name: str) -> None:
    result = subprocess.run(["bash", "-lc", f"command -v {shlex.quote(name)} >/dev/null 2>&1"])
    if result.returncode != 0:
        raise SystemExit(f"Required binary not found on PATH: {name}")


def run_series(series_path: Path) -> int:
    """Run a series of videos defined in a YAML file.

    The YAML has a top-level `defaults` block (optional) with flags common to all
    videos (mode, output_dir, target_duration, audio_speed, tts_voice,
    audio_instructions, primary_clip_max_offset, clip_max_duration,
    generate_music, music_volume, base_dir, etc.) and a `videos` list where each
    entry has: slug, seed, display, primary, pool (list of clip paths),
    music_prompt (optional), and any per-video overrides.

    For each video we build a /tmp symlink pool that contains exactly the
    primary + pool clips, then invoke this script as a subprocess with the right
    flags. Subprocess call uses a list, so paths with spaces work without shell
    quoting headaches — this is what kills the nested-docker --output-dir bug.
    """
    if not _YAML_AVAILABLE:
        raise SystemExit("--run-series requires pyyaml. Add pyyaml to requirements.txt and rebuild the Docker image.")
    if not series_path.is_file():
        raise SystemExit(f"Series file not found: {series_path}")

    data = yaml.safe_load(series_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("videos"), list):
        raise SystemExit(f"Series file must be a mapping with a `videos` list: {series_path}")

    defaults: dict[str, Any] = data.get("defaults") or {}
    videos: list[dict[str, Any]] = data["videos"]
    print(f"[series] Running {len(videos)} videos from {series_path.name}")

    # Ensure output dir exists (the subprocess will re-create if needed, but doing
    # it here gives an early clear failure on bad paths)
    out_dir = defaults.get("output_dir")
    if out_dir:
        Path(out_dir).mkdir(parents=True, exist_ok=True)

    failures: list[str] = []
    for idx, video in enumerate(videos, start=1):
        slug = video.get("slug") or f"video-{idx:02}"
        print(f"\n{'=' * 50}\n[series] ({idx}/{len(videos)}) {slug} — {video.get('display', '')}\n{'=' * 50}")

        # Build per-video symlink pool
        pool_dir = Path(f"/tmp/pool_{slug}")
        if pool_dir.exists():
            for child in pool_dir.iterdir():
                try:
                    child.unlink()
                except OSError:
                    pass
        else:
            pool_dir.mkdir(parents=True, exist_ok=True)

        primary_src = Path(video.get("primary", ""))
        if not primary_src.is_file():
            print(f"[series] ERROR: primary clip missing: {primary_src}", file=sys.stderr)
            failures.append(slug)
            continue
        primary_link = pool_dir / primary_src.name
        if not primary_link.exists():
            os.symlink(primary_src, primary_link)

        pool_items = video.get("pool") or []
        for clip_path in pool_items:
            src = Path(clip_path)
            if not src.is_file():
                print(f"[series] WARN: pool clip missing, skipping: {src}", file=sys.stderr)
                continue
            link = pool_dir / src.name
            if not link.exists():
                os.symlink(src, link)

        # Merge defaults + per-video overrides
        merged: dict[str, Any] = {**defaults, **{k: v for k, v in video.items() if k not in ("primary", "pool", "slug", "display")}}

        # Build the CLI argv
        argv: list[str] = [
            sys.executable,
            str(Path(__file__).resolve()),
            "--town", slug,
            "--town-display", video.get("display", slug),
            "--count-per-town", "1",
            "--primary-clip", str(primary_link),
            "--background-dir", str(pool_dir),
            "--render",
        ]

        # Map of series-yaml keys → CLI flag names. Anything not listed here is
        # passed through as --<kebab-key> <value>. Booleans become flags.
        flag_map = {
            "mode": "--mode",
            "base_dir": "--base-dir",
            "output_dir": "--output-dir",
            "target_duration": "--target-duration",
            "audio_speed": "--audio-speed",
            "tts_voice": "--tts-voice",
            "tts_provider": "--tts-provider",
            "audio_instructions": "--audio-instructions",
            "music_prompt": "--music-prompt",
            "music_volume": "--music-volume",
            "primary_clip_max_offset": "--primary-clip-max-offset",
            "clip_max_duration": "--clip-max-duration",
            "seed": "--seed",
            "text_provider": "--text-provider",
            "claude_model": "--claude-model",
        }
        bool_flags = {
            "generate_music": "--generate-music",
            "music_only": "--music-only",
            "generate_images": "--generate-images",
            "generate_videos": "--generate-videos",
            "landscape": "--landscape",
            "long_form": "--long-form",
            "keep_parts": "--keep-parts",
        }

        for key, cli in flag_map.items():
            if key in merged and merged[key] not in (None, ""):
                argv.extend([cli, str(merged[key])])
        for key, cli in bool_flags.items():
            if merged.get(key):
                argv.append(cli)

        print(f"[series] invoking: {' '.join(shlex.quote(a) for a in argv)}")
        result = subprocess.run(argv)
        if result.returncode != 0:
            print(f"[series] FAIL: {slug} exited {result.returncode}", file=sys.stderr)
            failures.append(slug)

    print(f"\n[series] Done. {len(videos) - len(failures)}/{len(videos)} succeeded.")
    if failures:
        print(f"[series] Failed: {', '.join(failures)}", file=sys.stderr)
        return 1
    return 0


def main() -> int:
    args = parse_args()

    # Series runner short-circuits everything else
    if args.run_series:
        return run_series(Path(args.run_series))

    random.seed(args.seed)

    # Long-form mode: enable landscape and raise default target duration to 10 minutes
    if args.long_form:
        args.landscape = True
        if args.target_duration == 90:
            args.target_duration = 600

    # Landscape mode: swap width/height globals for all render calls
    if args.landscape:
        global DEFAULT_WIDTH, DEFAULT_HEIGHT
        DEFAULT_WIDTH, DEFAULT_HEIGHT = 1920, 1080

    base_dir = Path(args.base_dir)
    dirs = ensure_dirs(base_dir)

    require_binary("ffmpeg")
    require_binary("ffprobe")

    # Simple-cut mode bypasses all AI/TTS — route here before any API key checks
    if args.mode == "simple-cut":
        return run_simple_cut(args, base_dir, dirs)

    openai_api_key = os.getenv("OPENAI_API_KEY")
    if not openai_api_key:
        raise SystemExit("OPENAI_API_KEY is required")

    runpod_api_key = os.getenv("RUNPOD_API_KEY", "")
    runpod_endpoint_id = os.getenv("RUNPOD_ENDPOINT_ID", "")

    mode_needs_images = MODE_CONFIGS.get(args.mode, {}).get("all_scenes_image", False)
    if (args.generate_images or mode_needs_images or args.generate_videos) and not runpod_api_key:
        raise SystemExit("RUNPOD_API_KEY is required when using --generate-images or --generate-videos")
    if (args.generate_images or mode_needs_images) and not runpod_endpoint_id:
        raise SystemExit("RUNPOD_ENDPOINT_ID is required when using --generate-images")

    client = OpenAI(api_key=openai_api_key)

    if args.mode == "countdown":
        return run_countdown(args, base_dir, dirs, client)

    if args.mode == "veo-story":
        return run_veo_story(args, base_dir, dirs, client)

    if args.mode == "african-cartoon":
        return run_african_cartoon(args, base_dir, dirs, client)

    # --primary-clip mode: use one hero clip + background dir for cutaways
    primary_clip: Path | None = None
    primary_topic: str = ""
    if args.primary_clip:
        primary_clip = Path(args.primary_clip)
        if not primary_clip.exists():
            raise SystemExit(f"--primary-clip not found: {primary_clip}")
        bg_dir = Path(args.background_dir) if args.background_dir else primary_clip.parent / "background"
        bg_files = list_video_files(bg_dir) if bg_dir.exists() else []
        # Derive a human-readable topic from the filename by stripping trailing hash/datetime/id suffixes
        stem = primary_clip.stem
        stem_clean = re.sub(r"[_-]?[0-9a-f]{8,}$", "", stem)       # remove trailing hex hash e.g. _c4b0739236
        stem_clean = re.sub(r"[_-]\d{10,}[_-][a-z0-9]{4,}$", "", stem_clean)  # remove _20260113HHMMSS_xxxxx
        stem_clean = re.sub(r"^\d+[_-]", "", stem_clean)             # remove leading number e.g. "11_"
        primary_topic = re.sub(r"[_-]+", " ", stem_clean).strip().title()
        town_key = args.town if args.town else slugify(stem_clean)
        towns: dict[str, list[Path]] = {town_key: bg_files}
        log(f"Primary clip mode: {primary_clip.name} → topic: '{primary_topic}' ({len(bg_files)} background clips from {bg_dir})")
    else:
        source_files = list_video_files(dirs["input"])
        all_image_mode = MODE_CONFIGS.get(args.mode, {}).get("all_scenes_image", False)
        if not source_files and not all_image_mode:
            raise SystemExit(f"No video files found under {dirs['input']}")

        towns = group_clips_by_subject(source_files, dirs["input"])
        if args.town:
            # Accept either the raw value or its slugified form
            town_key = args.town if args.town in towns else slugify(args.town)
            filtered = {town_key: towns.get(town_key, [])}
            if not filtered[town_key] and not all_image_mode:
                raise SystemExit(f"No clips found for subject '{args.town}'")
            towns = filtered
        elif all_image_mode and not towns:
            raise SystemExit("--town <topic> is required when using africa-ghost-stories mode with no input videos")

    log(f"Found subjects: {', '.join(towns.keys())}")

    # Build clip filter list once (used in all modes, not just simple-cut)
    main_clip_filters: list[str] = []
    if args.clip_filter:
        main_clip_filters = [p.strip().lower() for p in args.clip_filter.split(",") if p.strip()]

    for town_slug, clips in towns.items():
        if main_clip_filters:
            clips = [c for c in clips if any(f in c.name.lower() for f in main_clip_filters)]
            if not clips:
                log(f"Skipping {town_slug}: no clips matched --clip-filter")
                continue
        town_display = args.town_display if args.town_display else (primary_topic if primary_topic else display_name_from_slug(town_slug))
        log(f"\n=== Processing: {town_display} ({len(clips)} clips) ===")

        used_titles: list[str] = []
        for idx in range(1, args.count_per_town + 1):
            # Check for pre-written manifest before calling LLM
            pre_manifest = dirs["manifests"] / town_slug / f"{town_slug}.json"
            if pre_manifest.exists() and args.count_per_town == 1:
                log(f"\n[{idx}/{args.count_per_town}] Using pre-written manifest: {pre_manifest}")
                video_spec = json.loads(pre_manifest.read_text(encoding="utf-8"))
            else:
                log(f"\n[{idx}/{args.count_per_town}] Generating concept for: {town_display}...")
                mode_cfg = MODE_CONFIGS.get(args.mode, {})
                video_spec = generate_one_video_spec(
                    client,
                    town_display=town_display,
                    clips=clips,
                    model=DEFAULT_TEXT_MODEL,
                    mode=args.mode,
                    target_duration=args.target_duration,
                    text_provider=args.text_provider,
                    claude_model=args.claude_model,
                    previously_used=used_titles,
                    scene_duration=mode_cfg.get("scene_duration", 7),
                    max_output_tokens=mode_cfg.get("max_output_tokens", 8000),
                    primary_clip=primary_clip,
                )
            used_titles.append(video_spec.get("title", f"video-{idx}"))

            video_slug = slugify(video_spec.get("slug") or f"{town_slug}-{idx:02}")
            title = video_spec.get("title") or video_slug
            log(f"\n--- {town_display}: {title} ---")

            manifest_path = dirs["manifests"] / town_slug / f"{video_slug}.json"
            write_json(manifest_path, video_spec)

            if args.dry_run:
                continue

            if args.background_music:
                # Music mode: no TTS — assign fixed duration per scene, loop music to fit
                scenes = video_spec.get("scenes", [])
                scene_dur = args.target_duration / max(len(scenes), 1)
                t = 0.0
                timed_scenes_from_audio = []
                for sc in scenes:
                    timed_scenes_from_audio.append({**sc, "start": t, "end": t + scene_dur})
                    t += scene_dur
                audio_duration = t
                audio_path = dirs["audio"] / town_slug / f"{video_slug}_music.mp3"
                if not audio_path.exists():
                    audio_path.parent.mkdir(parents=True, exist_ok=True)
                    run_cmd([
                        "ffmpeg", "-y",
                        "-stream_loop", "-1", "-i", str(args.background_music),
                        "-t", str(audio_duration),
                        "-c:a", "libmp3lame", "-ar", "44100", "-ac", "2", "-b:a", "192k",
                        str(audio_path),
                    ])
            elif args.music_only:
                # Music-only mode: generate music via fal.ai, no TTS narration
                scenes = video_spec.get("scenes", [])
                scene_dur = args.target_duration / max(len(scenes), 1)
                t = 0.0
                timed_scenes_from_audio = []
                for sc in scenes:
                    timed_scenes_from_audio.append({**sc, "start": t, "end": t + scene_dur})
                    t += scene_dur
                audio_duration = t
                fal_api_key = os.getenv("FAL_KEY", "")
                if not fal_api_key:
                    log("WARNING: FAL_KEY not set — skipping music generation, video will have no audio")
                music_prompt = args.music_prompt or video_spec.get("music_prompt") or mode_cfg.get("music_prompt", "upbeat cute background music, no vocals")
                audio_path = dirs["audio"] / town_slug / f"{video_slug}_bgmusic.mp3"
                if not audio_path.exists():
                    audio_path.parent.mkdir(parents=True, exist_ok=True)
                    generate_fal_music(
                        prompt=music_prompt,
                        duration=int(audio_duration),
                        output_path=audio_path,
                        api_key=fal_api_key,
                    )
            else:
                voice_text = build_voice_text(video_spec)
                if not voice_text:
                    log(f"Skipping {video_slug}: empty narration")
                    continue

                audio_instructions = args.audio_instructions or video_spec.get("audio_instructions") or MODE_CONFIGS[args.mode]["default_audio_instructions"]
                audio_path = dirs["audio"] / town_slug / f"{video_slug}.mp3"
                scene_audio_dir = dirs["audio"] / town_slug / video_slug
                scene_audio_dir.mkdir(parents=True, exist_ok=True)

                scene_audio_pairs = synthesize_speech_per_scene(
                    client,
                    scenes=video_spec["scenes"],
                    audio_dir=scene_audio_dir,
                    base_name=video_slug,
                    model=DEFAULT_TTS_MODEL,
                    voice=args.tts_voice or DEFAULT_TTS_VOICE,
                    instructions=audio_instructions,
                    tts_provider=args.tts_provider,
                    orpheus_voice=args.orpheus_voice,
                    orpheus_temperature=args.orpheus_temperature,
                    fal_api_key=os.getenv("FAL_KEY", ""),
                )
                if args.audio_speed != 1.0:
                    for _, scene_path in scene_audio_pairs:
                        apply_audio_speed(scene_path, args.audio_speed)
                if not audio_path.exists():
                    concat_audio_scenes([p for _, p in scene_audio_pairs], audio_path)
                timed_scenes_from_audio, audio_duration = measure_scene_timings(scene_audio_pairs)

                # Transcribe each scene with Whisper for word-level subtitle sync
                log("Transcribing audio for subtitle sync...")
                for i, (scene, audio_file) in enumerate(scene_audio_pairs):
                    words = transcribe_scene_audio(client, audio_file)
                    timed_scenes_from_audio[i]["word_timestamps"] = words

                if args.generate_music:
                    fal_api_key = os.getenv("FAL_KEY", "")
                    if not fal_api_key:
                        log("WARNING: FAL_KEY not set — skipping music generation")
                    else:
                        music_prompt = args.music_prompt or mode_cfg.get("music_prompt", "ambient background music, gentle and atmospheric, instrumental, no vocals")
                        bgmusic_path = dirs["audio"] / town_slug / f"{video_slug}_bgmusic.mp3"
                        if not bgmusic_path.exists():
                            generate_fal_music(
                                prompt=music_prompt,
                                duration=int(audio_duration),
                                output_path=bgmusic_path,
                                api_key=fal_api_key,
                            )
                        if bgmusic_path.exists():
                            mixed_path = dirs["audio"] / town_slug / f"{video_slug}_mixed.mp3"
                            if not mixed_path.exists():
                                log("Mixing narration with background music...")
                                mix_narration_with_music(audio_path, bgmusic_path, mixed_path, music_vol=args.music_volume)
                            audio_path = mixed_path

            images_by_index: dict[int, Path] = {}
            all_image_mode = MODE_CONFIGS[args.mode].get("all_scenes_image", False)
            image_prompt_suffix = MODE_CONFIGS[args.mode].get("image_prompt_suffix", "")
            max_images = 999 if all_image_mode else args.max_images_per_video
            if args.generate_images or all_image_mode:
                for scene_index, scene in select_image_scenes(video_spec, max_images):
                    prompt = str(scene.get("visual_prompt", "")).strip()
                    if image_prompt_suffix:
                        prompt = f"{prompt}. {image_prompt_suffix}"
                    if not prompt:
                        continue
                    prompt_hash = hash_prompt(prompt)
                    image_path = dirs["images"] / town_slug / f"{video_slug}_{scene_index:02}_{prompt_hash}.png"
                    if not image_path.exists():
                        log(f"Generating RunPod image for scene {scene_index}: {prompt[:80]}...")
                        try:
                            generate_runpod_image(
                                prompt=prompt,
                                output_path=image_path,
                                endpoint_id=runpod_endpoint_id,
                                api_key=runpod_api_key,
                                extra_input={
                                    "width": DEFAULT_WIDTH,
                                    "height": DEFAULT_HEIGHT,
                                },
                            )
                        except Exception as e:
                            log(f"WARNING: RunPod image failed for scene {scene_index}: {e} — skipping")
                    images_by_index[scene_index] = image_path

            gen_videos_by_index: dict[int, Path] = {}
            if args.generate_videos or args.mixed_mode:
                # mixed_mode: only generate video for first N scenes (default 2), rest are stills
                max_vid_scenes = args.mixed_mode_videos if args.mixed_mode else args.max_videos_per_video
                all_image_scenes = select_image_scenes(video_spec, 999)
                video_candidates = all_image_scenes[:max_vid_scenes] if args.mixed_mode else select_image_scenes(video_spec, args.max_videos_per_video)
                for scene_index, scene in video_candidates:
                    prompt = str(scene.get("visual_prompt", "")).strip()
                    if not prompt:
                        continue
                    prompt_hash = hash_prompt(prompt)
                    vid_path = dirs["gen_videos"] / town_slug / f"{video_slug}_{scene_index:02}_{prompt_hash}.mp4"
                    if not vid_path.exists():
                        log(f"Generating Pruna video for scene {scene_index}: {prompt[:80]}...")
                        result = generate_runpod_video(
                            prompt=prompt,
                            output_path=vid_path,
                            api_key=runpod_api_key,
                            duration=args.video_duration,
                        )
                        if result is None:
                            continue  # flagged — fall back to still image for this scene
                    if vid_path.exists():
                        gen_videos_by_index[scene_index] = vid_path

            if args.render:
                output_path = dirs["output"] / town_slug / f"{video_slug}.mp4"
                subtitles_path = None if (args.background_music or args.music_only) else dirs["subtitles"] / town_slug / f"{video_slug}.srt"
                render_video_assets(
                    base_dir=base_dir,
                    town_slug=town_slug,
                    video_slug=video_slug,
                    clips=clips,
                    video_spec=video_spec,
                    audio_path=audio_path,
                    audio_duration=audio_duration,
                    timed_scenes=timed_scenes_from_audio,
                    images_by_index=images_by_index,
                    gen_videos_by_index=gen_videos_by_index,
                    output_path=output_path,
                    subtitles_path=subtitles_path,
                    primary_clip=primary_clip,
                    primary_clip_max_offset=args.primary_clip_max_offset,
                    clip_max_duration=getattr(args, "clip_max_duration", 0.0),
                )
                # Prepend hero clip with original audio if requested
                if args.hero_audio and primary_clip:
                    script_only = output_path.with_stem(output_path.stem + "_script")
                    output_path.rename(script_only)
                    log(f"Prepending hero audio: {primary_clip.name}")
                    prepend_hero_with_audio(primary_clip, script_only, output_path)
                    script_only.unlink(missing_ok=True)

                log(f"Rendered: {output_path}")
                # Write description text file alongside the video
                desc_path = output_path.with_suffix(".txt")
                title = video_spec.get("title", "")
                hook = video_spec.get("hook", "")
                hashtags = video_spec.get("hashtags", [])
                youtube_description = video_spec.get("youtube_description", "")
                hashtag_str = " ".join(f"#{h.lstrip('#')}" for h in hashtags) if hashtags else ""
                description_lines = []
                if title:
                    description_lines.append(title)
                if youtube_description:
                    description_lines.append(youtube_description)
                elif hook:
                    description_lines.append(hook)
                if hashtag_str:
                    description_lines.append(hashtag_str)
                # YouTube chapters block — written when scenes have chapter_title fields
                vid_scenes = video_spec.get("scenes", [])
                if any(s.get("chapter_title") for s in vid_scenes):
                    chapter_lines = ["Chapters:"]
                    elapsed = 0.0
                    secs_per_scene = args.target_duration / max(len(vid_scenes), 1)
                    for sc in vid_scenes:
                        chapter = sc.get("chapter_title", "").strip()
                        if chapter:
                            mins = int(elapsed) // 60
                            secs = int(elapsed) % 60
                            chapter_lines.append(f"{mins}:{secs:02} {chapter}")
                        elapsed += secs_per_scene
                    description_lines.append("\n".join(chapter_lines))
                desc_path.write_text("\n\n".join(description_lines), encoding="utf-8")
                log(f"Description: {desc_path}")
                # Clean up temp segments to reclaim disk space (skip if --keep-parts)
                if not args.keep_parts:
                    import shutil
                    temp_video_dir = base_dir / "temp" / town_slug / video_slug
                    if temp_video_dir.exists():
                        shutil.rmtree(temp_video_dir, ignore_errors=True)
                    # Clean up per-scene audio files (keep final concatenated mp3)
                    scene_audio_dir = dirs["audio"] / town_slug / video_slug
                    if scene_audio_dir.exists():
                        shutil.rmtree(scene_audio_dir, ignore_errors=True)
                else:
                    log(f"Parts kept: temp/{town_slug}/{video_slug}/ and audio/{town_slug}/{video_slug}/")

    log("\nDone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())