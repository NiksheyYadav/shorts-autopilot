---
name: shorts-autopilot
description: Weekly autopilot for faceless YouTube Shorts in a modern 3D style. Researches a viewer-first topic, fact-checks every number, writes a 20-30 s looping script, voices it in a cloned ElevenLabs voice, builds a Three.js 3D (or real-proof) video in HyperFrames, scores it with earshot sound design at -14 LUFS, renders at supersampled quality, checks a frame every 2 s, uploads it to YouTube as private plus a review copy, and stops at a human approval gate. Use when asked to make, batch, schedule or automate YouTube Shorts, explainer Shorts, or a weekly Shorts pipeline.
---

# Shorts autopilot

Makes one to three 20-30 second vertical Shorts a week. The human approves the batch; nothing goes public without a yes.

## Hard rules
1. **Nothing public without a yes.** Upload only as `private` with no `publishAt`. `scripts/ap_approve.py` sets `publishAt` and needs `--yes` plus a time at least 15 minutes ahead. Never set a video public directly.
2. **Viewer first.** Value the viewer can use today. Never an ad, a waitlist or a product pitch. The creator's own projects appear only as a worked example, if at all.
3. **Fact-check every number before voicing.** Keep a source for each. If a claim is contested or unmeasured, reword it. Do not stage a proof: run the real tool once, and write the line to match what actually came out (a claim that failed the test is dropped, not rescued by adjusting the demo).
4. **No fake UI.** Show 3D, real recordings or real captured tool output (say it is a replay). Never mock an app screen.
5. **Spend only within the plan.** ElevenLabs characters inside the user's monthly plan are fine. Ask before paid generation outside it (image/video generation, extra credits).
6. Secrets live only in `WORK/.env` and `WORK/client_secret.json`, never in the repo, the episode files or chat. Ask the human to run `python scripts/setup.py --keys` (hidden input) and the one-time YouTube OAuth.

## Setup (once)
```
python scripts/setup.py            # checks node, ffmpeg, python libs, earshot; fetches three.js into template/
python scripts/setup.py --keys     # hidden prompt for the ElevenLabs key -> WORK/.env
python scripts/ap_upload.py --auth # one-time YouTube OAuth (needs WORK/client_secret.json)
```
`WORK` is `$AP_WORK` or `./autopilot-work`. Install earshot from GitHub: `pip install "earshot[listen] @ git+https://github.com/Leonxlnx/earshot"` (the PyPI package of that name is a different project) and its skill: `npx skills add Leonxlnx/earshot`. HyperFrames runs through `npx hyperframes@0.9.28`.

## Weekly run
Work in `WORK/episodes/<id>/` with an `episode.json` (see `examples/first-short/episode.json` and `references/episode-format.md`).

1. **Research.** Search the web for what viewers in the niche are asking this week (AI, dev tools, coding, careers). Pick topics that teach one surprising, checkable fact. Prefer a 3D "inside the machine" cut-away or a real-tool proof. Write 3 candidates with the one-line hook each; pick up to 3.
2. **Fact-check.** For each number and claim, find a primary source (spec page, docs, paper, official statement) or run the tool yourself. Record the results in `episode.json` under `fact_check`. Reword or drop anything that fails. See `references/fact-check.md`.
3. **Script.** 55-75 words, 20-30 s spoken, 8 lines. The hook is one short line in the first second. The last line is an unfinished sentence that the first line completes, so the Short loops. Plain words, no ad, no hype. See `references/style-guide.md`.
4. **Voice.** `python scripts/ap_voice.py <id>` (ElevenLabs API with timestamps), or voice the text with the ElevenLabs connector, save the mp3 and run `ap_voice.py <id> --voice-file file.mp3` (word timings come from faster-whisper). If it runs over 30 s set `voice.tempo` to 1.03-1.05. `--mock` dry-runs without spending.
5. **Scene.** Author `scene.js` (3D, copy the shape of `examples/first-short/scene.js` and read `references/scene-authoring.md`) or `body.html`/`anim.js` (real proof). Cut on the voice: use the word times in `audio/words.json`. Something real or 3D changes every 1-2 s. End state equals start state.
6. **Assemble and sound.** `python scripts/ap_project.py <id>`, then add `sfx` cues and `ambience` to `episode.json` and run `python scripts/ap_mix.py <id>` (earshot sounds, voice on top, -14 LUFS stereo), then `ap_project.py <id>` again so the project picks up the mix. Use the earshot skill's listening check (`earshot critique`, `timeline`, `sheet`) on the render and quote its numbers; never say how audio "sounds".
7. **Render and look.** `python scripts/ap_render.py <id>`. It checks, renders at delivery quality, pulls a frame every 2 s, measures the loop seam and loudness, and writes a review copy. **Open `out/frames_sheet.png` and look at it.** Fix blur, overlap, cropping, dead frames, then re-render. A flat or black frame is a failure.
8. **Upload.** `python scripts/ap_upload.py <id>` (private). Put the review copy `out/review.mp4` in the user's Drive folder with the Drive connector (the upload limit is about 8 MB, so use the review copy, keep the master local).
9. **Approval gate.** `python scripts/ap_review.py <id> <id> ...`, then show the human every title, description, video and check, in one message, and ask one question: approve the batch? Only on a clear yes in chat: `python scripts/ap_approve.py <id> --publish-at <ISO time> --yes` for each approved video.

## Quality bar (what the first audience review flagged)
3D parts looked blurry at 1x. The template now supersamples (`makeStage({ ss: 2 })`), renders with `--quality delivery --crf 14`, and keeps labels large. Keep type in 3D at least 0.25 world units tall, keep the action above the caption plate (the stage `lift`), cap bloom to the brightest points, and review the contact sheet at full size, not only a thumbnail.

## Files
- `scripts/` pipeline steps. `template/lib/fa.js` the Format A 3D toolkit (stage, loop-closing camera path, word blocks, labels, instanced fields, bars, one-line caption guard).
- `examples/first-short/` a complete worked episode (voiced lines, scene, sfx cues).
- `references/` style guide, fact-check method, scene authoring, episode format, sound and YouTube notes.
