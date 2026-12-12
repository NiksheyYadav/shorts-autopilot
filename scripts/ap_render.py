"""ap_render.py <episode-id> [--skip-render] : check -> render (delivery quality) -> frame every 2 s -> loop check -> Drive/review encode -> report.json
The report says what was checked and what was flagged. A human (or Claude) must still LOOK at frames_sheet.png: the automatic test only catches flat or black frames."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
from ap_common import *
HF = "hyperframes@0.9.28"

def check(pd):
    r = run(f"npx --yes {HF} check --json", cwd=str(pd)); out = r.stdout
    try:
        j = json.loads(out[out.index("{"):]); return {s: {"errors": j[s].get("errorCount"), "warnings": j[s].get("warningCount"), "codes": sorted({f.get("code") for f in j[s].get("findings", [])})} for s in ("lint", "runtime", "layout", "craft", "audio") if s in j}
    except Exception as e: return {"error": f"could not parse check output: {e}", "tail": out[-300:]}

def frames(mp4, outdir):
    D = ffprobe_duration(mp4); ts = [round(float(t), 2) for t in np.arange(0, D, 2.0)] + [round(D - 0.05, 2)]; outdir.mkdir(parents=True, exist_ok=True); rep, ims = [], []
    for t in ts:
        f = outdir / f"t{t:05.2f}.png"; run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(mp4), "-frames:v", "1", str(f)])
        im = Image.open(f).convert("RGB"); a = np.asarray(im.resize((270, 480)), dtype=float)[:340]
        std, bright = float(a.std()), float((a.max(axis=2) > 60).mean()); flag = "OK" if (std > 14 and bright > 0.02) else "CHECK"
        rep.append({"t": t, "std": round(std, 1), "bright": round(bright, 3), "flag": flag}); ims.append((t, flag, im.resize((216, 384))))
    cols = 7; rows = (len(ims) + cols - 1) // cols; sh = Image.new("RGB", (216 * cols, 384 * rows)); dr = ImageDraw.Draw(sh)
    for i, (t, flag, im) in enumerate(ims):
        x, y = (i % cols) * 216, (i // cols) * 384; sh.paste(im, (x, y)); dr.rectangle([x, y, x + 78, y + 16], fill=(0, 0, 0)); dr.text((x + 3, y + 2), f"{t}s {flag}", fill=(120, 255, 160) if flag == "OK" else (255, 255, 0))
    sh.save(outdir.parent / "frames_sheet.png"); return rep

def frame_at(mp4, t):
    f = str(mp4) + ".tmp.png"; run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", str(mp4), "-frames:v", "1", "-vf", "scale=270:480", f])
    a = np.asarray(Image.open(f).convert("RGB"), dtype=int); os.remove(f); return a

def loop_check(mp4):
    D = ffprobe_duration(mp4); a, b, y, z = frame_at(mp4, 0), frame_at(mp4, 0.034), frame_at(mp4, D - 0.074), frame_at(mp4, D - 0.04); d = lambda u, v: round(float(np.abs(u - v).mean()), 2)
    normal = max(d(a, b), d(y, z)); loop = d(z, a)
    return {"normal_step": normal, "loop_step": loop, "ok": loop <= max(normal * 1.6, 3.0)}

def loudness(mp4):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4), "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    return {"lufs": float([l for l in r.splitlines() if "I:" in l and "LUFS" in l][-1].split("I:")[1].split("LUFS")[0]), "true_peak_dbfs": float([l for l in r.splitlines() if "Peak:" in l][-1].split("Peak:")[1].split("dBFS")[0])}

def review_encode(master, out, max_mb=7.5):
    """Drive's connector upload limit is about 8 MB, so the review copy is HEVC (far better than H.264 at the same size). The master stays untouched."""
    for crf in range(22, 38, 2):
        run(["ffmpeg", "-y", "-v", "error", "-i", str(master), "-c:v", "libx265", "-preset", "medium", "-crf", str(crf), "-tag:v", "hvc1", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(out)])
        if os.path.getsize(out) / 1e6 <= max_mb: return crf
    return None

def main(ep_id, skip):
    ed = episode_dir(ep_id); pd = ed / "project"; master = ed / "out" / "master.mp4"; (ed / "out").mkdir(exist_ok=True); rep = {"episode": ep_id}
    rep["check"] = check(pd); print("check:", rep["check"])
    if not skip:
        r = run(["npx", "--yes", HF, "render", str(pd), "-o", str(master), "--fps", "30", "--quality", "delivery", "--crf", "14", "--quiet"], shell=(os.name == "nt"))
        if r.returncode or not master.exists(): sys.exit("render failed: " + r.stderr[-500:])
    rep["frames"] = frames(master, ed / "out" / "frames"); rep["flagged_frames"] = [f for f in rep["frames"] if f["flag"] != "OK"]
    rep["loop"] = loop_check(master); rep["loudness"] = loudness(master); rep["duration_s"] = round(ffprobe_duration(master), 2)
    rev = ed / "out" / "review.mp4"; rep["review_crf"] = review_encode(master, rev); rep["review_mb"] = round(os.path.getsize(rev) / 1e6, 2)
    write_json(ed / "out" / "report.json", rep)
    print(json.dumps({k: rep[k] for k in ("duration_s", "loop", "loudness", "flagged_frames", "review_crf", "review_mb")}, indent=1))
    print(f"LOOK at {ed/'out'/'frames_sheet.png'} before sending anything for review.")
if __name__ == "__main__": main(sys.argv[1], "--skip-render" in sys.argv)
