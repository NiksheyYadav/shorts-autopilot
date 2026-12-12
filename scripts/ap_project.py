"""ap_project.py <episode-id>  : assemble the HyperFrames project episodes/<id>/project from episode.json + voice timings.
3D episodes: scene.js (imports ../lib/fa.js, DURATION from ./meta.js, WORDS from ./words.js). HTML episodes: body.html, anim.js, scene.css (use __DUR__)."""
import json, shutil, sys
from ap_common import *

CSS = """
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: 1080px; height: 1920px; overflow: hidden; background: #07061a; }
      #root { position: relative; width: 1080px; height: 1920px; overflow: hidden; font-family: "Inter", sans-serif; }
      #gl { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; }
      .cap { position: absolute; left: 100px; width: 880px; bottom: 392px; padding: 22px 30px; border-radius: 28px;
             background: rgba(7,6,26,.82); color: #fff; font-weight: 800; font-size: 56px; line-height: 1.12; text-align: center; white-space: nowrap; z-index: 60; }
"""
GUARD = """
      // One-line caption rule: measure off-screen, shrink to fit the plate (min 40px), fail the build if it still does not fit.
      document.fonts.ready.then(() => {
        const probe = document.createElement("span");
        probe.style.cssText = "position:absolute;left:-9999px;top:0;visibility:hidden;white-space:nowrap;font-weight:800;font-family:Inter,sans-serif";
        document.getElementById("root").appendChild(probe);
        document.querySelectorAll(".cap").forEach((c) => {
          probe.textContent = c.textContent; let fs = 56; probe.style.fontSize = fs + "px";
          while (probe.offsetWidth > 820 && fs > 40) { fs -= 2; probe.style.fontSize = fs + "px"; }
          if (probe.offsetWidth > 820) throw new Error("caption too long for one line: " + c.textContent);
          c.style.fontSize = fs + "px";
        });
        probe.remove();
      });
"""

def main(ep_id):
    ep = read_episode(ep_id); ed = episode_dir(ep_id); pd = ed / "project"
    voice = ed / "audio" / "voice.mp3"; words = json.loads((ed / "audio" / "words.json").read_text()); lines = json.loads((ed / "audio" / "lines.json").read_text())
    dur = round(ffprobe_duration(voice), 2)
    (pd / "scenes").mkdir(parents=True, exist_ok=True); (pd / "assets").mkdir(exist_ok=True)
    tl = SKILL / "template" / "lib"
    if not (tl / "three" / "three.module.js").exists(): sys.exit("three.js missing: run scripts/setup.py first")
    if (pd / "lib").exists(): shutil.rmtree(pd / "lib")
    shutil.copytree(tl, pd / "lib")
    for f in ("hyperframes.json", "meta.json", "package.json"):
        src = SKILL / "template" / f
        if src.exists(): shutil.copy(src, pd / f)
    (pd / "scenes" / "meta.js").write_text(f"export const DURATION = {dur};\n"); (pd / "scenes" / "words.js").write_text("export const WORDS = " + json.dumps(words) + ";\n")
    for extra in ep.get("data_files", []): shutil.copy(ed / extra, pd / "scenes" / Path(extra).name)
    caps = []
    for c in ep["captions"]:
        ln = lines[c["line"]]; start = max(0.05, ln["start"] - 0.05)
        nxt = lines[c["line"] + 1]["start"] - 0.05 if c["line"] + 1 < len(lines) else dur - 0.05
        caps.append((round(start, 2), round(max(start + 0.6, nxt), 2), c["text"]))
    captions = "\n".join(f'      <div class="clip cap" id="c{i}" data-start="{a}" data-duration="{round(b-a,2)}" data-track-index="5">{t}</div>' for i, (a, b, t) in enumerate(caps))
    mix = ed / "audio" / "mix.m4a"
    if mix.exists(): shutil.copy(mix, pd / "assets" / "mix.m4a")
    audio = f'      <audio id="mix" src="assets/mix.m4a" data-start="0" data-duration="{dur}" data-track-index="9" data-volume="1"></audio>' if mix.exists() else ""
    if ep["kind"] == "3d":
        shutil.copy(ed / ep.get("scene", "scene.js"), pd / "scenes" / "scene.js")
        body = f'<canvas id="gl" class="clip" data-layout-allow-overflow width="1080" height="1920" data-start="0" data-duration="{dur}" data-track-index="1"></canvas>'
        script = 'import { mount } from "./lib/fa.js";\n      import { setup, DURATION } from "./scenes/scene.js";\n      mount({ key: "ep", setup, duration: DURATION });\n      window.__timelines = window.__timelines || {};\n      window.__timelines["main"] = gsap.timeline({ paused: true });'
        head = '<script type="importmap">{"imports":{"three":"./lib/three/three.module.js","three/addons/":"./lib/three/addons/"}}</script>'; css = ""
    else:
        body = (ed / ep.get("body", "body.html")).read_text(encoding="utf-8").replace("__DUR__", str(dur))
        script = (ed / ep.get("anim", "anim.js")).read_text(encoding="utf-8").replace("__DUR__", str(dur)); head = ""
        css = (ed / ep.get("css", "scene.css")).read_text(encoding="utf-8") if (ed / ep.get("css", "scene.css")).exists() else ""
        for a in ep.get("assets", []): shutil.copy(ed / a, pd / "assets" / Path(a).name)
    html = f'''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    {head}
    <style>{CSS}{css}</style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="1080" data-height="1920">
      {body}
{captions}
{audio}
    </div>
    <script type="module">
{GUARD}
{script}
    </script>
  </body>
</html>
'''
    (pd / "index.html").write_text(html, encoding="utf-8"); print(f"project built: {pd}  ({dur} s, {len(caps)} captions)")
if __name__ == "__main__": main(sys.argv[1])
