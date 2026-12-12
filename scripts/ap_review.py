"""ap_review.py <episode-id> [<episode-id> ...] : write WORK/review/index.html showing every title, description, tags, the video and the checks for the batch.
This page is what the human approves. One yes can cover the whole batch."""
import html, json, shutil, sys
from ap_common import *
def main(ids):
    rd = WORK / "review"; rd.mkdir(parents=True, exist_ok=True); cards = []
    for i in ids:
        ep = read_episode(i); ed = episode_dir(i); rep = json.loads((ed / "out" / "report.json").read_text()); yt = ed / "out" / "youtube.json"
        shutil.copy(ed / "out" / "review.mp4", rd / f"{i}.mp4"); shutil.copy(ed / "out" / "frames_sheet.png", rd / f"{i}_frames.png")
        facts = "".join(f"<li>{html.escape(f)}</li>" for f in ep.get("fact_check", []))
        cards.append(f"""<section><h2>{html.escape(ep['title'])}</h2><video src="{i}.mp4" controls loop style="height:520px"></video>
<p><b>Description</b><br>{html.escape(ep['description']).replace(chr(10),'<br>')}</p><p><b>Tags</b> {html.escape(', '.join(ep.get('tags', [])))}</p>
<p><b>Checks</b> {rep['duration_s']} s &middot; {rep['loudness']['lufs']} LUFS &middot; loop step {rep['loop']['loop_step']} (normal {rep['loop']['normal_step']}) &middot; flagged frames: {len(rep['flagged_frames'])}</p>
<details><summary>Fact-check</summary><ul>{facts}</ul></details><p><a href="{i}_frames.png">frame every 2 s</a> &middot; YouTube: {'private ' + json.loads(yt.read_text())['url'] if yt.exists() else 'not uploaded'}</p></section>""")
    (rd / "index.html").write_text("<meta charset=utf-8><body style='font-family:sans-serif;max-width:900px;margin:auto'><h1>Weekly batch: approve?</h1><p>Nothing is public. Say yes in chat to schedule the whole batch, or name the ones to change.</p>" + "".join(cards), encoding="utf-8"); print("review page:", rd / "index.html")
if __name__ == "__main__": main(sys.argv[1:])
