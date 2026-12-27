"""Synthetic sales in integer paise. The two solvers share only the input."""
import sqlite3
from .intent import Task
from contextlib import closing

SALES = (
    ("A1", "A", 1, 100000, 10000), ("A2", "A", 2, 90000, 20000),
    ("B1", "B", 1, 120000, 0), ("B2", "B", 2, 95000, 0),
    ("C1", "C", 1, 80000, 0), ("C2", "C", 2, 50000, 20000),
)


def validate(rows):
    ids, weeks = set(), {}
    for key, store, week, gross, refund in rows:
        if not key or key in ids or not store or week not in (1, 2):
            raise ValueError("Invalid sales row")
        if any(type(n) is not int or n < 0 for n in (gross, refund)):
            raise ValueError("Expected nonnegative integer amounts")
        ids.add(key)
        weeks.setdefault(store, set()).add(week)
    if not weeks or any(w != {1, 2} for w in weeks.values()):
        raise ValueError("Need both weeks for every store")


def analyze(rows, ignore_refunds=False, task=Task()):
    totals = {}
    for _, store, week, gross, refund in rows:
        pair = totals.setdefault(store, [0, 0])
        paid_back = 0 if ignore_refunds else refund
        pair[week-1] += paid_back if task.refund_metric else gross-paid_back
    return summarize(rows, totals, task)


def summarize(rows, totals, task):
    if task.week:
        values = {name: pair[task.week-1] for name, pair in totals.items()}
    else:
        values = {name: (a-b if task.kind == "decline" else b-a)
                  for name, (a,b) in totals.items()}
    if task.kind in ("total", "refund_total"):
        winner, amount = "ALL", sum(values.values())
    else:
        winner = min(values, key=lambda name: (-values[name], name))
        amount = values[winner]
        if not task.week and amount <= 0:
            winner, amount = ("NO_DECLINE" if task.kind == "decline" else "NO_GROWTH"), 0
    return {"store": winner, task.field: amount, "totals": totals, "ids": sorted(r[0] for r in rows)}


def audit(rows, task=Task()):
    """Only typed task parameters reach SQL. The question never does."""
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE sales(id, store, week, gross, refund)")
        db.executemany("INSERT INTO sales VALUES(?,?,?,?,?)", rows)
        db.execute("""CREATE TEMP TABLE totals AS
            WITH amounts AS (
                SELECT store, week, CASE WHEN ? THEN refund ELSE gross-refund END AS value
                FROM sales
            )
            SELECT store,
              SUM(CASE WHEN week=1 THEN value ELSE 0 END) AS first,
              SUM(CASE WHEN week=2 THEN value ELSE 0 END) AS second
            FROM amounts GROUP BY store""", (task.refund_metric,))
        if task.kind in ("total", "refund_total"):
            winner, amount = db.execute("""
                SELECT 'ALL', SUM(CASE WHEN ?=1 THEN first ELSE second END) FROM totals
            """, (task.week,)).fetchone()
        else:
            winner, amount = db.execute("""
                SELECT store, CASE WHEN ?=1 THEN first WHEN ?=2 THEN second
                  WHEN ?='growth' THEN second-first ELSE first-second END AS value
                FROM totals ORDER BY value DESC, store LIMIT 1
            """, (task.week, task.week, task.kind)).fetchone()
            if task.week == 0 and amount <= 0:
                winner, amount = "NO_" + task.kind.upper(), 0
        return {"store": winner, task.field: amount,
                "totals": {k: [x,y] for k,x,y in db.execute("SELECT * FROM totals")},
                "ids": [r[0] for r in db.execute("SELECT id FROM sales ORDER BY id")]}
