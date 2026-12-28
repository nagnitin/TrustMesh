"""Export the experiment as a self-contained recording with compact traces."""
from base64 import b64encode
import json
from pathlib import Path
from .outages import compare_routes, sweep


def compact(run):
    events = [{k: e[k] for k in ("kind", "actor", "amount", "attempt", "mismatches", "diagnosis")
               if k in e} for e in run["events"] if "amount" in e or "mismatches" in e]
    decisions = [dict(feed=d["feed"], avoid_feed=d["avoid_feed"],
                      selected={"winner": {"name": d["selected"]["winner"]["name"]}})
                 for d in run["decisions"]]
    return dict(events=events, decisions=decisions, output=run["output"], state=run["state"])


def export():
    grid = sweep()
    cases = {}
    for group in grid.values():
        for row in group["rows"]:
            layout, fault = row["layout"], row["fault"]
            runs = compare_routes(layout, fault, traces=True)
            cases[layout+fault] = {k: compact(run) for k, run in runs.items()}
    def read(name):
        return Path(name).read_text(encoding="utf-8")
    def inline(path, mime):
        return "data:" + mime + ";base64," + b64encode(Path(path).read_bytes()).decode("ascii")
    style = read("glass.css").replace("/manrope.woff2", inline("assets/manrope.woff2", "font/woff2"))
    license_text = "\n".join(row.rstrip() for row in read("assets/Manrope-LICENSE.txt").splitlines())
    lab = read("console.html").split('<section id="faultLab" hidden>')[1].split('<section id="desk">')[0]
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TrustMesh · Recorded stress test</title>
<style>{read('mesh.css')}{read('outages.css')}{read('foundation.css')}{style}
.gd-app .gd-top{{display:flex;justify-content:space-between;padding:12px 20px}}
</style>
<body class="gd-app" data-theme="light">
<img class="gd-background" src="{inline('assets/studio.jpg','image/jpeg')}" alt="">
<div class="gd-surround">
<header class="gd-top"><strong>TrustMesh · Offline replay</strong>
<button id="mode" class="gd-icon-button" aria-label="Switch theme">◐</button></header>
<div class="gd-stage-wrap"><main class="gd-stage"><div id="workspace"><div hidden><button id="stress"></button><div id="desk"></div><div id="live"></div>
<div id="bench"></div><div id="lab"></div></div><section id="faultLab">{lab}</div></main></div>
<footer><span>Recorded results · Compact traces</span>
<a href="https://unsplash.com/photos/e0oJLc5FYsg" rel="noreferrer">Photo by GoodLifeConstruction ↗</a></footer></div>
<!-- {license_text.replace('--','—')} -->
<script>const $=id=>document.getElementById(id);
$('mode').onclick=()=>document.body.dataset.theme=document.body.dataset.theme==='light'?'dark':'light';
window.newTests={read("evidence/holdout.json")};
window.recordedCases={json.dumps(cases, separators=(',', ':'))};
window.recordedGrid={json.dumps(grid, separators=(',', ':'))};
{read('outages.js')}</script></body></html>"""


if __name__ == "__main__":
    Path("results").mkdir(exist_ok=True)
    Path("results/TrustMesh.html").write_text(export(), encoding="utf-8")
