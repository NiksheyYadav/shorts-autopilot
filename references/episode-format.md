# episode.json
```json
{
  "id": "2026-w50-a", "title": "...", "description": "... #tags", "tags": ["..."],
  "voice": {"voice_id": "<ElevenLabs voice id>", "model": "eleven_v4", "tempo": 1.0},
  "lines": ["8 script lines, each one sentence or clause"],
  "kind": "3d",                       // or "html" for real-proof scenes
  "scene": "scene.js",                // 3d: imports ../lib/fa.js, DURATION from ./meta.js, WORDS from ./words.js
  "data_files": ["scores.js"],        // extra files copied next to the scene
  "body": "body.html", "anim": "anim.js", "css": "scene.css", "assets": ["page.png"],   // html kind (use __DUR__ for the duration)
  "captions": [{"line": 0, "text": "<= about 26 characters, one line"}],
  "sfx": [["thump_door", 0.1, 0]],    // earshot design, seconds, gain dB
  "ambience": "amb_room",             // amb_room | amb_city | null
  "music": true,
  "fact_check": ["claim -> source / what the run showed"]
}
```
Captions start at their line's first word and end at the next line's start. A caption that cannot fit one line at 40 px fails the build.
