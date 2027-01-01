"""Helpers for dnskey, mx and srv: RFC 1035 tokens, numbers and names."""

_DIGITS = "0123456789"


def _escape(text, i):
    """Return (octet or None for a plain character, end) of the escape at text[i]."""
    following = text[i + 1:i + 2]
    if not following or following in "\r\n":
        raise ValueError("backslash at end of line")
    if following not in _DIGITS:
        return None, i + 2
    code = text[i + 1:i + 4]
    if len(code) != 3 or any(c not in _DIGITS for c in code) or int(code) > 255:
        raise ValueError("bad \\DDD escape")
    return int(code), i + 4


def tokens(text):
    """Split RDATA text into words as written. Quoted strings are rejected,
    because none of the record types using this has a character string."""
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    result = []
    depth = 0
    ended = False  # a newline outside parentheses has ended the record
    i = 0
    while i < len(text):
        c = text[i]
        if c in " \t\r":
            i += 1
        elif c == "\n":
            ended = ended or (depth == 0 and bool(result))
            i += 1
        elif c == ";":
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
        elif c == "(":
            if depth or ended:
                raise ValueError("unexpected '('")
            depth = 1
            i += 1
        elif c == ")":
            if not depth:
                raise ValueError("unexpected ')'")
            depth = 0
            i += 1
        elif c == '"':
            raise ValueError("unexpected quoted string")
        else:
            if ended:
                raise ValueError("text after the end of the record")
            start = i
            while i < len(text) and text[i] not in ' \t\r\n;()"':
                i = _escape(text, i)[1] if text[i] == "\\" else i + 1
            result.append(text[start:i])
    if depth:
        raise ValueError("missing ')'")
    return result


def number(word, bits):
    if not word or any(c not in _DIGITS for c in word):
        raise ValueError(f"not a decimal number: {word!r}")
    return check_int(int(word), bits)


def check_int(value, bits):
    if type(value) is not int or not 0 <= value < 1 << bits:
        raise ValueError(f"not an unsigned {bits}-bit number: {value!r}")
    return value


def name(word):
    """Check a domain name in text form and return it unchanged."""
    if not isinstance(word, str) or "\n" in word or "\r" in word or tokens(word) != [word]:
        raise ValueError(f"not a domain name: {word!r}")
    if word in (".", "@"):
        return word
    labels = [0]
    i = 0
    while i < len(word):
        if word[i] == ".":
            labels.append(0)
            i += 1
        elif word[i] == "\\":
            octet, end = _escape(word, i)
            labels[-1] += 1 if octet is not None else len(word[i + 1].encode())
            i = end
        else:
            labels[-1] += len(word[i].encode())
            i += 1
    if labels[-1] == 0:  # final dot
        labels.pop()
    if not all(1 <= n <= 63 for n in labels):
        raise ValueError(f"empty or too long label: {word!r}")
    if sum(n + 1 for n in labels) + 1 > 255:
        raise ValueError(f"name too long: {word!r}")
    return word


def field(data, key):
    if not isinstance(data, dict) or key not in data:
        raise ValueError(f"missing value: {key}")
    return data[key]
