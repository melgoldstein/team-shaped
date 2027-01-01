"""MX, RFC 1035 section 3.3.9, with the null MX of RFC 7505."""

from ._p3_common import check_int, field, name, number, tokens


def _check(preference, exchange):
    if exchange == "." and preference != 0:
        raise ValueError("the null MX needs preference 0")


def parse(text):
    words = tokens(text)
    if len(words) != 2:
        raise ValueError("MX needs preference and exchange")
    preference = number(words[0], 16)
    exchange = name(words[1])
    _check(preference, exchange)
    return {"preference": preference, "exchange": exchange}


def build(data):
    preference = check_int(field(data, "preference"), 16)
    exchange = name(field(data, "exchange"))
    _check(preference, exchange)
    return f"{preference} {exchange}"
