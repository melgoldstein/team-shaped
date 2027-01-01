"""DS RDATA (RFC 4034 section 5.3)."""
import re

from . import _rdata1 as r

_DIGEST_LENGTHS = {1: 20, 2: 32, 4: 48}


def _digest(value, digest_type):
    if not isinstance(value, str) or not re.fullmatch("(?:[0-9A-Fa-f]{2})+", value):
        raise ValueError("digest must be a whole number of hexadecimal octets")
    length = _DIGEST_LENGTHS.get(digest_type)
    if length is not None and len(value) != 2 * length:
        raise ValueError("wrong digest length for digest type %d" % digest_type)
    return value.lower()


def parse(text):
    words = r.words(r.tokenize(text))
    if len(words) < 4:
        raise ValueError("DS needs key tag, algorithm, digest type and digest")
    key_tag = r.number(words[0], 16)
    algorithm = r.algorithm(words[1])
    digest_type = r.number(words[2], 8)
    return {
        "key_tag": key_tag,
        "algorithm": algorithm,
        "digest_type": digest_type,
        "digest": _digest("".join(words[3:]), digest_type),
    }


def build(data):
    key_tag = r.check_int(r.field(data, "key_tag"), 16)
    algorithm = r.check_int(r.field(data, "algorithm"), 8)
    digest_type = r.check_int(r.field(data, "digest_type"), 8)
    digest = _digest(r.field(data, "digest"), digest_type)
    return "%d %d %d %s" % (key_tag, algorithm, digest_type, digest)
