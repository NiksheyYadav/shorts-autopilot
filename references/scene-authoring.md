# Authoring a 3D scene (template/lib/fa.js)
A scene is `export async function setup()` returning `(t) => void`, drawn only from time `t` (HyperFrames seeks frames out of order: no Math.random, Date.now, rAF or timers). Import `DURATION` from `./meta.js` and word times from `./words.js`.
```js
import { THREE, PAL, makeStage, camPath, loadFonts, makeLabel, makeWordBlock, makeField, makeBar, span, easeOut, easeBack, easeInOut, smooth, kfv, rng } from "../lib/fa.js";
import { DURATION } from "./meta.js"; export { DURATION };
export async function setup() {
  await loadFonts(); const stage = await makeStage({ canvas: document.getElementById("gl") }); // ss:2 supersampling
  /* build objects once */
  const cam = camPath([{ t: 0, pos: [0,.3,7.4], look: [0,.1,0], fov: 38 }, /* ... */ { t: DURATION, pos: [0,.3,7.4], look: [0,.1,0], fov: 38 }], { loop: true, duration: DURATION });
  return (t) => { /* set transforms from t */ stage.setCamera(cam.sample(t)); stage.render(t); };
}
```
- `camPath(..., {loop:true})` throws unless the last key equals the first: that is what makes the Short loop.
- `kfv(t, [[t0,v0],[t1,v1]])` eased piecewise values; `span(t,a,b)` 0..1 progress; `easeBack` for pops.
- Make everything that appears also disappear by the end, so frame(end) == frame(0). Whole-turn rotations only.
- `makeField(count, {emissive: 0})` for big instanced fields (22k cubes run fine).
- Captions are HTML, not in the scene. They come from `episode.json`.
- Snapshot while building: `npx hyperframes@0.9.28 snapshot --at 0.5,4,9 -o snaps` and look.
- Real-proof (html kind): HTML + GSAP timeline in `anim.js`; type text with a `{n:0}` tween, show/hide layers with opacity tweens, use separate elements for states so frame 0 is the loop state.
