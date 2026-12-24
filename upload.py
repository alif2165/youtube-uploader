#!/usr/bin/env python3
"""Upload a video file to your YouTube channel with the YouTube Data API v3."""

import argparse
import os
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLIENT_SECRET = HERE / "client_secret.json"
TOKEN = HERE / "token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CHUNK_SIZE = 8 * 1024 * 1024  # must be a multiple of 256 KB
MAX_RETRIES = 8


def parse_args():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path, help="path to the video file")
    p.add_argument("--title", help="defaults to the file name")
    p.add_argument("--description", default="")
    p.add_argument("--tags", default="", help="comma separated")
    p.add_argument("--category", default="22", help="category id, 22 = People & Blogs")
    p.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    p.add_argument("--made-for-kids", action="store_true",
                   help="declare the video as made for children (default: not for children)")
    args = p.parse_args()

    args.video = args.video.expanduser()
    if not args.video.is_file():
        p.error(f"no such file: {args.video}")
    args.title = args.title or args.video.stem
    if len(args.title) > 100:
        p.error("title is longer than 100 characters; pass a shorter --title")
    return args


def get_credentials():
    from google.auth.exceptions import RefreshError
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow

    creds = None
    if TOKEN.exists():
        creds = Credentials.from_authorized_user_file(TOKEN, SCOPES)
    if creds and creds.valid:
        return creds

    if creds and creds.refresh_token:
        try:
            creds.refresh(Request())
        except RefreshError:
            creds = None  # expired or revoked: sign in again
    else:
        creds = None

    if creds is None:
        if not CLIENT_SECRET.exists():
            sys.exit(f"Missing {CLIENT_SECRET}. See README.md, step 1.")
        flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET, SCOPES)
        creds = flow.run_local_server(port=0)

    # The token grants upload access, so keep it readable by you only.
    fd = os.open(TOKEN, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(creds.to_json())
    return creds


def upload(args):
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    youtube = build("youtube", "v3", credentials=get_credentials())
    body = {
        "snippet": {
            "title": args.title,
            "description": args.description,
            "tags": [t.strip() for t in args.tags.split(",") if t.strip()],
            "categoryId": args.category,
        },
        "status": {
            "privacyStatus": args.privacy,
            "selfDeclaredMadeForKids": args.made_for_kids,
        },
    }
    media = MediaFileUpload(str(args.video), mimetype="application/octet-stream",
                            chunksize=CHUNK_SIZE, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response, retries = None, 0
    while response is None:
        try:
            status, response = request.next_chunk()
            retries = 0
            if status:
                print(f"\rUploading: {int(status.progress() * 100)}%", end="", flush=True)
        except (HttpError, OSError) as e:
            if isinstance(e, HttpError) and e.resp.status not in (500, 502, 503, 504):
                sys.exit(f"\nUpload failed: {e}")
            retries += 1
            if retries > MAX_RETRIES:
                sys.exit(f"\nGave up after {MAX_RETRIES} retries: {e}")
            time.sleep(min(2 ** retries, 60) + random.random())

    print(f"\nUploaded: https://youtu.be/{response['id']}")
    actual = response.get("status", {}).get("privacyStatus")
    print(f"Visibility: {actual}")
    if actual != args.privacy:
        print(f"You asked for {args.privacy}; YouTube set {actual}.")


if __name__ == "__main__":
    upload(parse_args())
