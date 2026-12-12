"""setup.py [--keys] : check tools, fetch three.js into the template, create the work folder. --keys asks (hidden input) for the ElevenLabs key and writes WORK/.env.
Free installs and model downloads are expected; nothing here spends money."""
import getpass, os, shutil, subprocess, sys
from ap_common import *
def have(c): return shutil.which(c) is not None
def main():
    print("work folder:", WORK); WORK.mkdir(parents=True, exist_ok=True)
    for c in ("node", "npm", "ffmpeg", "ffprobe"): print(f"  {c:8}", "ok" if have(c) else "MISSING (install it)")
    miss = []
    for m in ("numpy", "scipy", "soundfile", "soxr", "PIL", "requests"):
        try: __import__(m)
        except ImportError: miss.append({"PIL": "pillow"}.get(m, m))
    if miss: print("pip install", " ".join(miss)); subprocess.run([sys.executable, "-m", "pip", "install", "-q", *miss])
    print("  earshot  ", "ok" if have("earshot") else 'MISSING: pip install "earshot[listen] @ git+https://github.com/Leonxlnx/earshot"  (GitHub package, not the PyPI one)')
    t = SKILL / "template" / "lib" / "three"
    if not (t / "three.module.js").exists():
        tmp = WORK / "_three"; tmp.mkdir(exist_ok=True); subprocess.run("npm i three --no-audit --no-fund --prefix .", cwd=str(tmp), shell=True, check=True)
        nm = tmp / "node_modules" / "three"; t.mkdir(parents=True, exist_ok=True)
        for f in ("three.module.js", "three.core.js"): shutil.copy(nm / "build" / f, t / f)
        for d in ("postprocessing", "shaders", "geometries", "environments", "math"):
            if (nm / "examples" / "jsm" / d).exists(): shutil.copytree(nm / "examples" / "jsm" / d, t / "addons" / d, dirs_exist_ok=True)
        print("  three.js  fetched")
    else: print("  three.js  ok")
    if "--keys" in sys.argv:
        k = getpass.getpass("ElevenLabs API key (input hidden, stored only in WORK/.env): ").strip()
        if k: (WORK / ".env").write_text(f"ELEVENLABS_API_KEY={k}\n"); print("saved to", WORK / ".env", "(keep it out of git)")
    print("YouTube: save an OAuth Desktop client as", WORK / "client_secret.json", "then run: python scripts/ap_upload.py --auth")
if __name__ == "__main__": main()
