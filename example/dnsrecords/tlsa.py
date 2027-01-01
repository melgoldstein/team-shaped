"""TLSA RDATA, RFC 6698 section 2.2."""

import re

from ._p2common import int_field, number, str_field, tokenize

_NUMBERS = ("usage", "selector", "matching_type")
_HEX = re.compile(r"(?:[0-9A-Fa-f]{2})+")
_LENGTHS = {1: 32, 2: 64}  # octets per matching type


def _data(matching_type, digits):
    if not _HEX.fullmatch(digits):
        raise ValueError("data must be an even number of hexadecimal digits")
    expected = _LENGTHS.get(matching_type)
    if expected is not None and len(digits) != 2 * expected:
        raise ValueError("data length does not fit the matching type")
    return digits.lower()


def parse(text):
    words = tokenize(text)
    if len(words) < 4:
        raise ValueError("TLSA needs 4 fields")
    data = {key: number(word, 8) for key, word in zip(_NUMBERS, words)}
    data["data"] = _data(data["matching_type"], "".join(words[3:]))
    return data


def build(data):
    values = [int_field(data, key, 8) for key in _NUMBERS]
    digits = _data(values[2], str_field(data, "data"))
    return " ".join([*map(str, values), digits])
