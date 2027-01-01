# How the two sealed lists were made

The lists had to be new for everybody who works on the measure. So a lottery drew the subject, and a helper agent wrote the list. Its answer was only the number of modules and whether every example passed its check. The list stayed closed until the last run was over, and [PLAN.md](../PLAN.md) holds its SHA-256 from before the first run.

The five subjects, in this order: DNS resource records in their text form, binary-to-text encodings, headers of binary file formats, calendars and day counts, notations for colours. The first lot was `random.Random("team-shaped/sealed").choice(five)`, the second one `random.Random("team-shaped/sealed-2").choice(four)` with the four that were left.

These are the two orders. Paths of the computer are replaced by `<folder>` and `<python>`.

## `binheads`

~~~text
Write one text file: `<folder>/binheads.md`. It describes a small Python package named `binheads` that other programmers will write later, module by module. Your file tells them what each module must do.

Topic: headers of binary file formats. Each module handles the header of ONE file format: it reads the bytes of the header into Python data, and writes the same data back as bytes.

First read these three files. They show the exact format, the length and the level of detail that I need:
- families/httpfields.md
- families/textkit.md
- families/idcheck.md
Read nothing else in that repository.

Rules for the content
1. 16 to 20 modules. Each one is a real file format with a public specification; name the specification in the line. Choose formats that a good programmer can write from memory without the internet. Each module should need roughly 40 to 120 lines of Python. No compression, no cryptography, and at most about 15 fields; if a format has more, say in the line which part counts (for example "only the fixed part of the header").
2. All modules have the same two functions: `read(data)` takes bytes that begin with the header and returns a dict; it raises `ValueError` when the bytes are too short, the magic number is wrong or a field has a value that the specification forbids. `write(info)` takes such a dict and returns the bytes of the header, and raises `ValueError` for values that do not fit. Describe these common rules under `# intro`, in the style of the examples, in a few sentences.
3. One line for each module under `# modules`, with four parts separated by ` | ` (space, bar, space): the module name (lower case letters, digits, underscores; a valid Python name), what it is with its specification, a short example of the bytes as hex text (at most about 64 bytes), and the result as a Python dict.
4. Every example must be right. Check each one with a small script that you write into `<folder>/check` (build the bytes with `struct` from the values, and compare them with the hex text in the file; read the file for that, do not copy the text).
5. Never mention helper functions, shared code, teams, or how the work could be divided. Say only what each module does.

Form of the file: the first line is `# family: binheads`, then `# intro`, then the text, then `# modules`, then one line for each module, and nothing after them. Plain UTF-8, Unix line endings.

Your computer: Windows with Git Bash. Python is `<python>` (use it with `export PYTHONUTF8=1`). Use at most 1 core and 1 GB of memory. Do not install or download anything, and do not use the internet. Write only inside `<folder>`, never into /tmp or another temporary folder. Start no other agents.

When you are finished, answer with only two things: the number of modules, and whether every example passed your check. Do not tell me the names of the formats or any content of the file: I must not know them yet.
~~~

## `dnsrecords`

~~~text
Write one text file: `<folder>/dnsrecords.md`. It describes a small Python package named `dnsrecords` that other programmers will write later, module by module. Your file tells them what each module must do.

Topic: DNS resource records in their text form, as they stand in zone files (the RDATA part of a record, "presentation format"). Each module handles ONE record type: it reads the text of the RDATA into Python data, and writes the same data back as text.

First read these three files. They show the exact format, the length and the level of detail that I need:
- families/httpfields.md
- families/textkit.md
- families/idcheck.md
Read nothing else in that repository.

Rules for the content
1. 16 to 20 modules. Each one is a real record type with a public RFC; name the RFC and the section in the line. Choose types that a good programmer can write from memory without the internet. Each module should need roughly 30 to 120 lines of Python. No cryptography and no compression. If a type has very many cases, say in the line which part counts.
2. All modules have the same two functions: `parse(text)` takes the RDATA text and returns the Python data shown in the example; it raises `ValueError` when the text breaks the rules of the RFC. `build(data)` takes the same data and returns correct RDATA text, and raises `ValueError` for values that do not fit. Describe these common rules under `# intro`, in the style of the examples, in a few sentences.
3. One line for each module under `# modules`, with four parts separated by ` | ` (space, bar, space): the module name (lower case letters, digits, underscores; a valid Python name that is no Python keyword), what it is with its RFC, a short example of the text in backticks, and the result as one plain Python literal in backticks (only dict, list, str, int, bool, None; nothing after it).
4. Every example must be right by the RFC. Check each one with a small script that you write into `<folder>/check`: it reads the lines from the file, checks that the result is a valid Python literal, and checks the values against the text with your own small code.
5. Never mention helper functions, shared code, teams, or how the work could be divided. Say only what each module does.

Form of the file: the first line is `# family: dnsrecords`, then `# intro`, then the text, then `# modules`, then one line for each module, and nothing after them. Plain UTF-8, Unix line endings.

Your computer: Windows with Git Bash. Python is `<python>` (use it with `export PYTHONUTF8=1`). Use at most 1 core and 1 GB of memory. Do not install or download anything, and do not use the internet. Write only inside `<folder>`, never into /tmp or another temporary folder. Start no other agents. Work quickly: this is a short text, one careful pass and one check are enough.

When you are finished, answer with only two things: the number of modules, and whether every example passed your check. Do not tell me the names of the record types or any content of the file: I must not know them yet.
~~~
