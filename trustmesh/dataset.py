"""Local CSV analysis. File contents and user text are never SQL identifiers."""
import csv
import io
import re
import sqlite3
import threading
from dataclasses import dataclass, replace
from hashlib import sha256
from secrets import token_hex

from .agents import Planner
from .circles import fixture, SKILL
from .plan import Plan
from .runtime import Run, TERMINAL, encode
import time
from collections import defaultdict
from decimal import Decimal

LIMIT = 5 * 1024 * 1024
MISSING = {"", "na", "n/a", "null", "nan"}
OPS = {
    "average": r"average|avg|mean",
    "sum": r"sum|total|combined|altogether",
    "minimum": r"minimum|min|lowest|smallest|least|cheapest",
    "maximum": r"maximum|max|highest|largest|most|biggest",
    "count": r"count|how many|number of",
}
NUMBER = re.compile(r"[+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|[+-]?\.\d+")


def words(text):
    return " ".join(re.findall(r"[^\W_]+", text.casefold()))


def number(text):
    raw = re.sub(r"^[$€£₹]\s*", "", text)
    if len(raw) > 64 or not NUMBER.fullmatch(raw):
        return None
    return Decimal(raw.replace(",", ""))


def read_csv(payload):
    try:
        text = payload.decode("utf-8-sig")
    except UnicodeError:
        raise ValueError("Save your file as UTF-8 CSV and try again.") from None
    if "\0" in text or not text.strip():
        raise ValueError("Choose a non-empty CSV file.")
    try:
        dialect = csv.Sniffer().sniff(text.split("\n", 1)[0], delimiters=",;\t")
    except csv.Error:
        dialect = "excel"
    try:
        reader = csv.reader(io.StringIO(text, newline=""), dialect, strict=True)
        names = [x.strip() for x in next(reader)]
        if not 1 <= len(names) <= 100 or any(len(n) > 64 or not words(n) for n in names):
            raise ValueError("Use 1–100 named columns with headers up to 64 characters.")
        if len({words(n) for n in names}) != len(names):
            raise ValueError("Give each column a distinct name.")
        rows = []
        for row in reader:
            if not row:
                continue
            if len(row) != len(names):
                raise ValueError(f"Line {reader.line_num} needs {len(names)} fields. Check quotes and commas.")
            if len(rows) >= 50000 or (len(rows)+1)*len(names) > 1000000:
                raise ValueError("Limit the file to 50,000 rows and one million cells.")
            rows.append(tuple(v.strip() if v.strip().casefold() not in MISSING else "" for v in row))
    except (csv.Error, StopIteration):
        raise ValueError("Check the header, quotes and field lengths in your CSV.") from None
    if not rows:
        raise ValueError("Include at least one row below the header.")
    return names, rows


def preview(names, rows):
    numeric, categories = [], []
    for i, name in enumerate(names):
        sample = [r[i] for r in rows[:500] if r[i]]
        if sample and all(number(v) is not None for v in sample):
            numeric.append(name)
        elif sample and len(set(sample)) <= 50:
            categories.append(name)
    questions = ["How many rows are there?"]
    if numeric:
        metric = next((n for n in numeric if not re.search(r"\b(id|year|code)\b", words(n))), numeric[0])
        questions.insert(0, f"What is the average {metric}?")
        questions.append(f"What is the maximum {metric}?")
    if categories:
        group = categories[0]
        questions.insert(0, f"Average {metric} by {group}" if numeric else f"Count rows by {group}")
    return dict(columns=names, rows=len(rows), sample=[[v[:120] for v in r] for r in rows[:5]],
                questions=questions)


