"""Local CSV analysis. File contents and user text are never SQL identifiers."""
import csv
import io
import re
import sqlite3
import threading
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


def analyze(names, rows, question, model=None, cancelled=lambda: False):
    op, metric, group, condition, inference, descending = plan(names, question, model)
    if cancelled():
        raise InterruptedError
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
    if cancelled():
        raise InterruptedError
    if result != verify(rows, op, scale, metric, group, condition):
        raise ValueError("Independent verification failed. Answer withheld.")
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


class CSVJob:
    def __init__(self, payload, question, model):
        self.cancel = threading.Event()
        self.result = None
        threading.Thread(target=self.compute, args=(payload, question, model), daemon=True).start()

    def compute(self, payload, question, model):
        try:
            names, rows = read_csv(payload)
            result = (preview(names, rows) if question is None else
                      analyze(names, rows, question, model, self.cancel.is_set))
        except ValueError as e:
            result = {"error": str(e)}
        except Exception:
            result = {"error": "Unable to verify. Try again with the model switched off."}
        if not self.cancel.is_set():
            self.result = result
