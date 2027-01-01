"""Shared helpers for csync, ds and uri: tokens, numbers, algorithms, types."""
import re

_DELIMITERS = ' \t\r\n();"'


def tokenize(text):
    """Split RDATA into (raw, quoted) pairs (RFC 1035 section 5.1).

    raw keeps its escapes; for quoted strings the quotes are removed.
    """
    if not isinstance(text, str):
        raise ValueError("RDATA must be a string")
    tokens = []
    depth = 0
    ended = False  # a line end outside parentheses closed the record
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in " \t\r":
            i += 1
        elif c == "\n":
            if depth == 0 and tokens:
                ended = True
            i += 1
        elif c == ";":
            while i < n and text[i] != "\n":
                i += 1
        elif c == "(":
            if depth or ended:
                raise ValueError("unexpected '('")
            depth = 1
            i += 1
        elif c == ")":
            if not depth:
                raise ValueError("unbalanced ')'")
            depth = 0
            i += 1
        else:
            if ended:
                raise ValueError("data after the end of the line")
            quoted = c == '"'
            if quoted:
                i += 1
            start = i
            while i < n and (text[i] != '"' if quoted else text[i] not in _DELIMITERS):
                if text[i] == "\\":
                    i += 1
                    if i >= n:
                        raise ValueError("escape at the end of the text")
                i += 1
            tokens.append((text[start:i], quoted))
            if quoted:
                if i >= n:
                    raise ValueError("unterminated quoted string")
                i += 1
                if i < n and text[i] not in " \t\r\n();":
                    raise ValueError("no space after quoted string")
            elif i < n and text[i] == '"':
                raise ValueError("quote inside a word")
    if depth:
        raise ValueError("unbalanced '('")
    return tokens


def words(tokens):
    """Return the raw text of tokens that must not be quoted."""
    if any(quoted for _, quoted in tokens):
        raise ValueError("unexpected quoted string")
    return [raw for raw, _ in tokens]


def unescape(raw):
    """Decode a character string into one character per octet."""
    out = bytearray()
    i = 0
    while i < len(raw):
        c = raw[i]
        if c == "\\":
            i += 1
            c = raw[i]
            if c in "0123456789":
                digits = raw[i:i + 3]
                if not re.fullmatch("[0-9]{3}", digits) or int(digits) > 255:
                    raise ValueError("bad \\DDD escape")
                out.append(int(digits))
                i += 3
                continue
        out += c.encode("utf-8")
        i += 1
    return out.decode("latin-1")


def quote(value):
    """Write one-character-per-octet data as a quoted string."""
    out = ['"']
    for c in value:
        code = ord(c)
        if code > 255:
            raise ValueError("character does not fit into an octet")
        if c in '"\\':
            out.append("\\" + c)
        elif 32 <= code < 127:
            out.append(c)
        else:
            out.append("\\%03d" % code)
    out.append('"')
    return "".join(out)


def number(word, bits):
    if not re.fullmatch("[0-9]+", word):
        raise ValueError("not a decimal number: %r" % word)
    return check_int(int(word), bits)


def check_int(value, bits):
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError("not an integer: %r" % (value,))
    if not 0 <= value < (1 << bits):
        raise ValueError("number out of range: %d" % value)
    return int(value)


def field(data, name):
    try:
        return data[name]
    except (KeyError, TypeError, IndexError):
        raise ValueError("missing value: " + name) from None


ALGORITHMS = {
    "DELETE": 0, "RSAMD5": 1, "DH": 2, "DSA": 3, "ECC": 4, "RSASHA1": 5,
    "DSA-NSEC3-SHA1": 6, "RSASHA1-NSEC3-SHA1": 7, "RSASHA256": 8,
    "RSASHA512": 10, "ECC-GOST": 12, "ECDSAP256SHA256": 13,
    "ECDSAP384SHA384": 14, "ED25519": 15, "ED448": 16, "SM2SM3": 17,
    "ECC-GOST12": 23, "INDIRECT": 252, "PRIVATEDNS": 253, "PRIVATEOID": 254,
}


def algorithm(word):
    code = ALGORITHMS.get(word.upper()) if word.isascii() else None
    return number(word, 8) if code is None else code


TYPES = {
    1: "A", 2: "NS", 3: "MD", 4: "MF", 5: "CNAME", 6: "SOA", 7: "MB", 8: "MG",
    9: "MR", 10: "NULL", 11: "WKS", 12: "PTR", 13: "HINFO", 14: "MINFO",
    15: "MX", 16: "TXT", 17: "RP", 18: "AFSDB", 19: "X25", 20: "ISDN",
    21: "RT", 22: "NSAP", 23: "NSAP-PTR", 24: "SIG", 25: "KEY", 26: "PX",
    27: "GPOS", 28: "AAAA", 29: "LOC", 30: "NXT", 31: "EID", 32: "NIMLOC",
    33: "SRV", 34: "ATMA", 35: "NAPTR", 36: "KX", 37: "CERT", 38: "A6",
    39: "DNAME", 40: "SINK", 41: "OPT", 42: "APL", 43: "DS", 44: "SSHFP",
    45: "IPSECKEY", 46: "RRSIG", 47: "NSEC", 48: "DNSKEY", 49: "DHCID",
    50: "NSEC3", 51: "NSEC3PARAM", 52: "TLSA", 53: "SMIMEA", 55: "HIP",
    56: "NINFO", 57: "RKEY", 58: "TALINK", 59: "CDS", 60: "CDNSKEY",
    61: "OPENPGPKEY", 62: "CSYNC", 63: "ZONEMD", 64: "SVCB", 65: "HTTPS",
    66: "DSYNC", 99: "SPF", 100: "UINFO", 101: "UID", 102: "GID",
    103: "UNSPEC", 104: "NID", 105: "L32", 106: "L64", 107: "LP",
    108: "EUI48", 109: "EUI64", 128: "NXNAME", 249: "TKEY", 250: "TSIG",
    251: "IXFR", 252: "AXFR", 253: "MAILB", 254: "MAILA", 255: "ANY",
    256: "URI", 257: "CAA", 258: "AVC", 259: "DOA", 260: "AMTRELAY",
    261: "RESINFO", 262: "WALLET", 32768: "TA", 32769: "DLV",
}
_NUMBERS = {name: code for code, name in TYPES.items()}


def type_number(word):
    if not isinstance(word, str) or not word.isascii():
        raise ValueError("bad record type: %r" % (word,))
    name = word.upper()
    if name in _NUMBERS:
        return _NUMBERS[name]
    match = re.fullmatch("TYPE([0-9]+)", name)
    if not match:
        raise ValueError("unknown record type: %r" % word)
    return number(match.group(1), 16)


def type_list(names):
    """Return the mnemonics of a type bit map, ordered by type number."""
    codes = sorted({type_number(name) for name in names})
    if codes and codes[0] == 0:
        raise ValueError("type 0 is reserved")
    return [TYPES.get(code, "TYPE%d" % code) for code in codes]
