# YouTube uploader

## 1. Get Google credentials (once)

1. Open https://console.cloud.google.com and create a project.
2. "APIs & Services" > "Library": enable **YouTube Data API v3**.
3. "Google Auth Platform": set up the consent screen (External), then under
   "Audience" add your own Google account as a test user.
4. "Clients" > "Create client" > application type **Desktop app**.
5. Download the JSON and save it in this folder as `client_secret.json`.

## 2. Install (once)

```bash
cd ~/Documents/youtube-uploader && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

## 3. Upload

```bash
cd ~/Documents/youtube-uploader && .venv/bin/python upload.py ~/Movies/example.mp4 --title "My video"
```

The first run opens your browser to sign in. Videos are private by default.
Run `.venv/bin/python upload.py --help` for all options.

## Notes

- Until your project passes Google's API audit, uploads stay private.
- While the consent screen is in "Testing", the sign-in expires after 7 days
  and you'll be asked to sign in again.
- `client_secret.json` and `token.json` are secrets. Don't share or commit them.
