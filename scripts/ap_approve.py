"""ap_approve.py <episode-id> --publish-at 2026-12-14T13:30:00Z --yes
Only after the human said yes in chat: schedules an already-uploaded PRIVATE video (status.privacyStatus stays private, status.publishAt = the time). YouTube then publishes it at that time.
Refuses without --yes, refuses a time in the past (a past publishAt would publish immediately), never sets public directly."""
import datetime as dt, sys
from ap_common import *
from ap_upload import creds
def main():
    a = sys.argv[1:]; ep_id = a[0]; at = a[a.index("--publish-at") + 1] if "--publish-at" in a else None
    if "--yes" not in a or not at: sys.exit("needs --publish-at TIME and --yes (only after the human approved)")
    t = dt.datetime.fromisoformat(at.replace("Z", "+00:00"))
    if t <= dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=15): sys.exit("publish time must be at least 15 minutes in the future")
    y = json.loads((episode_dir(ep_id) / "out" / "youtube.json").read_text()) if (episode_dir(ep_id) / "out" / "youtube.json").exists() else sys.exit("not uploaded yet")
    from googleapiclient.discovery import build
    yt = build("youtube", "v3", credentials=creds()); ep = read_episode(ep_id)
    yt.videos().update(part="status,snippet", body={"id": y["video_id"], "status": {"privacyStatus": "private", "publishAt": at, "selfDeclaredMadeForKids": False}, "snippet": {"title": ep["title"][:100], "description": ep["description"], "tags": ep.get("tags", []), "categoryId": ep.get("category_id", "28")}}).execute()
    print("scheduled", y["video_id"], "for", at)
import json
if __name__ == "__main__": main()
