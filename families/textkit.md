# family: textkit
# intro
`textkit` is a set of the classic text tools of the POSIX standard, as Python modules. Every module has one function:

- `main(argv, stdin, stdout, stderr)` takes the arguments (a list without the name of the tool) and three open text streams, and returns the exit status as an `int`.

Every tool works like the page of the same name in POSIX (Shell and Utilities), with the options listed below, also when they are written together (`-lw`) or joined to their value (`-w7`). Unless the page says something else, file names follow the options, and `-` or no name means `stdin`. When a file cannot be opened, the tool writes a line such as `cut: nofile: No such file or directory` to `stderr`, goes on with the next file, and returns 1 at the end. A wrong option or a missing value gives a line on `stderr` and the status 2. Use only the Python standard library.
# modules
cat | `cat`: options `-u`, and `-n` to number the lines | `cat - f` | the lines of `stdin`, then the lines of `f`
comm | `comm`: options `-1 -2 -3`, any combination | `comm -3 f g` | lines that are only in `f`, and after a tab lines that are only in `g`
cut | `cut`: options `-b -c -d -f -s`, with lists such as `2,4-` | `cut -d , -f 2,4-` on `a,b,c,d,e` | `b,d,e`
expand | `expand`: option `-t`, one number or a list | `expand -t 4` on `a<tab>b` | `a   b`
fold | `fold`: options `-b -s -w` | `fold -s -w 7` on `one two three` | `one `, `two `, `three`
head | `head`: options `-n -c` | `head -n 2 f g` | the first two lines of each file, with a header line `==> f <==`
join | `join`: options `-a -e -o -t -v -1 -2` | `join -a 2 -e - -o 0,1.2,2.2 f g` | `1 a x`, `2 b y`, `3 - z`
nl | `nl`: options `-b a`, `-b t`, `-b n`, `-i -s -v -w -n` | `nl -b a -w 3 -s ': '` on `a` | `  1: a`
paste | `paste`: options `-d -s` | `paste -d , - -` on the lines `1 2 3 4` | `1,2` and `3,4`
sort | `sort`: options `-b -c -f -k -m -n -o -r -t -u` | `sort -k 2,2n -k 1,1r` | sorted by the second field as a number, then by the first field backwards
split | `split`: options `-l -b -a`, with sizes such as `10k`; writes files next to the prefix | `split -l 2 f out` | the files `outaa`, `outab`, ...
tail | `tail`: options `-n -c`, with `+2` for "from line 2" | `tail -n +2` on `1 2 3` | `2` and `3`
tr | `tr`: options `-c -d -s`, with ranges, classes such as `[:upper:]` and escapes; reads only `stdin` | `tr -s 'a-z ' 'A-Z '` on `hello  world` | `HELO WORLD`
tsort | `tsort`: no options | `tsort` on `a b b c a c` | `a`, `b`, `c`; a loop gives a message on `stderr` and the status 1
unexpand | `unexpand`: options `-a -t` | `unexpand -a -t 4` on 8 spaces, `a`, 3 spaces, `b` | tab, tab, `a`, tab, `b`
uniq | `uniq`: options `-c -d -u -f -s`; the names are one input and one output file | `uniq -c` on `a a b` | a count and the line, for each group
wc | `wc`: options `-c -l -m -w` | `wc -lw f g` | the counts for each file, and a line `total`
