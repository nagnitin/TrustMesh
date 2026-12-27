"""Export the experiment as a self-contained recording with compact traces."""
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
    lab = read("console.html").split('<section id="faultLab" hidden>')[1].split('<section id="desk">')[0]
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TrustMesh · Recorded stress test</title>
<style>{read('mesh.css')}{read('outages.css')}</style>
<header><div class="bar"><div class="brand">TrustMesh</div>
<small>OFFLINE REPLAY · RECORDED RESULTS · COMPACT TRACES</small></div></header>
<main><div hidden><button id="stress"></button><div id="desk"></div><div id="live"></div>
<div id="bench"></div><div id="lab"></div></div><section id="faultLab">{lab}</main>
<script>const $=id=>document.getElementById(id);
window.newTests={read("evidence/holdout.json")};
window.recordedCases={json.dumps(cases, separators=(',', ':'))};
window.recordedGrid={json.dumps(grid, separators=(',', ':'))};
{read('outages.js')}</script></html>"""


if __name__ == "__main__":
    Path("results").mkdir(exist_ok=True)
    Path("results/TrustMesh.html").write_text(export(), encoding="utf-8")
