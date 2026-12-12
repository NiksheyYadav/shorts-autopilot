"""Shared helpers for the shorts-autopilot scripts. No secrets live in code: keys come from a local .env (never committed)."""
import json, os, subprocess, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent          # the skill folder
WORK = Path(os.environ.get("AP_WORK", Path.cwd() / "autopilot-work")).resolve()   # where episodes, renders and .env live

def load_env():
    """Read KEY=VALUE lines from WORK/.env into os.environ (does not override real environment variables)."""
    f = WORK / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1); os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

def episode_dir(ep_id): return WORK / "episodes" / ep_id
def read_episode(ep_id):
    f = episode_dir(ep_id) / "episode.json"
    if not f.exists(): sys.exit(f"missing {f}")
    return json.loads(f.read_text(encoding="utf-8"))
def write_json(p, obj): Path(p).parent.mkdir(parents=True, exist_ok=True); Path(p).write_text(json.dumps(obj, indent=1, ensure_ascii=False), encoding="utf-8")
def run(cmd, **kw):
    shell = kw.pop("shell", os.name == "nt" and isinstance(cmd, str))
    return subprocess.run(cmd, capture_output=True, text=True, shell=shell, **kw)
def ffprobe_duration(p):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).stdout)