def plan(names, question, model):
    if not 1 <= len(question.strip()) <= 300:
        raise ValueError("Ask a question in 1–300 characters.")
    # Remove a single equality filter before resolving field names.
    query = question.strip().rstrip("?")
    condition = None
    match = re.search(r"\s+(?:where|for)\s+(.+?)\s*(?:=|\bis\b)\s*(.+)$", query, re.I)
    if match:
        key, value = match.groups()
        keys = [words(n) for n in names]
        if words(key) not in keys:
            raise ValueError("Use a column name after ‘where’.")
        condition = (keys.index(words(key)), value.strip().strip("\"'"))
        query = query[:match.start()]
    q = words(query).replace("for each ", "by ")
    # Resolve longest matching headers before interpreting operation words (e.g. Total Cost).
    for i in sorted(range(len(names)), key=lambda i: -len(words(names[i]))):
        q = re.sub(r"(?<!@)\b"+re.escape(words(names[i]))+r"\b(?!@)", f"@{i}@", q)
    # Allow a field name without its unit only when no other header can match.
    aliases = [re.sub(r" (?:g|kg|mm|cm|km|usd|eur|inr|gbp|lbs|ml|ms)$", "", words(n)) for n in names]
    for i, alias in enumerate(aliases):
        if aliases.count(alias) == 1 and alias != words(names[i]):
            q = re.sub(r"(?<!@)\b"+re.escape(alias)+r"\b(?!@)", f"@{i}@", q)
    rank = re.fullmatch(r"which @(\d+)@ (?:has|had|shows) (?:the )?(highest|largest|lowest|smallest|most|least) (.+)", q)
    descending = None
    if rank:
        direction, measure = rank[2], rank[3]
        descending = direction in ("highest", "largest", "most")
        if not re.match(r"(total|average|mean|sum|count|number of) ", measure):
            measure = direction+" "+measure
        q = measure+" by @"+rank[1]+"@"
    if re.search(r"\b(where|for|in|during|since|before|after|except|exclude|excluding|between|over|under|above|below|greater|less|than|only|with|median|distinct|unique|percent|forecast|predict|trend|ratio|change|difference|top|and|or|versus|vs)\b", q) or re.search(r"[<>=%]", query):
        raise ValueError("Ask for one calculation. To filter, add ‘where Column = value’ at the end.")
    group = None
    by = re.search(r"\b(?:by|per|each|across)\s+@(\d+)@", q)
    if by:
        group = int(by[1])
        q = q[:by.start()] + q[by.end():]
    elif re.search(r"\b(by|per|each|across|which|who)\b", q):
        raise ValueError("For a breakdown, try ‘Sum Amount by Region’ using your headers.")
    fields = re.findall(r"@(\d+)@", q)
    ops = [k for k, pattern in OPS.items() if re.search(r"\b(?:"+pattern+r")\b", q)]
    if len(ops) > 1 and "sum" in ops and "total" in q and "count" in ops:
        ops.remove("sum")
    metric = int(fields[0]) if len(fields) == 1 else None
    if len(fields) > 1 or len(ops) > 1 or (metric is None and ops != ["count"]):
        raise ValueError("Name one column exactly and one calculation, or ask ‘How many rows?’")
    if re.search(r"\b\d+\b", re.sub(r"@\d+@", "", q)):
        raise ValueError("Use ‘where Column = value’ for a filter.")
    if not ops and (not model or not re.search(r"\b(typical|add|aggregate|peak|fewest|tally|high|low)\b", q)):
        raise ValueError("Choose a sum, average, minimum, maximum or count.")
    inference = None
    if model:
        start = time.monotonic()
        label = model.choose(
            "Classify a calculation request. Return the exact matching operation word. "
            "average = average, mean, typical. sum = add, combined total. "
            "minimum = smallest, lowest. maximum = largest, highest, peak. "
            "count = how many, tally. clarify = unsupported. "
            "Examples: Average price by city? average. Total cost? sum. How many rows? count.",
            re.sub(r"@\d+@", "value", q), [*OPS, "clarify"])
        inference = dict(choice=label, elapsed_ms=round((time.monotonic()-start)*1000))
        if not ops and label not in OPS:
            raise ValueError("Please specify sum, average, minimum, maximum or count.")
    op = ops[0] if ops else label
    if metric is None and re.sub(r"\b(how many|count|number of|total|rows?|records?|entries|observations|are|there|what|is|the|show|me|please|do|we|have)\b", "", q).strip():
        raise ValueError("For a row count, ask ‘How many rows?’ or name a column to count populated cells.")
    return op, metric, group, condition, inference, descending


def verify(rows, op, scale, metric, group, condition):
    # SQLite checks exact scaled integers. Compare both numerator and denominator for means.
    agg = {"sum":"SUM", "average":"SUM", "count":"COUNT", "minimum":"MIN", "maximum":"MAX"}[op]
    db = sqlite3.connect(":memory:")
    try:
        db.execute("PRAGMA temp_store=MEMORY")
        db.execute("CREATE TABLE data (g TEXT, raw TEXT, category TEXT)")
        db.executemany("INSERT INTO data VALUES (?, ?, ?)",
                       ((r[group] if group is not None else "",
                         r[metric] if metric is not None else "1",
                         r[condition[0]].casefold() if condition else "") for r in rows))
        db.create_function("scaled", 1, lambda raw: int(number(raw)*scale))
        expr = "1" if op == "count" else "scaled(raw)"
        sql = (f"SELECT g,{agg}({expr}),COUNT(*) FROM data "
               "WHERE category = ? AND raw <> '' GROUP BY g")
        return {g:(Decimal(v)/scale if op != "count" else Decimal(v), n)
                for g,v,n in db.execute(sql, (condition[1].casefold() if condition else "",))}
    finally:
        db.close()


