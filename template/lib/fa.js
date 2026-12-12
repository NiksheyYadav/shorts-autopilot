// Format A template: "Inside the machine" 3D cut-aways.
// Everything here is a pure function of time t (seconds). No Math.random, no Date.now,
// no requestAnimationFrame: HyperFrames seeks frames out of order.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

export { THREE };

// ---- palette (indigo -> magenta -> amber on dark) ------------------------------------------
export const PAL = {
  ground: 0x07061a, indigo: 0x4f46e5, magenta: 0xd946ef, amber: 0xffb020,
  ink: 0xffffff, mint: 0x34d399, dim: 0x2b2a5a,
};

// ---- small math ----------------------------------------------------------------------------
export const clamp01 = (x) => Math.min(1, Math.max(0, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (x) => { x = clamp01(x); return x * x * (3 - 2 * x); };
export const easeOut = (x) => 1 - Math.pow(1 - clamp01(x), 3);
export const easeInOut = (x) => { x = clamp01(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
export const easeBack = (x) => { x = clamp01(x); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); };
// progress of an event that runs from a to b (seconds)
export const span = (t, a, b) => clamp01((t - a) / (b - a));

// piecewise smooth value over time: kfv(t, [[t0,v0],[t1,v1],...]) eased between keys (loop: make last == first)
export function kfv(t, keys) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) { const [a, va] = keys[i], [b, vb] = keys[i + 1]; if (t <= b) return va + (vb - va) * easeInOut((t - a) / Math.max(1e-9, b - a)); }
  return keys[keys.length - 1][1];
}

// seeded PRNG (mulberry32). Never use Math.random.
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ---- looping camera path -------------------------------------------------------------------
// keys: [{t, pos:[x,y,z], look:[x,y,z], fov}]. The path is a Catmull-Rom spline through the keys
// (no stop at each key). With loop:true the last key MUST equal the first, which is what makes the
// Short loop: the final frame is the same camera pose as frame 0. This is checked at build time.
export function camPath(keys, { loop = true, duration } = {}) {
  keys = keys.slice().sort((a, b) => a.t - b.t);
  const n = keys.length;
  const D = duration ?? keys[n - 1].t;
  if (loop) {
    const f = keys[0], l = keys[n - 1];
    const diff = (u, v) => Math.max(...u.map((x, i) => Math.abs(x - v[i])));
    if (diff(f.pos, l.pos) > 1e-6 || diff(f.look, l.look) > 1e-6 || Math.abs((f.fov ?? 40) - (l.fov ?? 40)) > 1e-6) {
      throw new Error("camPath: loop:true needs the last key to equal the first key");
    }
  }
  const at = (i) => {
    if (loop) return keys[((i % (n - 1)) + (n - 1)) % (n - 1)];
    return keys[Math.min(n - 1, Math.max(0, i))];
  };
  const cr = (p0, p1, p2, p3, u) =>
    0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u);
  const out = { pos: new THREE.Vector3(), look: new THREE.Vector3(), fov: 40 };
  return {
    duration: D,
    sample(t) {
      t = Math.min(Math.max(t, keys[0].t), keys[n - 1].t);
      let i = 0;
      while (i < n - 2 && t > keys[i + 1].t) i++;
      const k1 = keys[i], k2 = keys[i + 1];
      let u = (t - k1.t) / Math.max(1e-9, k2.t - k1.t);
      if (k1.ease === "smooth") u = smooth(u);
      const k0 = at(i - 1), k3 = at(i + 2);
      for (let c = 0; c < 3; c++) {
        out.pos.setComponent(c, cr(k0.pos[c], k1.pos[c], k2.pos[c], k3.pos[c], u));
        out.look.setComponent(c, cr(k0.look[c], k1.look[c], k2.look[c], k3.look[c], u));
      }
      out.fov = cr(k0.fov ?? 40, k1.fov ?? 40, k2.fov ?? 40, k3.fov ?? 40, u);
      return out;
    },
  };
}

// ---- stage: renderer, lights, bloom, starfield ---------------------------------------------
export async function makeStage({ canvas, width = 1080, height = 1920, ss = 2, bloom = { strength: 0.5, radius: 0.5, threshold: 0.9 }, bg = PAL.ground, seed = 7, lift = 240 }) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  // ss: supersampling factor. The canvas is drawn at ss x the output size and the browser downsamples it, which removes the jagged/blurry edges.
  renderer.setPixelRatio(1);
  renderer.setSize(width * ss, height * ss, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(bg);
  scene.fog = new THREE.FogExp2(bg, 0.028);

  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.45;

  // warm key, cool rim, dim fill (the 3D guidance: turn the environment/camera, not the object)
  const key = new THREE.DirectionalLight(0xffc27a, 2.6); key.position.set(4, 6, 5); scene.add(key);
  const rim = new THREE.DirectionalLight(0x6a7bff, 2.2); rim.position.set(-5, 3, -4); scene.add(rim);
  scene.add(new THREE.HemisphereLight(0x2a2a5a, 0x05040f, 0.7));

  const camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 200);
  // lift: shift the picture up by N px so the action sits above the lower-third caption plate
  camera.setViewOffset(width, height, 0, lift, width, height);

  // static seeded starfield that slowly rotates with t
  const r = rng(seed), N = 450, pos = new Float32Array(N * 3);
  for (let i = 0; i < N; i++) {
    const rad = 14 + r() * 30, th = r() * Math.PI * 2, ph = Math.acos(2 * r() - 1);
    pos[i * 3] = rad * Math.sin(ph) * Math.cos(th);
    pos[i * 3 + 1] = rad * Math.sin(ph) * Math.sin(th) * 0.6;
    pos[i * 3 + 2] = rad * Math.cos(ph) - 6;
  }
  const sg = new THREE.BufferGeometry(); sg.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  const stars = new THREE.Points(sg, new THREE.PointsMaterial({ color: 0x9aa4ff, size: 0.05, transparent: true, opacity: 0.55, fog: false }));
  scene.add(stars);

  const composer = new EffectComposer(renderer);
  composer.setPixelRatio(1); composer.setSize(width * ss, height * ss);
  composer.addPass(new RenderPass(scene, camera));
  composer.addPass(new UnrealBloomPass(new THREE.Vector2(width * ss, height * ss), bloom.strength, bloom.radius, bloom.threshold));
  composer.addPass(new OutputPass());

  return {
    renderer, scene, camera, key, rim, stars,
    setCamera(s) { camera.position.copy(s.pos); camera.fov = s.fov; camera.updateProjectionMatrix(); camera.lookAt(s.look); },
    render(t) { stars.rotation.y = t * 0.012; composer.render(); },
  };
}

