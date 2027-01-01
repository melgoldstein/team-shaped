# family: idcheck
# intro
`idcheck` checks numbers that identify things and end with (or contain) a check digit. Every module has three functions:

- `compact(text)` removes the spaces and hyphens that people write, and makes letters upper case.
- `check(text)` returns the compact form when the number is valid, and raises `ValueError` with a short reason when the length, a character or the check digit is wrong.
- `pretty(text)` checks the number and returns the usual written form shown below.

Follow the standard that is named for each number. Use only the Python standard library.
# modules
aba | American bank routing number, 9 digits, weights 3 7 1 | valid: `011000015` | pretty: `0110-0001-5`
creditcard | Payment card number, ISO/IEC 7812, 12 to 19 digits, Luhn formula | valid: `4111 1111 1111 1111` | pretty: `4111 1111 1111 1111`, groups of four
cusip | CUSIP, 9 characters, ANSI X9.6 | valid: `037833100` | pretty: `037833 10 0`
ean8 | EAN-8, GS1 | valid: `96385074` | pretty: `9638-5074`
gtin14 | GTIN-14, GS1 | valid: `10012345678902` | pretty: `1 00 12345 67890 2`
iban | IBAN, ISO 13616, with the lengths for AT, BE, CH, DE, ES, FR, GB, IT, NL and SE | valid: `GB82 WEST 1234 5698 7654 32` | pretty: `GB82 WEST 1234 5698 7654 32`, groups of four
imei | IMEI of a phone, 15 digits, Luhn formula | valid: `490154203237518` | pretty: `49-015420-323751-8`
isbn10 | ISBN-10, ISO 2108, with `X` for 10 | valid: `0-306-40615-2` | pretty: `0306-40615-2`, a hyphen after 4 and before the last digit
isbn13 | ISBN-13, ISO 2108, starts with 978 or 979 | valid: `978-0-306-40615-7` | pretty: `978-0306406157`
isin | ISIN, ISO 6166, 12 characters, Luhn formula on the digits of the letters | valid: `US0378331005` | pretty: `US 037833100 5`
isni | ISNI, ISO 27729, 16 characters, ISO/IEC 7064 MOD 11-2 | valid: `0000 0001 2281 955X` | pretty: `0000 0001 2281 955X`
issn | ISSN, ISO 3297, with `X` for 10 | valid: `0378-5955` | pretty: `0378-5955`
lei | LEI, ISO 17442, 20 characters, ISO/IEC 7064 MOD 97-10 | valid: `529900T8BM49AURSDO55` | pretty: `5299 00T8 BM49 AURS DO55`
npi | NPI of American doctors, 10 digits, Luhn formula with the prefix 80840 | valid: `1234567893` | pretty: `1234-567-893`
orcid | ORCID iD, 16 characters, ISO/IEC 7064 MOD 11-2; the prefix `https://orcid.org/` is allowed | valid: `0000-0002-1825-0097` | pretty: `https://orcid.org/0000-0002-1825-0097`
sedol | SEDOL, 7 characters without vowels, weights 1 3 1 7 3 9 1 | valid: `0263494` | pretty: `026349-4`
sscc | SSCC, 18 digits, GS1 | valid: `106141411234567897` | pretty: `1 0614141 123456789 7`
upca | UPC-A, 12 digits, GS1 | valid: `036000291452` | pretty: `0-36000-29145-2`
vin | VIN of a car, 17 characters, with the check digit of 49 CFR part 565 | valid: `1M8GDM9AXKP042788` | pretty: `1M8 GDM9AX KP042788`
