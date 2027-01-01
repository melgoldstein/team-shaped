"""DNSKEY, RFC 4034 section 2."""

import re

from ._p3_common import check_int, field, number, tokens

# RFC 4034 appendix A.1 and the later entries of the IANA registry
_ALGORITHMS = {
    "RSAMD5": 1, "DH": 2, "DSA": 3, "ECC": 4, "RSASHA1": 5,
    "DSA-NSEC3-SHA1": 6, "RSASHA1-NSEC3-SHA1": 7, "RSASHA256": 8,
    "RSASHA512": 10, "ECC-GOST": 12, "ECDSAP256SHA256": 13,
    "ECDSAP384SHA384": 14, "ED25519": 15, "ED448": 16, "SM2SM3": 17,
    "ECC-GOST12": 23, "INDIRECT": 252, "PRIVATEDNS": 253, "PRIVATEOID": 254,
}

_BASE64 = re.compile(
    r"(?:[A-Za-z0-9+/]{4})*"
    r"(?:[A-Za-z0-9+/]{4}|[A-Za-z0-9+/]{3}=|[A-Za-z0-9+/]{2}==)"
)


def _protocol(value):
    if value != 3:
        raise ValueError("the protocol must be 3")
    return value


def _public_key(value):
    if not isinstance(value, str) or not _BASE64.fullmatch(value):
        raise ValueError("the public key is not Base64")
    return value


def parse(text):
    words = tokens(text)
    if len(words) < 4:
        raise ValueError("DNSKEY needs flags, protocol, algorithm and public key")
    flags, protocol, algorithm = words[:3]
    if algorithm.isascii() and algorithm.upper() in _ALGORITHMS:
        code = _ALGORITHMS[algorithm.upper()]
    else:
        code = number(algorithm, 8)
    return {
        "flags": number(flags, 16),
        "protocol": _protocol(number(protocol, 8)),
        "algorithm": code,
        "public_key": _public_key("".join(words[3:])),
    }


def build(data):
    flags = check_int(field(data, "flags"), 16)
    protocol = _protocol(check_int(field(data, "protocol"), 8))
    algorithm = check_int(field(data, "algorithm"), 8)
    public_key = _public_key(field(data, "public_key"))
    return f"{flags} {protocol} {algorithm} {public_key}"
