"""Synthetic sales in integer paise. The two solvers share only the input."""
import sqlite3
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


def analyze(rows, ignore_refunds=False):
    totals = {}
    for _, store, week, gross, refund in rows:
        pair = totals.setdefault(store, [0, 0])
        pair[week - 1] += gross - (0 if ignore_refunds else refund)
    drop, winner = min((b - a, store) for store, (a, b) in totals.items())
    return dict(store=winner if drop < 0 else "NO_DECLINE",
                drop=max(-drop, 0), totals=totals, ids=sorted(r[0] for r in rows))


def audit(rows):
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE sales(id, store, week, gross, refund)")
        db.executemany("INSERT INTO sales VALUES(?,?,?,?,?)", rows)
        records = db.execute("""
            SELECT store,
              SUM(CASE WHEN week=1 THEN gross-refund ELSE 0 END) AS first,
              SUM(CASE WHEN week=2 THEN gross-refund ELSE 0 END) AS second
            FROM sales GROUP BY store ORDER BY first-second DESC, store
        """).fetchall()
        winner, a, b = records[0]
        return dict(store=winner if a > b else "NO_DECLINE", drop=max(0, a-b),
                    totals={k: [x, y] for k, x, y in records},
                    ids=[r[0] for r in db.execute("SELECT id FROM sales ORDER BY id")])
