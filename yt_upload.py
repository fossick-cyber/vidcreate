#!/usr/bin/env python3
"""
yt_upload.py

Upload videos from a "to_upload" folder to YouTube, then move them to "uploaded".

Usage:
    python3 yt_upload.py
    python3 yt_upload.py --dry-run
    python3 yt_upload.py --schedule-days 1 --start-hour 18

Workflow:
    1. Drop MP4s into the to_upload/ folder
    2. Run this script
    3. Each video is uploaded to YouTube (scheduled 1/day by default)
    4. Successfully uploaded files are moved to uploaded/

Requires:
    pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client
    client_secrets.json in the same folder as this script
"""

from __future__ import annotations

import argparse
import json
import os
import pickle
import re
import shutil
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR        = Path(__file__).parent
TO_UPLOAD_DIR   = BASE_DIR / "to_upload"
UPLOADED_DIR    = BASE_DIR / "uploaded"
CLIENT_SECRETS  = BASE_DIR / "client_secrets.json"
TOKEN_FILE      = BASE_DIR / "yt_token.pickle"
MANIFESTS_DIR   = BASE_DIR / "manifests"

SCOPES      = ["https://www.googleapis.com/auth/youtube.upload"]
CATEGORY_ID = "22"   # People & Blogs
LANGUAGE    = "en"

DEFAULT_TAGS = [
    "Africa", "AfricaTheBrave", "AfricanCulture", "AfricaTravel",
    "NigerianComedy", "AfricanLife", "Africa54", "AfricaTikTok",
    "WestAfrica", "EastAfrica", "AfricaIsNotACountry",
]


def log(msg: str) -> None:
    print(msg, flush=True)


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return re.sub(r"-{2,}", "-", value).strip("-") or "untitled"


def get_youtube():
    try:
        from google.auth.transport.requests import Request
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
    except ImportError:
        raise SystemExit(
            "Missing dependencies. Run:\n"
            "  pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client"
        )

    if not CLIENT_SECRETS.exists():
        raise SystemExit(f"client_secrets.json not found at {CLIENT_SECRETS}")

    credentials = None
    if TOKEN_FILE.exists():
        with open(TOKEN_FILE, "rb") as f:
            credentials = pickle.load(f)

    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS), SCOPES)
            credentials = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "wb") as f:
            pickle.dump(credentials, f)

    return build("youtube", "v3", credentials=credentials)


def find_manifest(video_path: Path) -> dict | None:
    slug = video_path.stem
    for manifest_path in MANIFESTS_DIR.rglob("*.json"):
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and slugify(data.get("title", "")) == slug:
                return data
        except Exception:
            continue
    return None


def build_title(video_path: Path, manifest: dict | None) -> str:
    if manifest:
        title = manifest.get("title", "").strip()
        if title:
            return title[:100]
    return video_path.stem.replace("-", " ").replace("_", " ").title()[:100]


def build_description(manifest: dict | None) -> str:
    lines = []
    if manifest:
        hook = manifest.get("hook", "").strip()
        if hook:
            lines.append(hook)
            lines.append("")
        scenes = manifest.get("scenes", [])
        spoken = " ".join(
            s.get("spoken_line", "").strip()
            for s in scenes if s.get("spoken_line", "").strip()
        )
        if spoken:
            lines.append(spoken[:800])
            lines.append("")
    lines.append("🌍 Africa The Brave — celebrating the real Africa.")
    lines.append("")
    lines.append(" ".join(f"#{t}" for t in DEFAULT_TAGS))
    return "\n".join(lines)[:5000]


