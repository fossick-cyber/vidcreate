"""
flow_create.py — Automate Google Flow video generation via Playwright

Uses your existing Chrome profile (stays logged into Google).
Generates prompts via OpenAI, then drives Google Flow to create videos.

Usage:
    python flow_create.py --topic "Lagos Market Nigeria" --count 5
    python flow_create.py --topic "African ghost stories" --count 10 --output-dir ./flow_videos
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from openai import OpenAI
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

# ── Config ─────────────────────────────────────────────────────────────────────

GOOGLE_FLOW_URL = "https://labs.google/flow/videos"

CHROME_USER_DATA_DIR = os.path.expandvars(
    r"%LOCALAPPDATA%\Google\Chrome\User Data"
)
CHROME_PROFILE = "Default"  # change to "Profile 1" etc. if needed

DEFAULT_OUTPUT_DIR = Path(__file__).parent / "flow_videos"
POLL_INTERVAL_S = 10        # seconds between checking if video is done
VIDEO_TIMEOUT_S = 300       # max seconds to wait per video (5 min)
BETWEEN_VIDEOS_S = 5        # pause between submitting videos

# ── OpenAI prompt generation ───────────────────────────────────────────────────

SYSTEM_PROMPT = """\
You are a creative director generating short portrait video prompts for Google Veo (AI video generation).
Return a JSON array of strings — each string is one video prompt.
Each prompt must:
- Be for a portrait (9:16 vertical) video clip, about 5-8 seconds long
- Be vivid, cinematic, and specific — describe action, lighting, mood, camera movement
- Include subject, setting, time of day, weather/atmosphere
- NOT include text overlays or subtitles
- Be self-contained (no "continued from..." references)
Return ONLY the JSON array, no other text.
"""

def generate_prompts(client: OpenAI, topic: str, count: int) -> list[str]:
    print(f"Generating {count} video prompts for: {topic}")
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_TEXT_MODEL", "gpt-4.1-mini"),
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Generate {count} portrait video prompts about: {topic}"},
        ],
        temperature=0.9,
    )
    raw = response.choices[0].message.content.strip()
    # Strip markdown code fences if present
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    prompts = json.loads(raw)
    print(f"Got {len(prompts)} prompts.")
    return prompts


# ── Playwright automation ──────────────────────────────────────────────────────

def safe_slug(text: str, max_len: int = 50) -> str:
    slug = re.sub(r"[^\w\s-]", "", text.lower())
    slug = re.sub(r"[\s_]+", "-", slug).strip("-")
    return slug[:max_len]


def wait_for_video_ready(page, timeout_s: int = VIDEO_TIMEOUT_S) -> bool:
    """Poll until a download button or video element appears. Returns True if found."""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        # Look for a download button or completed video indicator
        # These selectors may need adjustment based on actual Flow UI
        try:
            # Try common patterns for a download/save button appearing
            download_btn = page.query_selector(
                "button[aria-label*='download' i], "
                "button[aria-label*='save' i], "
                "a[download], "
                "[data-testid*='download'], "
                "button:has-text('Download')"
            )
            if download_btn:
                return True

            # Also check for video element with a src (means generation complete)
            video_el = page.query_selector("video[src]:not([src=''])")
            if video_el:
                src = video_el.get_attribute("src") or ""
                if src and not src.startswith("blob:"):
                    return True
            # blob: URLs also mean the video is ready
            if video_el:
                return True

        except Exception:
            pass

        print(f"  Waiting for video... ({int(deadline - time.time())}s remaining)")
        time.sleep(POLL_INTERVAL_S)

    return False


def download_video_with_playwright(page, output_path: Path) -> bool:
    """Try to trigger download via the download button."""
    try:
        with page.expect_download(timeout=30000) as dl_info:
            btn = page.query_selector(
                "button[aria-label*='download' i], "
                "button[aria-label*='save' i], "
                "a[download], "
                "button:has-text('Download')"
            )
            if btn:
                btn.click()
            else:
                # Fall back: right-click video and save
                video_el = page.query_selector("video")
                if video_el:
                    video_el.click(button="right")
                    page.wait_for_timeout(500)
                    # Try to find "Save video as" in context menu — browser-dependent
                    return False
        download = dl_info.value
        download.save_as(str(output_path))
        return True
    except Exception as e:
        print(f"  Download attempt failed: {e}")
        return False


def run_flow(prompts: list[str], output_dir: Path, headless: bool = False) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as pw:
        print(f"\nLaunching Chrome with profile: {CHROME_USER_DATA_DIR}")
        print("NOTE: Make sure Chrome is fully closed before running this script.\n")

        browser = pw.chromium.launch_persistent_context(
            user_data_dir=CHROME_USER_DATA_DIR,
            channel="chrome",              # use installed Chrome, not bundled Chromium
            headless=headless,
            args=["--start-maximized"],
            no_viewport=True,
            slow_mo=200,                   # slight slow-mo so UI keeps up
        )

        page = browser.new_page()

        print(f"Opening Google Flow: {GOOGLE_FLOW_URL}")
        page.goto(GOOGLE_FLOW_URL, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(3000)

        # Check we're logged in
        if "accounts.google.com" in page.url or "signin" in page.url.lower():
            print("\n⚠️  Google login required.")
            print("Please log in manually in the browser, then press Enter here to continue...")
            input()

        print(f"\nReady. Will generate {len(prompts)} videos.\n")

        for i, prompt in enumerate(prompts, start=1):
            slug = safe_slug(prompt)
            output_path = output_dir / f"{i:02}_{slug}.mp4"

            if output_path.exists():
                print(f"[{i}/{len(prompts)}] Already exists, skipping: {output_path.name}")
                continue

            print(f"[{i}/{len(prompts)}] Submitting prompt: {prompt[:80]}...")

            try:
                # Navigate to Flow (or new video page)
                page.goto(GOOGLE_FLOW_URL, wait_until="domcontentloaded", timeout=20000)
                page.wait_for_timeout(2000)

                # Find the prompt input — try several selector patterns
                input_el = (
                    page.query_selector("textarea[placeholder*='prompt' i]")
                    or page.query_selector("textarea[placeholder*='describe' i]")
                    or page.query_selector("textarea[aria-label*='prompt' i]")
                    or page.query_selector("div[contenteditable='true']")
                    or page.query_selector("textarea")
                )

                if not input_el:
                    print("  ⚠️  Could not find prompt input. Pausing for manual inspection...")
                    print("  Find the input field, paste your prompt, then press Enter here.")
                    print(f"  Prompt: {prompt}")
                    input()
                else:
                    input_el.click()
                    input_el.fill("")
                    input_el.type(prompt, delay=30)
                    page.wait_for_timeout(500)

                # Find and click the generate/create button
                generate_btn = (
                    page.query_selector("button[aria-label*='generate' i]")
                    or page.query_selector("button[aria-label*='create' i]")
                    or page.query_selector("button:has-text('Generate')")
                    or page.query_selector("button:has-text('Create')")
                    or page.query_selector("button[type='submit']")
                )

                if not generate_btn:
                    print("  ⚠️  Could not find Generate button. Press Enter after clicking it manually.")
                    input()
                else:
                    generate_btn.click()
                    print("  Clicked Generate. Waiting for video...")

                # Wait for video to finish generating
                ready = wait_for_video_ready(page, timeout_s=VIDEO_TIMEOUT_S)

                if ready:
                    print("  Video ready! Attempting download...")
                    success = download_video_with_playwright(page, output_path)
                    if success:
                        print(f"  ✓ Saved: {output_path.name}")
                    else:
                        print(f"  ⚠️  Auto-download failed. Please manually save the video.")
                        print(f"  Save it as: {output_path}")
                        input("  Press Enter when done...")
                else:
                    print(f"  ✗ Timed out waiting for video after {VIDEO_TIMEOUT_S}s")
                    print(f"  You can manually download and save as: {output_path}")
                    input("  Press Enter to continue to next prompt...")

            except PlaywrightTimeoutError as e:
                print(f"  Timeout on prompt {i}: {e}")
            except Exception as e:
                print(f"  Error on prompt {i}: {e}")
                import traceback
                traceback.print_exc()

            if i < len(prompts):
                print(f"  Waiting {BETWEEN_VIDEOS_S}s before next video...")
                time.sleep(BETWEEN_VIDEOS_S)

        print(f"\nDone. Videos saved to: {output_dir}")
        input("Press Enter to close browser...")
        browser.close()


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> int:
    parser = argparse.ArgumentParser(description="Generate videos via Google Flow using Playwright")
    parser.add_argument("--topic", required=True, help="Topic to generate video prompts about")
    parser.add_argument("--count", type=int, default=10, help="Number of videos to generate (default: 10)")
    parser.add_argument("--output-dir", default=str(DEFAULT_OUTPUT_DIR), help="Folder to save videos")
    parser.add_argument("--prompts-file", default="", help="JSON file with pre-generated prompts (skip OpenAI step)")
    parser.add_argument("--headless", action="store_true", help="Run browser headlessly (not recommended for Flow)")
    parser.add_argument("--chrome-profile", default=CHROME_PROFILE, help="Chrome profile name (default: Default)")
    args = parser.parse_args()

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key and not args.prompts_file:
        print("Error: OPENAI_API_KEY not set. Export it or use --prompts-file.")
        return 1

    output_dir = Path(args.output_dir) / re.sub(r"[^\w-]", "-", args.topic.lower())[:40]

    # Load or generate prompts
    if args.prompts_file:
        prompts = json.loads(Path(args.prompts_file).read_text(encoding="utf-8"))
        print(f"Loaded {len(prompts)} prompts from {args.prompts_file}")
    else:
        client = OpenAI(api_key=api_key)
        prompts = generate_prompts(client, args.topic, args.count)

    # Save prompts for reference
    output_dir.mkdir(parents=True, exist_ok=True)
    prompts_path = output_dir / "prompts.json"
    prompts_path.write_text(json.dumps(prompts, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Prompts saved to: {prompts_path}")

    run_flow(prompts, output_dir, headless=args.headless)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
