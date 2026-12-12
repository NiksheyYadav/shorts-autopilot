# YouTube notes
- Upload with `ap_upload.py`: `privacyStatus: private`, no `publishAt`. Default privacy is public if unspecified, so it is always set explicitly.
- `status.publishAt` is only valid on a private video that was never published, and the update must also send `privacyStatus: private`. A past time publishes at once, so `ap_approve.py` refuses times under 15 minutes ahead.
- `videos.insert` is expensive in quota (a default project allows only a handful per day). Keep batches small.
- Unverified API projects may have uploads locked private until the project passes an audit; check the current policy in the YouTube Data API docs.
- Title <= 100 chars, put the hook early; 3-5 hashtags in the description; `#Shorts` is optional for vertical videos under the Shorts length limit.
