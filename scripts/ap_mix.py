"""ap_mix.py <episode-id> : voice + earshot sound effects + ambience + music loop -> audio/mix.m4a at -14 LUFS (stereo), true peak under -1.5 dB.
Sounds come from earshot (https://github.com/Leonxlnx/earshot, installed from GitHub, not PyPI). Effect starts at cue - peak time so the loudest moment lands on the cue.
episode.json: "sfx": [["thump_door", 0.1, 0], ...] (name, seconds, gain dB), "ambience": "amb_room"|"amb_city"|null, "music": true."""
import json, subprocess, sys
import numpy as np, soundfile as sf
from scipy.ndimage import uniform_filter1d
from ap_common import *
SR = 48000
BANK_SPEC = {"sounds": [
 {"name": "whoosh_fast", "sound": "whoosh/fast"}, {"name": "whoosh_sweep", "sound": "whoosh/sweep"}, {"name": "tick_key", "sound": "tick/key"},
 {"name": "thump_door", "sound": "thump/door"}, {"name": "click_cursor", "sound": "click/cursor"}, {"name": "rise_breath", "sound": "rise/breath"},
 {"name": "glitch_short", "sound": "glitch/short"}, {"name": "amb_room", "sound": "room_tone/quiet", "dur": 32, "loop": True},
 {"name": "amb_city", "sound": "city/distant", "dur": 32, "loop": True}, {"name": "music_warm", "sound": "bed/warm", "dur": 32, "loop": True}]}

def bank():
    b = WORK / "sfx" / "bank"
    if not (b / "manifest.json").exists():
        b.mkdir(parents=True, exist_ok=True); write_json(WORK / "sfx" / "spec.json", BANK_SPEC)
        r = run(["earshot", "make", "--spec", str(WORK / "sfx" / "spec.json"), "-o", str(b)]); print(r.stdout[-600:])
        if r.returncode: sys.exit("earshot make failed: " + r.stderr[-400:] + "\nInstall: pip install \"earshot @ git+https://github.com/Leonxlnx/earshot\"")
    return b
def load(p, stereo=False):
    x, sr = sf.read(p, always_2d=True)
    x = (x[:, :2] if x.shape[1] >= 2 else np.repeat(x, 2, axis=1)) if stereo else x.mean(axis=1)
    if sr != SR:
        import soxr; x = soxr.resample(x, sr, SR)
    return x.astype(np.float32)
def loud(wav, af):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav), "-af", af + ",ebur128=peak=true", "-f", "null", "-"]).stderr
    return float([l for l in r.splitlines() if "I:" in l and "LUFS" in l][-1].split("I:")[1].split("LUFS")[0])

def main(ep_id):
    ep = read_episode(ep_id); ed = episode_dir(ep_id); b = bank(); g = lambda d: 10 ** (d / 20)
    run(["ffmpeg", "-y", "-v", "error", "-i", str(ed / "audio" / "voice.mp3"), "-ar", str(SR), "-ac", "1", str(ed / "audio" / "voice.wav")])
    voice = load(ed / "audio" / "voice.wav"); dur = round(ffprobe_duration(ed / "audio" / "voice.mp3"), 2); n = int(dur * SR)
    voice = np.pad(voice, (0, max(0, n - len(voice))))[:n]; voice = voice / (np.max(np.abs(voice)) + 1e-9) * 0.7
    env = uniform_filter1d(np.sqrt(uniform_filter1d(voice ** 2, int(0.05 * SR))), int(0.25 * SR)); duck = (1.0 - 0.55 * np.clip(env / 0.15, 0, 1))[:, None]
    out = np.zeros((n, 2), np.float32)
    def bed(name):
        w = load(b / f"{name}.wav", True); return np.tile(w, (int(np.ceil(n / len(w)) + 1), 1))[:n]
    if ep.get("ambience"): out += bed(ep["ambience"]) * duck * g(-6) * 0.5
    if ep.get("music", True): out += bed("music_warm") * duck * g(-5) * 0.45
    sfx = np.zeros((n, 2), np.float32); cache = {}
    for i, (name, t, gain) in enumerate(ep.get("sfx", [])):
        if name not in cache:
            w = load(b / f"{name}.wav"); cache[name] = (w / (np.max(np.abs(w)) + 1e-9), int(np.argmax(np.abs(w))) / SR)
        w, pk = cache[name]; lead = 0.0 if name.startswith(("whoosh", "rise")) else 0.04
        s0 = int(round((t - pk + lead) * SR))
        if s0 < 0: w = w[-s0:]; s0 = 0
        e0 = min(n, s0 + len(w)); pan = (-0.3, 0.3, 0.0, 0.2, -0.2)[i % 5]; ang = (pan + 1) * np.pi / 4
        sfx[s0:e0, 0] += w[:e0 - s0] * g(gain) * np.cos(ang) * 1.414; sfx[s0:e0, 1] += w[:e0 - s0] * g(gain) * np.sin(ang) * 1.414
    out += sfx * 0.7 * g(-9) + voice[:, None]
    out *= np.minimum(1, np.minimum(np.arange(n) / SR / 0.05, (n - np.arange(n)) / SR / 0.05))[:, None]
    wav = ed / "audio" / "premix.wav"; sf.write(wav, out, SR)
    lim = lambda gdb: f"volume={gdb:.2f}dB,alimiter=limit=0.68:attack=5:release=60:level=disabled"   # stereo loudness, limiter keeps true peak safe after AAC
    gdb = -14.0 - loud(wav, "anull")
    for _ in range(4):
        li = loud(wav, lim(gdb))
        if abs(li + 14) < 0.15: break
        gdb += -14 - li
    m4a = ed / "audio" / "mix.m4a"; run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-af", lim(gdb), "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(m4a)])
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(m4a), "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    print("mixed:", [l.strip() for l in r.splitlines() if ("I:" in l and "LUFS" in l)][-1], "|", [l.strip() for l in r.splitlines() if "Peak:" in l][-1])
if __name__ == "__main__": main(sys.argv[1])
