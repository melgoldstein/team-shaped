"""SRV, RFC 2782."""

from ._p3_common import check_int, field, name, number, tokens

_NUMBERS = ("priority", "weight", "port")


def parse(text):
    words = tokens(text)
    if len(words) != 4:
        raise ValueError("SRV needs priority, weight, port and target")
    data = {key: number(word, 16) for key, word in zip(_NUMBERS, words)}
    data["target"] = name(words[3])
    return data


def build(data):
    numbers = [str(check_int(field(data, key), 16)) for key in _NUMBERS]
    return " ".join([*numbers, name(field(data, "target"))])
