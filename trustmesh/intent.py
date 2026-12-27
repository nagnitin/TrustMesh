"""Offline English interpretation for the two-week store ledger."""
import re
from dataclasses import dataclass

LABELS = {
    "decline": "Largest net sales decline",
    "growth": "Largest net sales increase",
    "leader": "Highest net sales by store",
    "refunds": "Highest refunds by store",
    "total": "Total net sales across stores",
    "refund_total": "Total refunds across stores",
}


@dataclass(frozen=True)
class Task:
    kind: str = "decline"
    week: int = 0

    def __post_init__(self):
        weeks = (0,) if self.kind in ("decline", "growth") else (1, 2)
        if self.kind not in LABELS or self.week not in weeks:
            raise ValueError("Invalid task or week")

    @property
    def label(self):
        return LABELS[self.kind] + (f" · Week {self.week}" if self.week else " · Week 1 to 2")

    @property
    def refund_metric(self):
        return self.kind in ("refunds", "refund_total")

    @property
    def field(self):
        return "drop" if self.kind == "decline" else "amount"


class Clarify(ValueError):
    """No task should be dispatched until the user resolves this question."""


def interpret(question):
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 240:
        raise Clarify("Enter one sales question of up to 240 characters.")
    text = re.sub(r"[-,?.!]", " ", question.casefold()).strip()
    text = re.sub(r"\s+", " ", text)

    def has(pattern):
        return bool(re.search(r"\b(?:" + pattern + r")\b", text))

    if (has(r"email|send|post|delete|gross|profit\w*|margin|predict\w*|forecast\w*|future|next|month\w*|year\w*|"
            r"average|mean|median|percent\w*|rate|ratio|lowest|least|smallest|minimum|"
            r"not|except|excluding|ignore|before|without|per|each|every|only|bottom|"
            r"yesterday|today|tomorrow|last|store [a-z]|branch [a-z]|top \d+|outlet [a-z]|store number|today|ytd|compare both|"
            r"product\w*|cost\w*|units|price|orders?|customers?|quarter\w*|daily|day|count|how many")
            or re.search(r"[%;/<>]", text)):
        raise Clarify("Use one amount in rupees for all stores. Forecasts, filters and rates are unsupported.")
    text = re.sub(r"\b(first|second) week\b", lambda m: "week "+("1" if m[1]=="first" else "2"), text)
    text = re.sub(r"\b(week|wk|w)\s*(one|two|[0-9]+)\b",
                  lambda m: "week "+{"one":"1","two":"2"}.get(m[2], m[2]), text)
    text = re.sub(r"\bweek 1 (to|and|vs) 2\b", r"week 1 \1 week 2", text)
    weeks = re.findall(r"\bweek (\d+)\b", text)
    if any(w not in ("1","2") for w in weeks) or re.search(r"\d", re.sub(r"week [12]\b", "", text)):
        raise Clarify("This ledger covers week 1 and week 2 only.")
    down = has(r"drop\w*|declin\w*|decreas\w*|fall|fell|lost|loss|shrank|slide|dip\w*|down")
    up = has(r"grow\w*|grew|increas\w*|rise|rose|gain\w*|improv\w*|jump\w*|went up")
    sales = has(r"sales|revenue|turnover|sold|sell")
    refund = has(r"refund\w*|reimbursements?")
    if sales and refund and has("after refunds|net of refunds"):
        refund = False
    if (sales and refund) or (up and down) or has("or|then|also|plus"):
        raise Clarify("Ask about a single metric and direction at a time.")
    if down or up:
        if (refund or not (sales or has("store|branch|outlet"))
                or has("total|combined|overall|how much|across all")):
            raise Clarify("I can compare the largest store increase or decline in net sales.")
        if weeks and weeks != ["1","2"]:
            raise Clarify("Changes compare week 1 to week 2. Ask for both weeks or omit the dates.")
        return Task("decline" if down else "growth")
    if has("compare|change|difference|trend|delta"):
        raise Clarify("Ask for a single week or specify the largest increase or decline.")
    if not (sales or refund):
        raise Clarify("Do you mean net sales or refunds?")
    if len(weeks) != 1:
        raise Clarify("Choose one period, week 1 or week 2.")
    leader = has(r"highest|largest|biggest|most|top|best|led|leads|leading|maximum|greatest|paid out the most")
    total = has(r"total\w*|sum|combined|altogether|overall|across|all stores|how much")
    if leader and has("across|combined|overall|all stores"):
        raise Clarify("Choose a leading store or a combined total.")
    if leader:
        return Task("refunds" if refund else "leader", int(weeks[0]))
    if total and not has("which store|what store|which branch"):
        return Task("refund_total" if refund else "total", int(weeks[0]))
    raise Clarify("Ask for the highest store or the total across all stores.")
