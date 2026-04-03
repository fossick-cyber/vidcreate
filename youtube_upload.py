#!/usr/bin/env python3
"""
youtube_upload.py — Upload videos from output/to_upload/ to YouTube.

Workflow:
  1. Place .mp4 + matching .txt files in output/to_upload/
  2. Run: python youtube_upload.py
  3. Videos upload to YouTube (default: private), then move to output/uploaded/

First run will open a browser for OAuth approval. Token is saved for future runs.

Usage:
  python youtube_upload.py [options]

Options:
  --to-upload-dir PATH    Folder to scan (default: output/to_upload)
  --uploaded-dir PATH     Folder to move completed uploads (default: output/uploaded)
  --privacy STATUS        public / unlisted / private (default: private)
  --category-id ID        YouTube category ID (default: 15 = Pets & Animals)
  --dry-run               Show what would be uploaded without uploading
  --secrets PATH          Path to client_secrets.json (default: ./client_secrets.json)
  --token PATH            Path to save/load token (default: ./youtube_token.json)
"""

import argparse
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
YOUTUBE_CATEGORY_PETS = "15"
MAX_RETRIES = 5
RETRY_EXCEPTIONS = (IOError,)


# ── Metadata parsing ──────────────────────────────────────────────────────────

def parse_txt_metadata(txt_path: Path) -> dict:
    """Parse a vidcreate .txt sidecar file into YouTube metadata."""
    text = txt_path.read_text(encoding="utf-8").strip()
    lines = text.split("\n")

    title = lines[0].strip()

    # Find the hashtag line
    tag_line_idx = None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip().startswith("#"):
            tag_line_idx = i
            break

    if tag_line_idx is not None:
        desc_lines = lines[1:tag_line_idx]
        after_tags = lines[tag_line_idx + 1:]
        tag_line = lines[tag_line_idx]
        tags = [t.lstrip("#") for t in tag_line.strip().split() if t.startswith("#")]
    else:
        desc_lines = lines[1:]
        after_tags = []
        tags = []

    description = "\n".join(desc_lines).strip()

    # Append chapters and anything after the tag line
    extra = "\n".join(after_tags).strip()
    if extra:
        description = description + "\n\n" + extra

    return {
        "title": title,
        "description": description,
        "tags": tags,
    }


# ── OAuth ─────────────────────────────────────────────────────────────────────

def get_authenticated_service(secrets_path: Path, token_path: Path):
    """Return an authenticated YouTube service, handling OAuth flow if needed."""
    creds = None

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing access token...")
            creds.refresh(Request())
        else:
            if not secrets_path.exists():
                print(f"\nERROR: client_secrets.json not found at {secrets_path}")
                print("\nTo set up YouTube uploads:")
                print("  1. Go to https://console.cloud.google.com/")
                print("  2. Create a project → Enable 'YouTube Data API v3'")
                print("  3. Create OAuth 2.0 credentials (Desktop app)")
                print("  4. Download and save as client_secrets.json in this folder")
                sys.exit(1)
            print("\nOpening browser for YouTube authorisation...")
            flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
            creds = flow.run_local_server(port=0)

        token_path.write_text(creds.to_json(), encoding="utf-8")
        print(f"Token saved to {token_path}")

    return build("youtube", "v3", credentials=creds)


# ── Upload ────────────────────────────────────────────────────────────────────

