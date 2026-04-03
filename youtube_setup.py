#!/usr/bin/env python3
"""
youtube_setup.py — Test your YouTube API credentials and do the initial OAuth flow.

Run this once before using youtube_upload.py to make sure everything works.

Usage:
  python youtube_setup.py
"""

import sys
from pathlib import Path

def check_dependencies():
    missing = []
    for pkg in ["google.oauth2.credentials", "google_auth_oauthlib.flow", "googleapiclient.discovery"]:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg.split(".")[0].replace("_", "-"))
    if missing:
        print("Missing dependencies. Install with:")
        print(f"  pip install {' '.join(set(missing))}")
        sys.exit(1)

check_dependencies()

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
BASE_DIR = Path(__file__).parent
SECRETS_PATH = BASE_DIR / "client_secrets.json"
TOKEN_PATH = BASE_DIR / "youtube_token.json"

def main():
    print("=" * 50)
    print("  YouTube Upload — Setup & Auth Check")
    print("=" * 50)
    print()

    # Check for client_secrets.json
    if not SECRETS_PATH.exists():
        print("STEP 1: Get your client_secrets.json\n")
        print("  1. Go to: https://console.cloud.google.com/")
        print("  2. Create a new project (or select existing)")
        print("  3. Go to APIs & Services → Library")
        print("  4. Search for 'YouTube Data API v3' → Enable it")
        print("  5. Go to APIs & Services → Credentials")
        print("  6. Click 'Create Credentials' → 'OAuth client ID'")
        print("  7. Application type: Desktop app")
        print("  8. Download the JSON file")
        print(f"  9. Save it as: {SECRETS_PATH}")
        print()
        print("Then re-run this script.")
        sys.exit(0)

    print(f"✓ Found client_secrets.json")

    # Check/refresh token
    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing existing token...")
            creds.refresh(Request())
            TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
            print("✓ Token refreshed")
        else:
            print("\nOpening browser for YouTube authorisation...")
            print("(Sign in with the Google account that owns your YouTube channel)\n")
            flow = InstalledAppFlow.from_client_secrets_file(str(SECRETS_PATH), SCOPES)
            creds = flow.run_local_server(port=0)
            TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")
            print(f"✓ Token saved to {TOKEN_PATH}")
    else:
        print(f"✓ Token valid ({TOKEN_PATH.name})")

    # Test API connection
    print("\nTesting API connection...")
    youtube = build("youtube", "v3", credentials=creds)
    response = youtube.channels().list(part="snippet", mine=True).execute()
    channels = response.get("items", [])

    if channels:
        channel = channels[0]["snippet"]
        print(f"✓ Connected to channel: {channel['title']}")
        print(f"  Channel ID: {channels[0]['id']}")
    else:
        print("✓ API connected (no channel found on this account)")

    print()
    print("=" * 50)
    print("  All good! You can now run youtube_upload.py")
    print("=" * 50)
    print()
    print("Workflow:")
    print("  1. Move videos + .txt files to:  output/to_upload/")
    print("  2. Run: python youtube_upload.py")
    print("  3. Videos upload as private → moved to output/uploaded/")
    print("  4. Review on YouTube Studio, then publish when ready")
    print()
    print("Daily quota: ~6 uploads per day (default Google limit)")
    print("To upload more: request quota increase at Google Cloud Console")


if __name__ == "__main__":
    main()
