"""SOA RDATA, RFC 1035 section 3.3.13."""

from ._p2common import int_field, name, name_field, number, tokenize

_NAMES = ("mname", "rname")
_NUMBERS = ("serial", "refresh", "retry", "expire", "minimum")


def parse(text):
    words = tokenize(text)
    if len(words) != 7:
        raise ValueError("SOA needs 7 fields")
    data = {key: name(word) for key, word in zip(_NAMES, words)}
    data.update((key, number(word, 32)) for key, word in zip(_NUMBERS, words[2:]))
    return data


def build(data):
    words = [name_field(data, key) for key in _NAMES]
    words += [str(int_field(data, key, 32)) for key in _NUMBERS]
    return " ".join(words)
