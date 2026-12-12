"""ap_upload.py <episode-id> [--auth] [--dry-run]
Uploads out/master.mp4 to YouTube as PRIVATE with title/description/tags from episode.json and NO publish time. Nothing goes public from here.
One-time setup by the human: create an OAuth client (Desktop app) in Google Cloud, enable YouTube Data API v3, save it as WORK/client_secret.json, then run with --auth.
Quota: videos.insert costs a lot of quota units; the default project quota allows only a handful of uploads a day."""
import json, sys
from ap_common import *
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"]

def creds():
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    tok = WORK / "youtube_token.json"; c = None
    if tok.exists(): c = Credentials.from_authorized_user_file(str(tok), SCOPES)
    if c and c.expired and c.refresh_token: c.refresh(Request())
    if not c or not c.valid:
        cs = WORK / "client_secret.json"
        if not cs.exists(): sys.exit(f"missing {cs}: see the docstring for the one-time OAuth setup")
        c = InstalledAppFlow.from_client_secrets_file(str(cs), SCOPES).run_local_server(port=0); tok.write_text(c.to_json())
    return c

def body(ep):
    return {"snippet": {"title": ep["title"][:100], "description": ep["description"], "tags": ep.get("tags", []), "categoryId": ep.get("category_id", "28"), "defaultLanguage": ep.get("language", "en")},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False}}     # private, no publishAt: the approval step decides

def main():
    a = sys.argv[1:]; 
    if "--auth" in a: creds(); print("authorised"); return
    ep_id = a[0]; ep = read_episode(ep_id); mp4 = episode_dir(ep_id) / "out" / "master.mp4"; b = body(ep)
    if "--dry-run" in a: print(json.dumps(b, indent=1)); print("file:", mp4, mp4.exists()); return
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    yt = build("youtube", "v3", credentials=creds())
    req = yt.videos().insert(part="snippet,status", body=b, media_body=MediaFileUpload(str(mp4), mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024))
    resp = None
    while resp is None: _, resp = req.next_chunk()
    vid = resp["id"]; write_json(episode_dir(ep_id) / "out" / "youtube.json", {"video_id": vid, "privacy": "private", "url": f"https://studio.youtube.com/video/{vid}/edit"}); print("uploaded PRIVATE:", vid)
if __name__ == "__main__": main()
