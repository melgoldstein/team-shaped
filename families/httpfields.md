# family: httpfields
# intro
`httpfields` reads and writes the values of HTTP header fields. Every module has two functions:

- `parse(text)` takes the field value as a string and returns the Python data shown below. It raises `ValueError` when the text breaks the rules of the RFC.
- `build(data)` takes the same data and returns a correct field value.

Follow the RFC for spaces, quoted strings, upper and lower case, and lists. Use only the Python standard library.
# modules
accept | `Accept`, RFC 9110 section 12.5.1 | `text/html;level=1;q=0.5, */*;q=0.1` | `[{"type": "text/html", "params": {"level": "1"}, "q": 0.5}, {"type": "*/*", "params": {}, "q": 0.1}]`
accept_language | `Accept-Language`, RFC 9110 section 12.5.4 | `da, en-GB;q=0.8` | `[{"tag": "da", "q": 1.0}, {"tag": "en-GB", "q": 0.8}]`
alt_svc | `Alt-Svc`, RFC 7838 section 3 | `h2="alt.example.com:8000"; ma=3600, h3=":443"` | `[{"protocol": "h2", "authority": "alt.example.com:8000", "params": {"ma": "3600"}}, {"protocol": "h3", "authority": ":443", "params": {}}]`, or the string `"clear"`
cache_control | `Cache-Control`, RFC 9111 section 5.2 | `max-age=60, private="set-cookie", no-store` | `{"max-age": "60", "private": "set-cookie", "no-store": None}`
content_disposition | `Content-Disposition`, RFC 6266 and RFC 8187 | `attachment; filename="a \"b\".txt"; filename*=UTF-8''%e2%82%ac.txt` | `{"type": "attachment", "params": {"filename": "a \"b\".txt", "filename*": "€.txt"}}`
content_range | `Content-Range`, RFC 9110 section 14.4 | `bytes 0-499/1234` | `{"unit": "bytes", "first": 0, "last": 499, "size": 1234}`; `None` for the parts that are `*`
content_type | `Content-Type`, RFC 9110 section 8.3 | `Text/HTML; charset="utf-8"` | `{"type": "text/html", "params": {"charset": "utf-8"}}`
cookie | `Cookie`, RFC 6265 section 4.2 | `SID=31d4; lang="en-US"` | `[("SID", "31d4"), ("lang", "en-US")]`
forwarded | `Forwarded`, RFC 7239 section 4 | `for="[2001:db8::17]:4711";proto=http, for=192.0.2.43` | `[{"for": "[2001:db8::17]:4711", "proto": "http"}, {"for": "192.0.2.43"}]`
if_none_match | `If-None-Match`, RFC 9110 section 13.1.2 | `W/"a,b", "c"` | `[{"weak": True, "tag": "a,b"}, {"weak": False, "tag": "c"}]`, or the string `"*"`
last_modified | `Last-Modified`, RFC 9110 sections 8.8.2 and 5.6.7, all three date formats | `Tue, 15 Nov 1994 12:45:26 GMT` | an aware `datetime` in UTC
link | `Link`, RFC 8288 section 3 | `<https://example.com/a,b>; rel="next"; title="x, y"` | `[{"target": "https://example.com/a,b", "params": {"rel": "next", "title": "x, y"}}]`
range | `Range`, RFC 9110 section 14.2 | `bytes=0-499, -200, 900-` | `{"unit": "bytes", "ranges": [(0, 499), (None, 200), (900, None)]}`
retry_after | `Retry-After`, RFC 9110 section 10.2.3 | `120` or `Fri, 31 Dec 1999 23:59:59 GMT` | an `int`, or an aware `datetime` in UTC
set_cookie | `Set-Cookie`, RFC 6265 section 4.1 | `id=a3f; Expires=Wed, 21 Oct 2015 07:28:00 GMT; Path=/; Secure` | `{"name": "id", "value": "a3f", "attrs": {"expires": <aware datetime in UTC>, "path": "/", "secure": True}}`
strict_transport_security | `Strict-Transport-Security`, RFC 6797 section 6.1 | `max-age="31536000"; includeSubDomains` | `{"max_age": 31536000, "include_subdomains": True}`
via | `Via`, RFC 9110 section 7.6.3 | `1.0 fred, HTTP/1.1 p.example.net (Apache/1.1)` | `[{"protocol": "HTTP/1.0", "by": "fred", "comment": None}, {"protocol": "HTTP/1.1", "by": "p.example.net", "comment": "Apache/1.1"}]`
www_authenticate | `WWW-Authenticate`, RFC 9110 section 11.6.1 | `Digest realm="a, b", nonce="x", Basic realm="c"` | `[{"scheme": "digest", "params": {"realm": "a, b", "nonce": "x"}}, {"scheme": "basic", "params": {"realm": "c"}}]`
