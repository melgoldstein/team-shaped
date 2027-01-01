# team-shaped

**Three AI agents write one program together. A lottery decides who writes which part. Can you see the team in the finished code?**

**Yes.** Two modules by the same agent have **5.2 times** as much code in common as two modules by different agents. The main reason is simple: 33 of these 36 agents wrote a helper file of their own, so the import lines alone nearly show the team. A small program gets only the finished code, knows that three agents wrote three modules each, and finds the modules of **36 of 36 agents**. Guessing finds about 1. When one agent writes everything, the same lottery gives 1.0 times.

This is the last and clearest of three tests. In the two before, the program found 25 of 54 and 21 of 36 agents, with 2.6 times as much code in common in both. **The second one missed the mark that was fixed before it:** the code in common had to differ by 5 percentage points or more, and it differed by 4.4. For this case [the plan](PLAN.md) says: "Conway's law was not found in these teams." [More about the marks](#the-marks-that-were-fixed-before).

![Two maps of the same nine modules. Left, built by three agents at the same moment: the three modules of each agent lie next to each other. Right, built by one agent alone: all nine modules are mixed.](docs/map.svg)

*Each dot is a module. Near means: much code in common. Then come the colours: left, who wrote what; right, the same colours, although one agent wrote everything. The left program has the middle result of the last test, not the best one ([its files](example)). In the two tests before, the groups are less clear.*

**See it yourself.** Get the files, then it is one command. No account, nothing to install except Python 3.12 or newer. It computes for about 15 seconds, shows the main numbers, and opens a page where you guess the groups first (`--no-browser` only writes the page). On Linux and macOS the command may be `python3`.

```
git clone https://github.com/melgoldstein/team-shaped
cd team-shaped
python -m team_shaped demo
```

**The biggest limit:** the programs are small (nine modules, about 500 lines of code), and only two models wrote them, Claude Haiku 5.5 and Claude Sonnet 5.6. Nobody knows yet if large programs behave the same.

## What came out

- **It is not luck.** In each of the three tests, the chance that the lottery alone gives such a difference is less than 1 in 1,000,000,000.
- **The trace is in two places.** In helper functions: in the last test 33 of 36 agents even wrote a helper file of their own, and without these files the program finds only 9 of 36. And in the functions that every module must have, such as `parse` and `build`: they alone give 2.3, 2.1 and 2.2 times in the three tests, and 0.9, 0.9 and 1.0 for one agent alone.
- **It nearly goes away when the agents work one after the other.** On the same list of modules the ratio falls from 2.58 to 1.08. The price is time: 3.5 instead of 1.3 minutes there. The agents of `parallel` may read each other's files too, but only 1 of 126 did.
- **A shared file for notes helps only in part.** When the agents announce their helpers there, the ratio falls from 2.50 to 1.45 on the same lotteries, but the program still finds 15 of 36 agents instead of 17.
- **Shared helper functions hide it, they do not remove it.** When one more agent writes them first, the ratio falls to 1.03. But in the files that each agent wrote alone, the program still finds 23 of 72 agents (by luck: 2.6), 20 of them Haiku agents.
- **It is not always this clear.** The ratio goes from 1.8 (`idcheck`) to 5.2 (`dnsrecords`). Before the last test, the program found 34 of 45 Haiku agents, but only 12 of 45 Sonnet agents.
- **A simpler rule finds even more agents.** It was tried after the tests and finds 105 of 126 agents instead of 82 ([table](#would-something-simpler-do)).
- **One agent alone was good enough here.** It writes the fewest tokens and the least code, but it takes 2.5 minutes, and three agents at the same moment take 1.1. In the last test the difference was smaller: 3.1 and 2.4 minutes.

The data: 144 small Python packages by 372 agents. A package has nine modules of one kind: HTTP header fields, text tools of Unix, numbers with a check digit such as ISBN, headers of binary files such as PNG, or DNS records ([all lists](families)). The measure was chosen on the first three lists. The last two are "sealed": a [helper agent wrote them](docs/orders.md), they stayed closed until their runs were over, and their [pass marks](PLAN.md) were fixed before.

## The results

How many times as much code do two modules of the same agent have in common, compared with two modules of different agents? **Close to 1.0 means: this measure sees hardly any trace of the team.** In brackets: the 95% interval, for new lotteries from the same lists, not for other lists or models. Below it: the agents whose three modules the program found. Guessing finds 1 agent in 28.

| Way to work | three open lists | first sealed list | second sealed list |
| --- | --- | --- | --- |
| `parallel`: three agents at the same moment | **2.63** (1.64 to 4.24)<br>25 of 54 agents | **2.58** (1.90 to 3.50)<br>21 of 36 agents | **5.20** (3.70 to 7.31)<br>36 of 36 agents |
| `queue`: three agents, one after the other | **1.17** (0.88 to 1.55)<br>4 of 36 agents | **1.08** (0.95 to 1.22)<br>4 of 36 agents | not tested |
| `notes`: three agents who must announce helpers | **1.45** (0.86 to 2.47)<br>15 of 36 agents | not tested | not tested |
| `base`: one agent writes helpers first, then three | **1.05** (0.84 to 1.32)<br>3 of 36 agents | **1.03** (1.00 to 1.07)<br>9 of 36 agents | not tested |
| `solo`: one agent alone | **1.01** (0.87 to 1.17)<br>2 of 54 agents | **0.99** (0.96 to 1.03)<br>0 of 36 agents | **1.03** (0.99 to 1.07)<br>2 of 36 agents |

*Code in common*: the share of the smaller module's code, in pieces of 12 words, that the other module has too, copied or imported. With `solo` the lottery deals the modules to three agents who do not exist, so 1.0 is what must come out. Each sealed list got six lotteries, the open ones nine (`queue`, `notes` and `base`: six). [All other numbers](docs/numbers.md), also for each model alone.

What the ways of working cost, on the lotteries that all four of them got:

| Way to work | programs | minutes of work | tokens written | lines of code |
| --- | --- | --- | --- | --- |
| `parallel` | 24 | 1.1 | 31,424 | 522 |
| `queue` | 24 | 3.0 | 31,985 | 525 |
| `base` | 24 | 1.8 | 35,499 | 475 |
| `solo` | 24 | 2.5 | 26,663 | 411 |

So for programs this small the simplest way was good. Comments, docstrings and empty lines do not count as code. Agents at the same moment count once, the pauses between two agents do not count, and the minutes depend on how busy the service was.

## The marks that were fixed before

The *gap* is the code in common inside the modules of an agent minus the code in common between agents, in percentage points.

| First sealed list: fixed before the runs | What came out | Passed? |
| --- | --- | --- |
| **The law:** the gap of `parallel` is at least 5 points, its chance at most 1 in 1,000 | 4.4 points, less than 1 in 1,000,000,000 | **no** |
| **The control:** the gap of `solo` lies between -5 and +5 points | -0.2 points | yes |
| **The clock:** the gap of `queue` is at most half the gap of `parallel` | 0.6 points | yes |
| **The repair** (its name in the plan; it only hides the border)**:** the gap of `base` is at most half the gap of `parallel` | 1.1 points | yes |

| Second sealed list: fixed before the runs | What came out | Passed? |
| --- | --- | --- |
| **The law, as a ratio:** in `parallel`, two modules of the same agent have at least 1.5 times as much code in common, the chance is at most 1 in 1,000, and at least 9 of 36 agents are found | 5.2 times, less than 1 in 1,000,000,000, 36 of 36 agents | yes |
| **The control:** in `solo` the ratio lies between 0.8 and 1.25, and at most 4 of 36 agents are found | 1.0 times, 2 of 36 agents | yes |

Why a second sealed test? The first mark was written in points, and that was a bad choice. On the headers of binary files none of the 36 agents who worked at the same moment wrote a helper file, so even their own modules had only 7% in common. With these 7% a gap of 5 points needs a ratio of 3.2. One agent alone wrote a helper file in 11 of 12 programs and had 26%. Why the teams did not is not known. Their ratio was as large as on the open lists. But a mark may not be changed after the test, so the ratio got a new list, new agents and its own marks. It was also close: with pieces of 8 words instead of 12 the gap is 5.9 points, and the mark would have been passed. The 12 was chosen before.

The control is a check for mistakes in the program, not a proof: nobody tells the `solo` agent about the lottery, so any measure should give about 1.0. And "the law" is a big name from the plan. What the test shows is a trace of who wrote what.

## What it looks like in the files

`python -m team_shaped unpack` writes all programs as plain files into the folder `programs`, so you can look at these four yourself.

**Three agents, three tool boxes.** This is the program on the left map, and [its files are here](example/dnsrecords). Each agent wrote its own helper file: `_rdata1.py`, `_p2common.py` and `_p3_common.py`. In each of them stands a function that cuts a text into words, a function called `number`, and one called `field`. No module uses the file of another agent. On the map that is a border.

**Two helpers with one name.** In `httpfields-03-parallel-sonnet` agents 1 and 3 both wrote a function `quote`, in `_p1_syntax.py` and in `_p3_syntax.py`. For `abc` the first one returns `"abc"`, the other one `abc`.

**One file name, two agents, and nobody noticed.** In `textkit-02-parallel-sonnet` agents 2 and 3 both called their helper file `_files.py`. Agent 3 tested the modules and reported success. About one second later agent 2 wrote the other `_files.py` over it. Now `cut`, `tail` and `unexpand` fail at the first import. The other 143 programs start.

**The same accident, and one agent looked.** In `dnsrecords-04-parallel-haiku` agent 1 wrote its `_zonetext.py` over the one of agent 3. Agent 3 read the file again, saw the other code and wrote: "I won't touch their file." It put its helpers into a new file, `_c_helpers.py`. So the program works, and the border between the two agents is there again.

## Why a lottery

In 1968 Melvin Conway wrote that a system copies the communication structure of the organisation that builds it. A [review of 142 studies](https://doi.org/10.1093/icc/dtw027) (Colfer and Baldwin, 2016) finds this often inside companies, and much less in open projects. But companies do not draw lots for who builds which part. People who work together also get the parts that belong together, so nobody can tell cause from habit.

With AI agents you can. Draw nine modules by lot, deal them to three agents, let them build the program, delete the team, and do it again. If the finished code still shows who wrote what, the parts themselves cannot be the reason: a lottery dealt them. What came out fits Conway's sentence: agents at the same moment do not talk, and the border between them is in the code. Agents who can read the finished files of the others leave almost no border.

## How it measures

1. **[code.py](team_shaped/code.py), code in common.** An agent can use a helper function twice in two ways: two modules import it, or one copies it and changes the names. Both must count. So the program follows every name through the imports, without running anything, until it has all code that a module needs. Then it forgets the names of functions and variables, comments and layout, and compares what is left in pieces of 12 words. It mostly misses a class that was copied with other names for its attributes, and a table that a loop fills at the top of a file.
2. **[charts.py](team_shaped/charts.py), the exact chance, the hard part.** Nine modules can be dealt to three agents in 280 ways, and the lottery could have given any of them. The program computes the gap for all 280 and counts how many are as large as the real one. For six lotteries together that makes 280<sup>6</sup> cases, about 480 million million. A few multiplications of huge numbers count them all (with gaps rounded to 0.01 points). The way to deal with the largest gap is also how the program names the agents.
3. **[draw.py](team_shaped/draw.py), the map.** Much code in common means a short distance. From the distances alone the program finds a place for every module, as geographers can rebuild a map from a table of distances.

## Would something simpler do?

**Yes, to find the agents.** Take 12 words in a row as they stand in the files, names included, and look also into the files that a module imports. That finds 105 of 126 agents instead of 82, and the ratio is 3.7, 3.7 and 14.9 in the three tests.

| Agents of `parallel` found by | three open lists | first sealed list | second sealed list | times as much |
| --- | --- | --- | --- | --- |
| this measure: pieces of 12 words | 25 of 54 | 21 of 36 | 36 of 36 | 2.6, 2.6, 5.2 |
| the same with pieces of 8 words | 28 of 54 | 24 of 36 | 36 of 36 | 2.0, 1.9, 3.4 |
| the same with pieces of 20 words | 24 of 54 | 15.1 of 36 | 36 of 36 | 7.0, 4.9, 10.4 |
| only helpers that both modules import | 11.3 of 54 | 1.3 of 36 | 34.2 of 36 | all, nothing, all |
| same text: 50 words in a row | 10.2 of 54 | 13.2 of 36 | 3.6 of 36 | 34.0, 102.6, 12.1 |
| same text: 12 words in a row | 35 of 54 | 28 of 36 | 20.4 of 36 | 2.8, 3.7, 7.1 |
| same text: 12 words in a row, also in the files that a module imports | 41 of 54 | 28 of 36 | 36 of 36 | 3.7, 3.7, 14.9 |
| guessing | 1.9 | 1.3 | 1.3 | 1.0 |

Three of the six find more agents than the first line. This page uses the first line, because its marks were fixed before. Pieces of 8 and 20 words were tried on the open lists before the sealed tests, the other lines during and after the last test. All of them show the team in every test, with one exception: in the first sealed test no agent of `parallel` wrote a helper file, so the import lines show nothing there. ("All": modules of different agents have nothing in common. When several ways to deal fit equally well, their average counts.) [All ways of working](docs/measures.md).

Agents repeat their own names, and the measure of this project forgets names on purpose. It asks a harder question: is it the same code, even when a copy got other names? That is what you need to clean up a program, and `scan` lists such copies.

## Use it on your own code

Write down who made what, one line for each agent or person, as in [example/owners.txt](example/owners.txt) for the program on the left map:

```
agent-1: csync ds uri
agent-2: rrsig soa tlsa
agent-3: dnskey mx srv
```

Then give `scan` the folder of the package and this file:

```
python -m team_shaped scan example/dnsrecords --owners example/owners.txt
```

```
Code in common: 72% for modules of the same owner, 16% for different owners.
If chance had dealt the modules, such a gap would come with a chance of 1 in 280, so the owners can be seen in the code.
  the same code twice: TYPES in _rdata1.py and _TYPES in rrsig.py. Used by agent-1, agent-2
  the same code twice: _ALGORITHMS in dnskey.py and _ALGORITHMS in rrsig.py. Used by agent-2, agent-3
The map is in map.svg
```

It reads Python only, and a module in a sub-folder is called `core.parser`. It finds copies, but not the same job done in two different ways: `number` and `field` from the story above are not in the list. Nobody drew lots for your modules, so a small chance shows that the owners differ, not why. And few modules cannot give a small chance: for two owners with three modules each, 1 in 10 is the best.

## Closest work

A search in December 2026 found small experiments with people, and none that deals the parts to AI agents by lot:

- Blatter, Gledhill, Krein and Knutson, [Impact of Communication Structure on System Design: Towards a Controlled Test of Conway's Law](https://doi.org/10.1109/RESER.2013.13) (2013), fixed how small teams of people may talk. No team reached the ideal design, but every design was closer to it than to the shape of its team. It was a pilot, too small for an answer. In the same workshop, de Santana and others [compared two teams at a university](https://doi.org/10.1109/RESER.2013.18).
- MacCormack, Baldwin and Rusnak, [Exploring the duality between product and organizational architectures](https://doi.org/10.1016/j.respol.2012.04.011) (2012), compare pairs of similar products from companies and from open source. People, no lottery.
- [foremain](https://github.com/dfarrel1/foremain/blob/main/docs/experiments.md) has a careful plan for the same question with AI agents: five ways to work, three of them teams (section 11). On 28 December 2026 its status was "designed, not built".
- [When Are Parallel Subagents Effective for Coding?](https://arxiv.org/abs/2611.33893) measures time, cost and tests, and finds that several agents write more files and shorter functions. It does not deal the parts by lot, and it does not compare the code of two agents with each other. [Do Coding Agents Reuse Existing Code or Reinvent the Wheel?](https://arxiv.org/abs/2609.35357) measures how one agent reuses old code.

The way to compare code in pieces is described in Schleimer, Wilkerson and Aiken, [Winnowing](https://doi.org/10.1145/872757.872770) (2003), who name Manber (1994) as the first. This project keeps every piece, they keep only some. Conway's text is [How Do Committees Invent?](https://www.melconway.com/Home/Committees_Paper.html) (1968).

## The data

- `data` has one packed file for each test: every program that counts, as the agents left it (only empty files got one comment line), and for each agent its task, what it said, its tool calls and their results. The user name, mail addresses and paths of the computer are replaced by `<user>`, `<email>`, `<path>` and `<folder>`. Thinking and system texts are not saved. Before each task Claude Code puts a note that a script wrote the text. It was the same for all agents and is not shown.
- `python -m team_shaped numbers` computes the first lines, the findings and the tables of this page again (as Markdown), `python -m tests.test_simpler table` the comparison of measures. Tests compare the tables and most numbers of this page with the data.
- `python -m team_shaped lottery httpfields 1` shows one lottery and the exact texts for its agents. With `--folder new` it also makes a folder for new agents. So you can repeat the test: give each text to a fresh agent, then run the `scan` command that it prints.
- [PLAN.md](PLAN.md) was committed before the runs, and its last part lists the changes. The proof is in the dates of Git: the author of a commit sets them, but they fit the times in the recordings. GitHub may show only the day of the upload, so the history until 29 December, 11:09 (UTC-5), is also here as one file: `git clone docs/history.bundle history`.
- Three programs did not count and were built again by new agents. In two of them an agent used a path outside its folder. In the third one an agent used a tool that the check for this cannot follow.

## What was not tested

- Large programs, other languages, models of other companies, and agents that send each other messages.
- The plan of a program. Conway wrote about the parts of a system and how they fit together. Here the parts were given, and each one does its own job. So this project tests only what the parts repeat and what they share.
- The clock alone. `queue` agents also read another sentence in their task ("Programmer 1 is finished" instead of "All 3 work at the same moment"). A hint from the 12 `notes` programs, seen after the runs: where an agent read code of a colleague (9 programs) the ratio is 1.3, where nobody did (3) it is 2.7.
- The agents ran inside Claude Code on 29 December 2026. Its settings could not be fixed.
- Whether a border is good or bad. One example for each module shows that the programs work in all five ways: 1,196 of 1,296 modules have an example that a program can check, and all but three give the right result (the three that lost `_files.py`, see above). Nobody measured which program is easier to change later.

## Tests

`python -m unittest discover -s tests` runs 109 tests in one to two minutes, with up to 650 MB of memory. GitHub runs them on Windows and Linux with Python 3.12 and 3.14, and all pass. One test needs Linux or macOS and is left out on Windows. macOS: not tested yet.

Claude (Opus 5.6) wrote the code, the tests and this page. Mel Goldstein set the goal and the rules. MIT licence.