// ---- text: canvas label textures -----------------------------------------------------------
export async function loadFonts() {
  try { await Promise.all([document.fonts.load('700 80px "Inter"'), document.fonts.load('900 80px "Archivo Black"')]); } catch (_) { /* fonts fall back */ }
}

export function makeLabel(text, { height = 0.5, font = '800 96px "Inter"', color = "#dfe2ff", plate = null, pad = 40, minW = 0, res = 2 } = {}) {
  // res: texture resolution multiplier. Labels are canvas textures; at 1x they magnify and look soft, so draw them at 2x.
  const scaled = font.replace(/(\d+)px/, (m, n) => (n * res) + "px"); pad *= res; minW *= res;
  const c = document.createElement("canvas"); const ctx = c.getContext("2d");
  ctx.font = scaled; const w = Math.max(minW, Math.ceil(ctx.measureText(text).width) + pad * 2);
  const h = 160 * res; c.width = w; c.height = h;
  const g = c.getContext("2d"); g.font = scaled; g.textBaseline = "middle"; g.textAlign = "center";
  if (plate) { g.fillStyle = plate; g.beginPath(); g.roundRect(0, 0, w, h, 36 * res); g.fill(); }
  g.fillStyle = color; g.fillText(text, w / 2, h / 2 + 4 * res);
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, toneMapped: false, depthWrite: false });
  const m = new THREE.Mesh(new THREE.PlaneGeometry((w / h) * height, height), mat);
  m.userData.aspect = w / h;
  return m;
}

// a glossy rounded block with a word on its front face (a "token")
export function makeWordBlock(word, { h = 0.9, color = PAL.indigo, emissive = 0.12, font = '800 120px "Inter"' } = {}) {
  const probe = document.createElement("canvas").getContext("2d"); probe.font = font;
  const w = Math.max(h * 1.2, (probe.measureText(word).width / 160) * (h * 0.62) + h * 0.6);
  const g = new THREE.Group();
  const body = new THREE.Mesh(
    new RoundedBoxGeometry(w, h, h * 0.55, 6, 0.1),
    new THREE.MeshStandardMaterial({ color, roughness: 0.42, metalness: 0.15, emissive: color, emissiveIntensity: emissive }),
  );
  g.add(body);
  const label = makeLabel(word, { height: h * 0.62, font, color: "#dfe2ff", pad: 8 });
  label.position.z = h * 0.275 + 0.004; g.add(label);
  g.userData = { w, h, body, label };
  return g;
}

// ---- instanced field (many small cubes at once) --------------------------------------------
export function makeField(count, { size = 0.1, color = PAL.indigo, emissive = 0.22 } = {}) {
  const geo = new THREE.BoxGeometry(size, size, size);
  const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.5, metalness: 0.1, emissive: 0xffffff, emissiveIntensity: emissive });
  const mesh = new THREE.InstancedMesh(geo, mat, count);
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(count * 3), 3);
  const d = new THREE.Object3D(), col = new THREE.Color(color);
  return {
    mesh, count,
    // fn(i, o) fills o = {x,y,z,s,rx,ry,c:THREE.Color|null}; called per instance, per frame
    update(fn) {
      const o = { x: 0, y: 0, z: 0, s: 1, rx: 0, ry: 0, c: col };
      for (let i = 0; i < count; i++) {
        o.x = o.y = o.z = o.rx = o.ry = 0; o.s = 1; o.c = col;
        fn(i, o);
        d.position.set(o.x, o.y, o.z); d.rotation.set(o.rx, o.ry, 0); d.scale.setScalar(Math.max(1e-4, o.s)); d.updateMatrix();
        mesh.setMatrixAt(i, d.matrix); mesh.setColorAt(i, o.c);
      }
      mesh.instanceMatrix.needsUpdate = true; mesh.instanceColor.needsUpdate = true;
    },
  };
}

// glowing bar (for scores, hop pillars, etc). Scale Y from the bottom.
export function makeBar({ w = 0.5, color = PAL.magenta } = {}) {
  const geo = new THREE.BoxGeometry(w, 1, w); geo.translate(0, 0.5, 0);
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color, roughness: 0.4, metalness: 0.1, emissive: color, emissiveIntensity: 0.5 }));
  return m;
}

// ---- driver --------------------------------------------------------------------------------
// Registers the heavy setup as buildReady and wires hf-seek to render(t).
export function mount({ key = "fa", setup, duration }) {
  window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {};
  let renderAt = null;
  window.__hf.buildReady[key] = (async () => {
    renderAt = await setup();
    renderAt(0);
  })();
  window.addEventListener("hf-seek", (e) => {
    const t = Math.min(Math.max(e.detail.time, 0), duration);
    if (renderAt) renderAt(t);
    else e.detail.waitUntil(window.__hf.buildReady[key].then(() => renderAt(t)));
  });
}