def upload_video(youtube, video_path: Path, title: str, description: str,
                 publish_at: str | None, dry_run: bool) -> str | None:
    from googleapiclient.http import MediaFileUpload

    privacy = "private" if publish_at else "public"
    status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
    if publish_at:
        status["publishAt"] = publish_at

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": DEFAULT_TAGS,
            "categoryId": CATEGORY_ID,
            "defaultLanguage": LANGUAGE,
            "defaultAudioLanguage": LANGUAGE,
        },
        "status": status,
    }

    if dry_run:
        log(f"  [DRY RUN] Would upload: {video_path.name}")
        log(f"  Title:     {title}")
        log(f"  Scheduled: {publish_at or 'public immediately'}")
        return "dry-run-id"

    media = MediaFileUpload(
        str(video_path), mimetype="video/mp4",
        resumable=True, chunksize=10 * 1024 * 1024
    )
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status_obj, response = request.next_chunk()
        if status_obj:
            log(f"  Uploading... {int(status_obj.progress() * 100)}%")

    return response.get("id", "")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Upload videos from to_upload/ to YouTube")
    parser.add_argument("--schedule-days", type=float, default=1.0,
                        help="Days between each scheduled upload (default: 1)")
    parser.add_argument("--start-hour", type=int, default=18,
                        help="Hour of day UTC to publish (default: 18 = 6pm UTC)")
    parser.add_argument("--no-schedule", action="store_true",
                        help="Publish immediately as public instead of scheduling")
    parser.add_argument("--dry-run", action="store_true",
                        help="Preview without uploading or moving files")
    parser.add_argument("--whoami", action="store_true",
                        help="Show which YouTube channel the token is authenticated as, then exit")
    parser.add_argument("--reauth", action="store_true",
                        help="Delete saved token and re-authenticate (use to switch channels)")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if args.reauth and TOKEN_FILE.exists():
        TOKEN_FILE.unlink()
        log("Token deleted. Re-authenticating...")

    if args.whoami:
        youtube = get_youtube()
        response = youtube.channels().list(part="snippet", mine=True).execute()
        channels = response.get("items", [])
        if not channels:
            log("No channels found for this account.")
        for ch in channels:
            name = ch["snippet"]["title"]
            cid = ch["id"]
            log(f"Channel: {name}  (id: {cid})  https://youtube.com/channel/{cid}")
        return 0

    TO_UPLOAD_DIR.mkdir(exist_ok=True)
    UPLOADED_DIR.mkdir(exist_ok=True)

    videos = sorted(TO_UPLOAD_DIR.glob("*.mp4"))
    if not videos:
        log(f"No MP4s found in {TO_UPLOAD_DIR}")
        log("Drop videos into that folder and run again.")
        return 0

    log(f"Found {len(videos)} video(s) to upload.")

    if not args.dry_run:
        log("Authenticating with YouTube...")
        youtube = get_youtube()
        log("Authenticated.\n")
    else:
        youtube = None
        log("")

    # First scheduled time: tomorrow at start_hour UTC
    now = datetime.now(timezone.utc)
    start = now.replace(hour=args.start_hour, minute=0, second=0, microsecond=0)
    if start <= now:
        start += timedelta(days=1)

    failed = []

    for idx, video_path in enumerate(videos):
        log(f"[{idx + 1}/{len(videos)}] {video_path.name}")

        manifest = find_manifest(video_path)
        title = build_title(video_path, manifest)
        description = build_description(manifest)

        if args.no_schedule:
            publish_at = None
        else:
            publish_dt = start + timedelta(days=idx * args.schedule_days)
            publish_at = publish_dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")

        try:
            video_id = upload_video(
                youtube, video_path,
                title=title,
                description=description,
                publish_at=publish_at,
                dry_run=args.dry_run,
            )

            if video_id and not args.dry_run:
                log(f"  Uploaded: https://youtu.be/{video_id}")
                dest = UPLOADED_DIR / video_path.name
                shutil.move(str(video_path), str(dest))
                log(f"  Moved to: uploaded/{video_path.name}")

        except Exception as exc:
            log(f"  ERROR: {exc}")
            failed.append(video_path.name)
            continue

        if not args.dry_run and idx < len(videos) - 1:
            time.sleep(2)

    log(f"\n=== Done. {len(videos) - len(failed)} uploaded, {len(failed)} failed. ===")
    if failed:
        log("Failed files (still in to_upload/):")
        for f in failed:
            log(f"  {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