def aggregate(rows, op, metric, group, condition):
    buckets = defaultdict(list)
    magnitude = Decimal(0)
    skipped = selected = 0
    precision = 0
    for row in rows:
        if condition and row[condition[0]].casefold() != condition[1].casefold():
            continue
        selected += 1
        if metric is not None and not row[metric]:
            skipped += 1
            continue
        value = Decimal(1) if op == "count" else number(row[metric])
        if value is None or value.as_tuple().exponent < -12 or abs(value) >= 10**18:
            raise ValueError("Use a numeric column with up to 12 decimal places, or count populated cells.")
        precision = max(precision, -value.as_tuple().exponent)
        key = row[group] if group is not None else ""
        buckets[key].append(value)
        magnitude += abs(value)
        if len(buckets) > 1000 or len(key) > 200:
            raise ValueError("Group by a shorter column with at most 1,000 categories.")
    if not buckets and (op != "count" or group is not None):
        raise ValueError("No populated values matched. Check the column and filter.")
    scale = 10**precision
    if magnitude*scale >= 2**63:
        raise ValueError("Values are too large for exact verification. Reduce the scale or precision.")
    reduce = {"count": len, "average": sum, "sum": sum, "maximum": max, "minimum": min}[op]
    result = {k:(Decimal(reduce(v)),len(v)) for k,v in buckets.items()}
    return result, scale, selected, skipped


def present(names, task, inference, result, selected, skipped):
    op, metric, group = task.operation, task.metric, task.group
    condition, descending = task.condition, task.descending
    if not result:
        result[""] = (Decimal(0), 0)
    def display(v, n):
        if op == "average":
            v = (v/n).quantize(Decimal("0.000000000001"))
        return format(v.normalize(), "f")
    values = sorted(result.items(), key=lambda x: x[1][0]/(x[1][1] or 1) if op == "average" else x[1][0],
                    reverse=op != "minimum" if descending is None else descending)
    return dict(operation=op, column=names[metric] if metric is not None else "rows",
                group=names[group] if group is not None else None,
                filter=[names[condition[0]],condition[1]] if condition else None,
                matched=selected, skipped=skipped, inference=inference,
                results=[[k, display(v,n), n] for k,(v,n) in values])


@dataclass(frozen=True)
class CSVTask:
    operation: str
    metric: int | None
    group: int | None
    condition: tuple | None
    descending: bool | None

    @property
    def label(self):
        return self.operation + (" by group" if self.group is not None else "")


def csv_registry():
    reg = fixture()
    reg.analysis_skill = "csv-analysis"
    for name, profile in reg.profiles.items():
        if profile.skill == SKILL:
            reg.profiles[name] = replace(profile, skill=reg.analysis_skill, tools=("csv-decimal",))
    reg.receipts = {k:replace(v, skill=reg.analysis_skill) if v.skill == SKILL else v
                    for k,v in reg.receipts.items()}
    return reg


class CSVPlanner(Planner):
    def __init__(self, reg, task):
        self.reg, self.segment = reg, "csv:" + task.label
        self.social = self.adaptive = True
        self.feeds, self.avoid_feed = {}, None

    def eligible(self, reg, social, floor, blocked):
        decision = super().eligible(reg, social, floor, blocked)
        if floor > 1 and not decision["winner"]:
            # Repeated recoveries can promote every analyst to a direct partner.
            # Retain the owner exclusion even when no outer circle remains.
            decision = super().eligible(reg, social, 1, blocked)
            decision["fallback"] = "No outer circle left. Keep the owner exclusion."
        return decision

    def decompose(self, task, rows, errors=()):
        reason = ("Recompute from the original file with another owner." if errors else
                  "Choose a CSV analyst with verified work and an independent auditor.")
        self.plan = Plan("csv-decimal", task.label, ("SQLite aggregate", "group counts"), reason)
        return self.plan


def packet_values(values):
    # Keep the exact numerator and denominator, including for averages.
    return {key:[str(value.normalize()), n] for key,(value,n) in values.items()}


