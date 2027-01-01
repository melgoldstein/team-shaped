"""Helpers shared by rrsig, soa and tlsa."""

import re

_SPACE = " \t\r\n"
_SPECIAL = _SPACE + '();"'
_DIGITS = re.compile(r"[0-9]+")


def _escape(text, i):
    """Read the escape at text[i] == '\\'; return (octets, next index)."""
    digits = text[i + 1:i + 4]
    if not digits or digits[0] in "\r\n":
        raise ValueError("unfinished escape")
    if digits[0] in "0123456789":
        if len(digits) != 3 or not _DIGITS.fullmatch(digits) or int(digits) > 255:
            raise ValueError("bad \\DDD escape")
        return bytes([int(digits)]), i + 4
    return digits[0].encode("utf-8"), i + 2


def tokenize(text):
    """Split RDATA text into unquoted words, kept as written.

    None of the record types handled here has a character string, so a
    quoted string is an error.
    """
    if not isinstance(text, str):
        raise ValueError("RDATA must be a string")
    words = []
    depth = 0
    ended = False  # a newline outside parentheses closed the record
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == ";":
            while i < n and text[i] != "\n":
                i += 1
            continue
        if c in _SPACE:
            if c == "\n" and not depth and words:
                ended = True
            i += 1
            continue
        if ended:
            raise ValueError("text after the end of the record")
        if c == "(":
            depth += 1
            i += 1
        elif c == ")":
            if not depth:
                raise ValueError("unbalanced parentheses")
            depth -= 1
            i += 1
        elif c == '"':
            raise ValueError("unexpected quoted string")
        else:
            start = i
            while i < n and text[i] not in _SPECIAL:
                i = _escape(text, i)[1] if text[i] == "\\" else i + 1
            words.append(text[start:i])
    if depth:
        raise ValueError("unbalanced parentheses")
    return words


def number(word, bits):
    if not _DIGITS.fullmatch(word):
        raise ValueError(f"not a number: {word!r}")
    value = int(word)
    if value >= 1 << bits:
        raise ValueError(f"number too large: {word}")
    return value


def name(word):
    """Check a domain name (RFC 1035 section 2.3.4) and return it unchanged."""
    if word == ".":
        return word
    lengths = [0]
    i = 0
    while i < len(word):
        if word[i] == "\\":
            octets, i = _escape(word, i)
            lengths[-1] += len(octets)
        elif word[i] == ".":
            lengths.append(0)
            i += 1
        else:
            lengths[-1] += len(word[i].encode("utf-8"))
            i += 1
    if len(lengths) > 1 and lengths[-1] == 0:
        lengths.pop()  # final dot
    if not all(1 <= length <= 63 for length in lengths):
        raise ValueError(f"bad label length in name: {word!r}")
    if sum(length + 1 for length in lengths) + 1 > 255:
        raise ValueError(f"name too long: {word!r}")
    return word


def field(data, key):
    try:
        return data[key]
    except (KeyError, TypeError):
        raise ValueError(f"missing value: {key}") from None


def int_field(data, key, bits):
    value = field(data, key)
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{key} must be an integer")
    if not 0 <= value < 1 << bits:
        raise ValueError(f"{key} out of range")
    return int(value)


def str_field(data, key):
    value = field(data, key)
    if not isinstance(value, str):
        raise ValueError(f"{key} must be a string")
    return value


def name_field(data, key):
    value = str_field(data, key)
    if tokenize(value) != [value]:
        raise ValueError(f"{key} is not a single domain name")
    return name(value)
