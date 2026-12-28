"""Optional loopback-only inference. The model returns allowlisted labels."""
import atexit
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import time
from http.client import HTTPConnection

from .intent import Task, Clarify, interpret

ROOT = Path(__file__).resolve().parents[1] / ".local-model"
NAME = "Qwen2.5 1.5B Instruct"
TASKS = {"decline": Task(), "growth": Task("growth")}
for kind in ("leader", "refunds", "total", "refund_total"):
    for week in (1, 2):
        TASKS[f"{kind}_{week}"] = Task(kind, week)


class LocalModel:
    def __init__(self):
        exe = ROOT / "bin" / "llama-server.exe"
        model = ROOT / "qwen.gguf"
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.child = subprocess.Popen([
            str(exe), "-m", str(model), "--host", "127.0.0.1", "--port", str(self.port),
            "-c", "2048", "-np", "1", "-t", str(min(6, os.cpu_count() or 2)),
            "--no-webui", "--no-warmup"], stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        atexit.register(self.close)
        for _ in range(240):
            if self.child.poll() is not None:
                raise RuntimeError("Local inference failed to start")
            try:
                if self.request("/health", timeout=1).get("status") == "ok":
                    return
            except (OSError, ValueError):
                pass
            time.sleep(.15)
        self.close()
        raise RuntimeError("Model startup timed out")

    def close(self):
        if self.child.poll() is None:
            self.child.terminate()
            self.child.wait(timeout=5)

    def request(self, path, body=None, timeout=35):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            conn.request("POST" if body else "GET", path, json.dumps(body) if body else None,
                         {"Content-Type": "application/json"})
            res = conn.getresponse()
            if res.status != 200:
                raise ValueError("Inference unavailable")
            return json.loads(res.read())
        finally:
            conn.close()

    def choose(self, system, message, labels):
        prompt = ("<|im_start|>system\n" + system + "<|im_end|>\n<|im_start|>user\n" +
                  message + "<|im_end|>\n<|im_start|>assistant\n")
        grammar = "root ::= " + " | ".join(json.dumps(k) for k in labels)
        result = self.request("/completion", dict(prompt=prompt, grammar=grammar,
                              n_predict=16, temperature=0, seed=42, cache_prompt=True))
        label = result["content"].strip()
        if label not in labels:
            raise ValueError("Unknown model choice")
        return label


def startup():
    if not (ROOT / "qwen.gguf").is_file():
        return None
    try:
        return LocalModel()
    except (OSError, RuntimeError, ValueError) as error:
        print("Model unavailable. Basic analysis still works.", type(error).__name__)
        return None


def decide(model, question, rows, cancelled=lambda: False):
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 180:
        raise Clarify("Ask one short sales question.")
    if any(c in question for c in "<>%") or any(c.isdigit() and c not in "12" for c in question):
        raise Clarify("Use week 1 or 2 and ask for a rupee amount.")
    try:
        known = interpret(question)
    except Clarify as error:
        if "unsupported" in str(error) or "single metric" in str(error):
            raise
        known = None
    text = question.casefold()
    periods = set()
    for w, word, ordinal in [(1,"one","first"), (2,"two","second")]:
        if re.search(rf"\b(?:(?:week|wk|w)\s*(?:{w}|{word})|{ordinal} week)\b", text):
            periods.add(w)
    if not re.search(r"sale|revenue|refund|paid back|takings|receipts|sold|sell|store|shop|outlet|turnover|branch|reimburse", text):
        raise Clarify("Ask about store sales or refunds.")
    if len(periods) == 1:
        week = next(iter(periods))
        is_refund = bool(re.search("refund|paid back|reimburse", text)) and not re.search("after refunds|net of refunds", text)
        choices = {k:t for k,t in TASKS.items() if t.week == week and t.refund_metric == is_refund}
    else:
        if re.search(r"refund|reimburse", text) and not re.search("after refunds|net of refunds", text):
            raise Clarify("Choose one week for refunds.")
        if not re.search("chang|grew|better|worse|improv|gain|most ground|growth|increas|rose|r[i]s|up|drop|fell|fall|declin|lost|loss|shrank|slide|dip|down|decreas|hit|jump|slump|slip", text):
            raise Clarify("Choose week 1 or week 2, or ask for a change.")
        choices = {k:t for k,t in TASKS.items() if not t.week}
    start = time.monotonic()
    hints = {"decline":"loss, sales fell, biggest drop or hardest hit",
             "growth":"gain, sales rose or improved", "leader":"one top store",
             "refunds":"one top store", "total":"sum across all shops",
             "refund_total":"sum across all shops"}
    codes = {("top_store" if t.kind in ("leader","refunds") else "combined_sum" if t.week else k):k
             for k,t in choices.items()}
    menu = "\n".join(f"{code}: {hints[choices[k].kind]}" for code,k in codes.items())
    calls = []
    def infer(role, instruction, request, labels):
        began = time.monotonic()
        label = model.choose(instruction, request, labels)
        calls.append(dict(role=role, output=label, elapsed_ms=round((time.monotonic()-began)*1000)))
        return label

    code = infer("Atlas", "You are Atlas. Map one retail question to its exact operation code. "
                       "Pick the closest operation. Use clarify only for unsupported requests.\n" + menu,
                       question, [*codes, "clarify"])
    key = codes.get(code)
    task = choices.get(key)
    ambiguous_total = (task and task.kind in ("total", "refund_total") and
                       re.search(r"\b(who|which|winner|champion)\b", text))
    if not task or ambiguous_total or (known and known != task):
        raise Clarify("Atlas needs a clearer question. Try ‘Which store led sales in week 2?’")
    if cancelled():
        raise InterruptedError
    count = sum(r[4] > 0 for r in rows)
    method = infer("Analyst", "Pick the computation tool for the user's request. "
                          "direct = regular sales and refund questions. split = requests for auditing, checking or reconciliation. "
                          "Examples: Who sold most? direct. Audit our sales. split. Show totals. direct. "
                          f"Current dataset has {count} refunds in {len(rows)} transactions.",
                          question, ["direct","split"])
    if method not in ("direct","split"):
        raise ValueError("Invalid tool")
    return dict(model=NAME, task=key, method=method, calls=calls,
                elapsed_ms=round(1000*(time.monotonic()-start)))