class CSVRun(Run):
    """The same signed assignment and receipt protocol, with CSV-specific tools."""
    def __init__(self, names, rows, question, model=None, scenario="normal", registry=None, retries=1):
        if scenario not in ("normal", "bad-work", "impersonation", "fake-reviews") or retries not in (0, 1):
            raise ValueError("Unsupported CSV scenario.")
        op, metric, group, condition, self.inference, descending = plan(names, question, model)
        self.task = CSVTask(op, metric, group, condition, descending)
        self.id, self.scenario = token_hex(12), scenario
        self.rows, self.names = rows, names
        self.digest = sha256(encode([names, rows])).hexdigest()
        self.reg = csv_registry()
        if registry is not None:
            # Stage receipts until the operator collects a completed run.
            self.reg.receipts = registry.receipts.copy()
            self.reg.reviews = registry.reviews.copy()
        self.planner = CSVPlanner(self.reg, self.task)
        self.plan = self.planner.decompose(self.task, rows)
        self.policy = "owner"
        self.begin(True, retries, ())

    def propose(self):
        t = self.task
        values, self.scale, self.selected, self.skipped = aggregate(
            self.rows, t.operation, t.metric, t.group, t.condition)
        if self.scenario == "bad-work" and self.attempt == 1:
            key = next(iter(values), "")
            value, n = values.get(key, (Decimal(0), 0))
            # Corrupt the signed worker submission only. Never change the source.
            values[key] = (value + (n if t.operation == "average" else 1), n)
            self.log("Inflated first aggregate", actor=self.worker, change=1, group=key,
                     submitted=str(values[key][0] / (n if t.operation == "average" else 1)))
        return {"values":packet_values(values)}, self.plan.source

    def summary(self, answer):
        return dict(groups=len(answer["values"]))

    def inspect(self, answer, tier):
        t = self.task
        truth = verify(self.rows, t.operation, self.scale, t.metric, t.group, t.condition)
        mismatch = packet_values(truth) != answer["values"]
        return (truth, ["aggregate or count"] if mismatch else [],
                "SQLite rejected the submitted groups or counts." if mismatch else
                "SQLite confirmed the aggregate and count for every group.")

    def audit_details(self, truth):
        return dict(verified_groups=len(truth))

    def response(self):
        if self.state not in TERMINAL:
            raise ValueError("CSV analysis is unfinished.")
        trace = self.trace()
        trace.pop("output")
        trace["scores"] = {n:self.reg.score(n) for n,p in self.reg.profiles.items()
                           if p.skill == self.reg.analysis_skill}
        if self.state != "ACCEPTED":
            return dict(network=trace, error="Independent verification failed. Answer withheld.")
        checked = {k:(Decimal(v),n) for k,(v,n) in self.output["values"].items()}
        return dict(network=trace, **present(self.names, self.task, self.inference, checked,
                                            self.selected, self.skipped))


def analyze(names, rows, question, model=None, cancelled=lambda: False):
    run = CSVRun(names, rows, question, model)
    while run.state not in TERMINAL:
        if cancelled():
            raise InterruptedError
        run.step()
    result = run.response()
    if "error" in result:
        raise ValueError(result["error"])
    return result


class CSVJob:
    def __init__(self, payload, question, model, scenario, registry):
        self.cancel, self.advance = threading.Event(), threading.Event()
        self.result = self.registry = None
        self.progress = "Reading the file" if question is None else "Atlas is interpreting the question"
        threading.Thread(target=self.compute, args=(payload, question, model, scenario, registry),
                         daemon=True).start()

    def stop(self):
        self.cancel.set()
        self.advance.set()

    def compute(self, payload, question, model, scenario, registry):
        try:
            names, rows = read_csv(payload)
            if question is None:
                result = preview(names, rows)
                self.registry = csv_registry()
            else:
                run = CSVRun(names, rows, question, model, scenario, registry)
                while run.state not in TERMINAL:
                    if self.cancel.is_set():
                        return
                    if run.state == "DISCOVER":
                        self.progress = ("Atlas is finding a replacement" if run.attempt else
                                         "Atlas is choosing a CSV analyst")
                    elif run.state == "WORK":
                        self.progress = f"{run.worker} is calculating from the file"
                    else:
                        self.progress = f"{run.auditor} is checking {run.worker} with SQLite"
                    self.advance.clear()
                    if not self.advance.wait(30):
                        raise ValueError("Run expired. Ask again to restart.")
                    if self.cancel.is_set():
                        return
                    run.step()
                result = run.response()
                self.registry = run.reg
        except ValueError as e:
            result = {"error": str(e)}
        except Exception:
            result = {"error": "Unable to verify. Try again with the model switched off."}
        if not self.cancel.is_set():
            self.result = result
