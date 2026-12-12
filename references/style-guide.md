# Style guide (what worked, what the audience flagged)

**Format A, "Inside the machine".** 20-30 s, Three.js 3D cut-aways in HyperFrames. One surprising checkable fact in the first second, then show the mechanism: tokens, cores, packets, waves. Real data on the objects (real model scores, real specs, real wavelengths).
**Format B, real proof.** The viewer's problem, then a real tool run on a clearly fictional sample, shown as real output. Say "replay of real output captured today" on screen when it is a styled replay rather than a screen capture.

## Pacing
- Something real or 3D changes every 1-2 s; cut on the voice (word times in `audio/words.json`).
- One caption line in the lower third on a dark plate, at most ~26 characters, never over busy UI.
- Sound only on things that happen: ticks for words/steps, a thump for the key moment, whooshes for camera moves, quiet ambience and a quiet music loop. No sound on the loop seam.
- Loop: last spoken line is an unfinished sentence that line 1 completes; the final frame equals frame 0; no black end frame.

## Quality (the first review said "blurry")
- 3D: supersample (`makeStage({ ss: 2 })`, default), 2x label textures (`makeLabel`'s `res`), `--quality delivery --crf 14`.
- Type in 3D at least 0.25 world units tall; action above the caption plate (`lift`); no part cropped by the frame unless it is a deliberate dive.
- Keep bloom for the brightest points only; avoid pale moire from dense emissive instances (set `emissive: 0` on big fields).
- Review encodes for the Drive connector are HEVC at about 7 MB; the master is the real quality. Judge quality on the master or `frames_sheet.png`, not on a 1.5 Mbps copy.
- Look at the contact sheet yourself before showing anything.

## Honesty
- A demo that fails the test changes the claim, never the demo (two-column resumes did not scramble in four extractors, so that claim was dropped).
- Contested claims get reworded (a model "not knowing how its sentence ends" vs published planning research).
- Never state a number you did not verify. Show derived numbers as arithmetic (0.122 m / 550 nm).
