"""ap_voice.py <episode-id> [--voice-file FILE] [--mock]
Voices episode.json "lines" in the configured ElevenLabs voice and writes audio/voice.mp3, words.json, lines.json.
Spends ElevenLabs characters from the user's own plan. Key: ELEVENLABS_API_KEY in WORK/.env (run setup.py --keys).
Without a key, voice the text with the ElevenLabs connector in Claude Code, save the mp3, and pass --voice-file (timings then come from faster-whisper).
--mock writes silence with evenly spaced fake timings, for dry-running the pipeline without spending anything."""
import argparse, base64, json, os, re, sys
from ap_common import *

def words_from_alignment(al):
    chars, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    words, cur, s0, e0 = [], "", None, None
    for c, a, b in zip(chars, st, en):
        if c.isspace():
            if cur: words.append({"w": cur, "s": round(s0, 3), "e": round(e0, 3)}); cur = ""
            continue
        if not cur: s0 = a
        cur += c; e0 = b
    if cur: words.append({"w": cur, "s": round(s0, 3), "e": round(e0, 3)})
    return words

def lines_from_words(lines, words):
    """Map each script line to (start, end) using the running word count of each line."""
    out, i = [], 0
    for ln in lines:
        n = len(ln.split()); seg = words[i:i + n]; i += n
        out.append({"line": ln, "start": seg[0]["s"] if seg else 0, "end": seg[-1]["e"] if seg else 0})
    return out

def whisper_words(path):
    from faster_whisper import WhisperModel
    m = WhisperModel("base.en", device="cpu", compute_type="int8")
    segs, _ = m.transcribe(str(path), word_timestamps=True, language="en")
    return [{"w": w.word.strip(), "s": round(float(w.start), 3), "e": round(float(w.end), 3)} for s in segs for w in s.words]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("episode"); ap.add_argument("--voice-file"); ap.add_argument("--mock", action="store_true")
    a = ap.parse_args(); load_env()
    ep = read_episode(a.episode); d = episode_dir(a.episode); (d / "audio").mkdir(exist_ok=True)
    text = " ".join(ep["lines"]); out = d / "audio" / "voice.mp3"
    if a.mock:
        secs = max(8, len(text.split()) / 2.7)
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(secs), "-q:a", "9", str(out)])
        words = [{"w": w, "s": round(i * secs / len(text.split()), 3), "e": round((i + .8) * secs / len(text.split()), 3)} for i, w in enumerate(text.split())]
    elif a.voice_file:
        import shutil; shutil.copy(a.voice_file, out); words = whisper_words(out)
    else:
        key = os.environ.get("ELEVENLABS_API_KEY")
        if not key: sys.exit("No ELEVENLABS_API_KEY. Run setup.py --keys, or voice the text with the ElevenLabs connector and pass --voice-file.")
        import requests
        v = ep["voice"]
        r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{v['voice_id']}/with-timestamps", headers={"xi-api-key": key},
                          json={"text": text, "model_id": v.get("model", "eleven_v4")}, timeout=180)
        if r.status_code != 200: sys.exit(f"ElevenLabs error {r.status_code}: {r.text[:300]}")
        j = r.json(); out.write_bytes(base64.b64decode(j["audio_base64"])); words = words_from_alignment(j.get("normalized_alignment") or j["alignment"])
    speed = ep.get("voice", {}).get("tempo", 1.0)
    if speed != 1.0:   # optional tempo change to fit the 20-30 s window; timings scale with it
        tmp = out.with_suffix(".t.mp3"); run(["ffmpeg", "-y", "-v", "error", "-i", str(out), "-filter:a", f"atempo={speed}", str(tmp)]); tmp.replace(out)
        for w in words: w["s"] = round(w["s"] / speed, 3); w["e"] = round(w["e"] / speed, 3)
    write_json(d / "audio" / "words.json", words); write_json(d / "audio" / "lines.json", lines_from_words(ep["lines"], words))
    dur = ffprobe_duration(out); print(f"voiced {a.episode}: {len(text)} characters, {dur:.2f} s, {len(words)} words -> {out}")
    if not 18 <= dur <= 31: print("WARNING: outside the 20-30 s target; trim the script or set voice.tempo (e.g. 1.04).")
if __name__ == "__main__": main()
