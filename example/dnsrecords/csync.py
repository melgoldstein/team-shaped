"""CSYNC RDATA (RFC 7477 section 2.1.2)."""
from . import _rdata1 as r


def parse(text):
    words = r.words(r.tokenize(text))
    if len(words) < 2:
        raise ValueError("CSYNC needs a serial and flags")
    return {
        "serial": r.number(words[0], 32),
        "flags": r.number(words[1], 16),
        "types": r.type_list(words[2:]),
    }


def build(data):
    serial = r.check_int(r.field(data, "serial"), 32)
    flags = r.check_int(r.field(data, "flags"), 16)
    types = r.field(data, "types")
    if not isinstance(types, (list, tuple)):
        raise ValueError("types must be a list")
    return " ".join([str(serial), str(flags)] + r.type_list(types))
