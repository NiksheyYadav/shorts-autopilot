// S1: next-word guessing. Real GPT-2 (small, open) scores. Pure function of t. Loop: end state == start state.
import { THREE, PAL, makeStage, camPath, loadFonts, makeWordBlock, makeLabel, makeBar, makeField, span, easeOut, easeBack, easeInOut, rng } from "../lib/fa.js";
import { STEPS } from "./scores.js";

import { DURATION } from "./meta.js";
export { DURATION };
const TAU = Math.PI * 2;

export async function setup() {
  await loadFonts();
  const stage = await makeStage({ canvas: document.getElementById("gl") });
  const { scene } = stage;

  const hero = makeWordBlock("ChatGPT", { h: 0.9, color: PAL.indigo }); scene.add(hero);
  const ghost = makeWordBlock("?", { h: 0.9, color: PAL.magenta }); scene.add(ghost);

  // sentence: prompt words then the greedy picks (real, from GPT-2)
  const prompt = ["The", "capital", "of", "France", "is"];
  const picks = STEPS.map((s) => s.top[0][0]);
  const all = [...prompt, ...picks];
  const tAppear = [3.04, 3.6, 3.88, 4.14, 4.48, 13.6, 17.68, 18.24, 19.0];
  for (let k = 4; k < picks.length; k++) tAppear.push(20.2 + (k - 4) * 0.2);
  const blocks = all.map((w, i) => { const b = makeWordBlock(w, { h: 0.44, color: i < 5 ? PAL.indigo : PAL.magenta, emissive: 0.1 }); scene.add(b); return b; });

  // flow layout (wrap at 3.2 units), centered rows
  const rows = []; let cur = [], curW = 0;
  blocks.forEach((b, i) => { const w = b.userData.w; if (curW + w > 3.2 && cur.length) { rows.push(cur); cur = []; curW = 0; } cur.push(i); curW += w + 0.1; });
  rows.push(cur);
  const slot = [];
  rows.forEach((r, ri) => { const tot = r.reduce((a, i) => a + blocks[i].userData.w + 0.1, -0.1); let x = -tot / 2; r.forEach((i) => { const w = blocks[i].userData.w; slot[i] = new THREE.Vector3(x + w / 2, 1.75 - ri * 0.62, 0); x += w + 0.1; }); });

  // bars for steps 0..4: 5 bars each with word and percent labels
  const BAR_BASE = -1.95, SP = 0.58;
  const hOf = (p) => 1.55 * Math.pow(p, 0.6);
  const barSets = [];
  for (let s = 0; s < 5; s++) {
    const set = [];
    STEPS[s].top.forEach(([w, p], i) => {
      const bar = makeBar({ w: 0.4, color: i === 0 ? PAL.amber : PAL.magenta }); bar.position.set((i - 2) * SP, BAR_BASE, 0); scene.add(bar);
      const lw = makeLabel(w, { height: 0.2, font: '700 90px "Inter"' }); lw.position.set((i - 2) * SP, BAR_BASE - 0.22, 0.1); scene.add(lw);
      const lp = makeLabel(Math.max(1, Math.round(p * 100)) + "%", { height: 0.2, font: '800 90px "Inter"', color: "#ffd9a0" }); scene.add(lp);
      set.push({ bar, lw, lp, h: hOf(p) });
    });
    barSets.push(set);
  }
  const on = [7.5, 14.9, 17.85, 18.4, 19.15], off = [14.0, 17.5, 18.15, 18.9, 19.95];

  // seeded background field
  const N = 220, r = rng(5), P = [];
  for (let i = 0; i < N; i++) P.push([r() * TAU, Math.acos(2 * r() - 1), 5 + r() * 5, 0.5 + r()]);
  const field = makeField(N, { size: 0.12 }); scene.add(field.mesh);
  const cA = new THREE.Color(PAL.indigo), cB = new THREE.Color(PAL.magenta), tmp = new THREE.Color();

  const cam = camPath([
    { t: 0, pos: [0, 0.3, 7.4], look: [0, 0.1, 0], fov: 38 },
    { t: 1.9, pos: [0.15, 0.4, 5.6], look: [0, 0.2, 0], fov: 38 },
    { t: 4.4, pos: [0, 0.5, 8.6], look: [0, 0.3, 0], fov: 38 },
    { t: 7.6, pos: [0.25, 0.1, 8.3], look: [0, 0.2, 0], fov: 38 },
    { t: 12.0, pos: [-0.25, 0.2, 8.0], look: [0, 0.0, 0], fov: 38 },
    { t: 16.0, pos: [0.2, 0.3, 8.4], look: [0, 0.1, 0], fov: 38 },
    { t: 20.0, pos: [0, 0.5, 9.0], look: [0, 0.3, 0], fov: 38 },
    { t: 21.9, pos: [0, 0.8, 11.2], look: [0, 0.3, 0], fov: 38 },
    { t: 23.4, pos: [0, 0.35, 7.8], look: [0, 0.12, 0], fov: 38 },
    { t: DURATION, pos: [0, 0.3, 7.4], look: [0, 0.1, 0], fov: 38 },
  ], { loop: true, duration: DURATION });

  const tmpV = new THREE.Vector3();
  return (t) => {
    // --- blocks (sentence) ---
    let nextSlot = 0;
    blocks.forEach((b, i) => {
      const ta = tAppear[i];
      const appear = easeBack(span(t, ta, ta + 0.35));
      const dis = easeInOut(span(t, 22.0 + (blocks.length - 1 - i) * 0.06, 22.5 + (blocks.length - 1 - i) * 0.06));
      const s = Math.max(0, appear * (1 - dis));
      b.scale.setScalar(Math.max(1e-4, s));
      b.visible = s > 0.002;
      // fly in from the bar top for the first picks, else from below
      let from;
      if (i >= 5 && i <= 8) { const set = barSets[i - 5]; from = tmpV.set(-2 * SP, BAR_BASE + set[0].h, 0.2); } else from = tmpV.set(slot[i].x, slot[i].y - 1.1, 0.3);
      const f = easeOut(span(t, ta, ta + 0.5));
      b.position.set(from.x + (slot[i].x - from.x) * f, from.y + (slot[i].y - from.y) * f, slot[i].z + (1 - f) * 0.3);
      if (t >= ta) nextSlot = i + 1;
    });

    // --- hero + ghost ---
    const moveUp = easeInOut(span(t, 2.7, 3.4)) - easeInOut(span(t, 22.2, 23.2));
    hero.position.set(0, 0.25 + moveUp * 2.55, 0);
    hero.scale.setScalar(1 - 0.4 * moveUp);
    hero.rotation.y = Math.sin((t / DURATION) * TAU) * 0.15;
    const fl = 0.88 + 0.12 * Math.sin((t / DURATION) * TAU * 6);
    const ghostIn = nextSlot > 0 && nextSlot < all.length && t < 20.0;
    const gTarget = nextSlot > 0 && nextSlot < all.length ? slot[nextSlot] : new THREE.Vector3(0, -0.95, 0);
    const gk = easeInOut(span(t, 2.86, 3.5));
    const gx = (1 - gk) * 0 + gk * gTarget.x, gy = (1 - gk) * -0.95 + gk * gTarget.y;
    ghost.position.set(gx, gy, 0);
    const gHide = easeInOut(span(t, 19.95, 20.3)) * (1 - easeInOut(span(t, 22.4, 23.0)));
    const gScale = (gk > 0 ? 0.5 + 0.5 * (1 - gk) : 1) * fl * (1 - gHide);
    ghost.scale.setScalar(Math.max(1e-4, gScale));

    // --- bars ---
    barSets.forEach((set, s) => {
      set.forEach((o, i) => {
        const g = easeBack(span(t, on[s] + i * 0.08, on[s] + i * 0.08 + 0.5)) * (1 - easeInOut(span(t, off[s], off[s] + 0.35)));
        const h = Math.max(0.001, o.h * g);
        o.bar.scale.y = h; o.bar.visible = g > 0.02;
        o.lw.visible = g > 0.3; o.lp.visible = g > 0.3; o.lp.position.set((i - 2) * SP, BAR_BASE + h + 0.16, 0.1);
        if (s === 0 && i === 0) { const pulse = span(t, 11.3, 11.7); o.bar.material.emissiveIntensity = 0.5 + 0.55 * pulse * (1 - easeInOut(span(t, 12.7, 13.6))); }
      });
    });

    // --- background field ---
    field.update((i, o) => {
      const [th, ph, rad, sp] = P[i]; const a = th + (t / DURATION) * TAU;
      o.x = rad * Math.sin(ph) * Math.cos(a); o.y = rad * Math.cos(ph) * 0.7; o.z = rad * Math.sin(ph) * Math.sin(a) - 4;
      o.s = 0.6 + 0.4 * sp; o.rx = a * 2; o.ry = a * 3; tmp.copy(cA).lerp(cB, (Math.sin(a * 2 + i) + 1) / 2); o.c = tmp;
    });
    stage.setCamera(cam.sample(t));
    stage.render(t);
  };
}
