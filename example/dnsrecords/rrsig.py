"""RRSIG RDATA, RFC 4034 section 3.2."""

import base64
import re
from datetime import datetime, timezone

from ._p2common import int_field, name, name_field, number, str_field, tokenize

# IANA "Resource Record (RR) TYPEs"
_TYPES = {
    "A": 1, "NS": 2, "MD": 3, "MF": 4, "CNAME": 5, "SOA": 6, "MB": 7,
    "MG": 8, "MR": 9, "NULL": 10, "WKS": 11, "PTR": 12, "HINFO": 13,
    "MINFO": 14, "MX": 15, "TXT": 16, "RP": 17, "AFSDB": 18, "X25": 19,
    "ISDN": 20, "RT": 21, "NSAP": 22, "NSAP-PTR": 23, "SIG": 24, "KEY": 25,
    "PX": 26, "GPOS": 27, "AAAA": 28, "LOC": 29, "NXT": 30, "EID": 31,
    "NIMLOC": 32, "SRV": 33, "ATMA": 34, "NAPTR": 35, "KX": 36, "CERT": 37,
    "A6": 38, "DNAME": 39, "SINK": 40, "OPT": 41, "APL": 42, "DS": 43,
    "SSHFP": 44, "IPSECKEY": 45, "RRSIG": 46, "NSEC": 47, "DNSKEY": 48,
    "DHCID": 49, "NSEC3": 50, "NSEC3PARAM": 51, "TLSA": 52, "SMIMEA": 53,
    "HIP": 55, "NINFO": 56, "RKEY": 57, "TALINK": 58, "CDS": 59,
    "CDNSKEY": 60, "OPENPGPKEY": 61, "CSYNC": 62, "ZONEMD": 63, "SVCB": 64,
    "HTTPS": 65, "DSYNC": 66, "SPF": 99, "UINFO": 100, "UID": 101,
    "GID": 102, "UNSPEC": 103, "NID": 104, "L32": 105, "L64": 106, "LP": 107,
    "EUI48": 108, "EUI64": 109, "NXNAME": 128, "TKEY": 249, "TSIG": 250,
    "IXFR": 251, "AXFR": 252, "MAILB": 253, "MAILA": 254, "ANY": 255,
    "URI": 256, "CAA": 257, "AVC": 258, "DOA": 259, "AMTRELAY": 260,
    "RESINFO": 261, "WALLET": 262, "CLA": 263, "IPN": 264, "TA": 32768,
    "DLV": 32769,
}
_TYPE_NAMES = {value: key for key, value in _TYPES.items()}

# IANA "DNS Security Algorithm Numbers"
_ALGORITHMS = {
    "RSAMD5": 1, "DH": 2, "DSA": 3, "ECC": 4, "RSASHA1": 5,
    "DSA-NSEC3-SHA1": 6, "RSASHA1-NSEC3-SHA1": 7, "RSASHA256": 8,
    "RSASHA512": 10, "ECC-GOST": 12, "ECDSAP256SHA256": 13,
    "ECDSAP384SHA384": 14, "ED25519": 15, "ED448": 16, "SM2SM3": 17,
    "ECC-GOST12": 23, "INDIRECT": 252, "PRIVATEDNS": 253, "PRIVATEOID": 254,
}

_TYPEN = re.compile(r"TYPE([0-9]+)")


def _type(word):
    upper = word.upper() if word.isascii() else word
    if upper in _TYPES:
        return upper
    match = _TYPEN.fullmatch(upper)
    if not match:
        raise ValueError(f"unknown record type: {word!r}")
    value = number(match[1], 16)
    return _TYPE_NAMES.get(value, f"TYPE{value}")


def _algorithm(word):
    upper = word.upper() if word.isascii() else word
    if upper in _ALGORITHMS:
        return _ALGORITHMS[upper]
    return number(word, 8)


def _time(word):
    if len(word) != 14:
        if len(word) > 10:
            raise ValueError(f"bad time: {word!r}")
        return number(word, 32)
    number(word, 64)  # digits only
    parts = [int(word[:4])] + [int(word[i:i + 2]) for i in range(4, 14, 2)]
    seconds = int(datetime(*parts, tzinfo=timezone.utc).timestamp())
    if not 0 <= seconds < 1 << 32:
        raise ValueError(f"time out of range: {word}")
    return seconds


def _signature(text):
    # b64decode raises a ValueError subclass for bad padding or characters
    octets = base64.b64decode(text, validate=True)
    if not octets or base64.b64encode(octets).decode("ascii") != text:
        raise ValueError("bad Base64 signature")
    return text


def parse(text):
    words = tokenize(text)
    if len(words) < 9:
        raise ValueError("RRSIG needs 9 fields")
    return {
        "type_covered": _type(words[0]),
        "algorithm": _algorithm(words[1]),
        "labels": number(words[2], 8),
        "original_ttl": number(words[3], 32),
        "expiration": _time(words[4]),
        "inception": _time(words[5]),
        "key_tag": number(words[6], 16),
        "signer": name(words[7]),
        "signature": _signature("".join(words[8:])),
    }


def build(data):
    words = [
        _type(str_field(data, "type_covered")),
        str(int_field(data, "algorithm", 8)),
        str(int_field(data, "labels", 8)),
        str(int_field(data, "original_ttl", 32)),
        str(int_field(data, "expiration", 32)),
        str(int_field(data, "inception", 32)),
        str(int_field(data, "key_tag", 16)),
        name_field(data, "signer"),
        _signature(str_field(data, "signature")),
    ]
    return " ".join(words)
