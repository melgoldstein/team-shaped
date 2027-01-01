"""URI RDATA (RFC 7553 section 4)."""
from . import _rdata1 as r


def parse(text):
    tokens = r.tokenize(text)
    if len(tokens) != 3:
        raise ValueError("URI needs priority, weight and target")
    priority, weight = r.words(tokens[:2])
    raw, quoted = tokens[2]
    if not quoted or not raw:
        raise ValueError("target must be a non-empty quoted string")
    return {
        "priority": r.number(priority, 16),
        "weight": r.number(weight, 16),
        "target": r.unescape(raw),
    }


def build(data):
    priority = r.check_int(r.field(data, "priority"), 16)
    weight = r.check_int(r.field(data, "weight"), 16)
    target = r.field(data, "target")
    if not isinstance(target, str) or not target:
        raise ValueError("target must be a non-empty string")
    return "%d %d %s" % (priority, weight, r.quote(target))
