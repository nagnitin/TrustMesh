"""Bounded work plans. Operators consume original rows, never the auditor's answer."""
from dataclasses import dataclass
from .intent import Task
from .sales import summarize


@dataclass(frozen=True)
class Plan:
    source: str
    operation: str
    checks: tuple[str, ...]
    reason: str

    def execute(self, rows, task, omit_refunds=False):
        if self.operation != reduction(task):
            raise ValueError("Plan does not match requested reduction")
        totals = {}
        if self.source == "split-ledgers":
            # Different recovery path: aggregate the two books independently.
            books = {}
            for _, store, week, gross, refund in rows:
                book = books.setdefault((store, week), [0, 0])
                book[0] += gross
                book[1] += 0 if omit_refunds else refund
            for (store, week), (gross, refund) in books.items():
                totals.setdefault(store, [0, 0])[week-1] = refund if task.refund_metric else gross-refund
        else:
            for _, store, week, gross, refund in rows:
                refund = 0 if omit_refunds else refund
                if self.source == "refund-ledger":
                    value = refund
                elif self.source == "net-ledger":
                    value = gross-refund
                elif self.source == "gross-ledger":
                    value = gross
                else:
                    raise ValueError("Unknown calculation tool")
                totals.setdefault(store, [0, 0])[week-1] += value
        return summarize(rows, totals, task)


def reduction(task: Task):
    if not task.week:
        return "compare weekly " + task.kind
    action = "sum all stores" if task.kind in ("total", "refund_total") else "rank stores"
    return f"{action} for week {task.week}"


def build(task, rows, previous_errors=()):
    checks = ["SQL recomputation", "row coverage"]
    if previous_errors:
        source = "split-ledgers"
        reason = "Prior mismatch in " + ", ".join(previous_errors) + ". Rebuild gross and refund books separately."
        checks.append("weekly reconciliation")
    elif task.refund_metric:
        source, reason = "refund-ledger", "Only refunds contribute to this metric."
    elif any(row[4] for row in rows):
        source, reason = "net-ledger", "Refunds change net revenue."
    else:
        source, reason = "gross-ledger", "No refunds in the input. Gross equals net."
    return Plan(source, reduction(task), tuple(checks), reason)