def upload_video(
    youtube,
    video_path: Path,
    metadata: dict,
    privacy: str,
    category_id: str,
) -> str:
    """Upload a video to YouTube. Returns the video ID."""
    body = {
        "snippet": {
            "title": metadata["title"][:100],  # YouTube max title length
            "description": metadata["description"][:5000],
            "tags": metadata["tags"][:500],
            "categoryId": category_id,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }

    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        resumable=True,
        chunksize=256 * 1024,  # 256KB chunks
    )

    request = youtube.videos().insert(
        part=",".join(body.keys()),
        body=body,
        media_body=media,
    )

    response = None
    retry = 0
    print(f"  Uploading: {video_path.name}")
    print(f"  Title:     {body['snippet']['title']}")
    print(f"  Privacy:   {privacy}")

    while response is None:
        try:
            status, response = request.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                print(f"  Progress:  {pct}%", end="\r")
        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504):
                retry += 1
                if retry > MAX_RETRIES:
                    raise
                wait = 2 ** retry
                print(f"  HTTP {e.resp.status} — retrying in {wait}s...")
                time.sleep(wait)
            else:
                raise
        except RETRY_EXCEPTIONS:
            retry += 1
            if retry > MAX_RETRIES:
                raise
            wait = 2 ** retry
            print(f"  Network error — retrying in {wait}s...")
            time.sleep(wait)

    print()  # newline after progress
    return response["id"]


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Upload cat videos to YouTube")
    parser.add_argument("--to-upload-dir", default="output/to_upload",
                        help="Folder containing videos to upload (default: output/to_upload)")
    parser.add_argument("--uploaded-dir", default="output/uploaded",
                        help="Folder to move uploaded videos to (default: output/uploaded)")
    parser.add_argument("--privacy", default="private",
                        choices=["public", "unlisted", "private"],
                        help="YouTube privacy status (default: private)")
    parser.add_argument("--category-id", default=YOUTUBE_CATEGORY_PETS,
                        help="YouTube category ID (default: 15 = Pets & Animals)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Show what would be uploaded without actually uploading")
    parser.add_argument("--secrets", default="client_secrets.json",
                        help="Path to client_secrets.json (default: ./client_secrets.json)")
    parser.add_argument("--token", default="youtube_token.json",
                        help="Path to OAuth token file (default: ./youtube_token.json)")
    args = parser.parse_args()

    base_dir = Path(__file__).parent
    to_upload_dir = base_dir / args.to_upload_dir
    uploaded_dir = base_dir / args.uploaded_dir
    secrets_path = base_dir / args.secrets
    token_path = base_dir / args.token

    to_upload_dir.mkdir(parents=True, exist_ok=True)
    uploaded_dir.mkdir(parents=True, exist_ok=True)

    # Find all mp4 files in to_upload_dir
    videos = sorted(to_upload_dir.glob("*.mp4"))

    if not videos:
        print(f"No .mp4 files found in {to_upload_dir}")
        print("Move videos (and their matching .txt files) into that folder to upload.")
        sys.exit(0)

    print(f"Found {len(videos)} video(s) to upload:\n")
    for v in videos:
        txt = v.with_suffix(".txt")
        if txt.exists():
            meta = parse_txt_metadata(txt)
            print(f"  {v.name}")
            print(f"    Title: {meta['title']}")
            print(f"    Tags:  {', '.join(meta['tags'][:5])}{'...' if len(meta['tags']) > 5 else ''}")
        else:
            print(f"  {v.name}  (WARNING: no matching .txt — will use filename as title)")
    print()

    if args.dry_run:
        print("Dry run — nothing uploaded.")
        sys.exit(0)

    # Authenticate
    youtube = get_authenticated_service(secrets_path, token_path)

    # Upload each video
    results = []
    for video_path in videos:
        txt_path = video_path.with_suffix(".txt")

        if txt_path.exists():
            metadata = parse_txt_metadata(txt_path)
        else:
            # Fallback: use filename as title
            metadata = {
                "title": video_path.stem.replace("-", " ").title(),
                "description": "",
                "tags": ["cats"],
            }

        print(f"\n[{videos.index(video_path) + 1}/{len(videos)}] {video_path.name}")

        try:
            video_id = upload_video(
                youtube,
                video_path,
                metadata,
                privacy=args.privacy,
                category_id=args.category_id,
            )
            url = f"https://www.youtube.com/watch?v={video_id}"
            print(f"  Uploaded! {url}")

            # Move mp4 and txt to uploaded folder
            shutil.move(str(video_path), uploaded_dir / video_path.name)
            if txt_path.exists():
                shutil.move(str(txt_path), uploaded_dir / txt_path.name)
            print(f"  Moved to: {uploaded_dir.name}/")

            results.append({"file": video_path.name, "id": video_id, "url": url, "status": "ok"})

        except HttpError as e:
            error_body = json.loads(e.content.decode())
            reason = error_body.get("error", {}).get("errors", [{}])[0].get("reason", "unknown")
            print(f"  ERROR: {e.resp.status} — {reason}")
            if reason == "quotaExceeded":
                print("  Daily upload quota exceeded. Try again tomorrow.")
                break
            results.append({"file": video_path.name, "status": "error", "reason": reason})

        except Exception as e:
            print(f"  ERROR: {e}")
            results.append({"file": video_path.name, "status": "error", "reason": str(e)})

    # Summary
    print("\n" + "=" * 50)
    ok = [r for r in results if r["status"] == "ok"]
    fail = [r for r in results if r["status"] != "ok"]
    print(f"Done: {len(ok)} uploaded, {len(fail)} failed")
    for r in ok:
        print(f"  ✓ {r['file']} → {r['url']}")
    for r in fail:
        print(f"  ✗ {r['file']} — {r['reason']}")


if __name__ == "__main__":
    main()
