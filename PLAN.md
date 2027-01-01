# The plan, written before the runs

Written on 2026-12-29, before the first run that counts. Changes after that are listed at the end, with date and reason.

## The question

Melvin Conway wrote in 1968 that a system copies the structure of the organisation that built it. So far this was only observed in companies. Nobody there draws lots for who builds which part, so nobody can tell cause from habit: perhaps people who work together simply get the parts that belong together. A team of AI agents can be put together by lot.

## The experiment

- A **family** is a list of small modules that follow a public standard: 18 HTTP header fields, 17 text tools of POSIX, 19 identification numbers with a check digit. A fourth family is sealed: a helper agent wrote it, and nobody reads it before the last test.
- A **draw** takes nine modules of one family by lot and deals them to three agents, three for each. `team_shaped/lots.py` makes the draws from fixed seeds.
- The same draw is given to teams that work in different ways:
  - `parallel`: three agents at the same moment in one folder. Everybody can read everything.
  - `queue`: the same three, one after the other.
  - `notes`: at the same moment, but they must announce every helper function in a shared file.
  - `base`: one more agent first writes the common helper functions, then the three start.
  - `solo`: one agent writes all nine modules. The chart is drawn, but nobody hears about it. It means nothing, so the program must find nothing.
- Models: Claude Haiku 5.5 and Claude Sonnet 5.6, as fresh subagents inside Claude Code. The settings cannot be fixed there.

## The measure

How much code do two modules have in common? All code that a module reaches inside the package counts, also in other files. So an imported helper counts, and a copied helper counts too. **Gap** = average for pairs of modules by the same agent, minus average for pairs by different agents. The chance value is exact: all 280 ways to deal nine modules to three agents are tried, for every package.

## Stage 1, open

3 families, 2 models. `parallel`: draws 1 to 3, 18 packages, 54 runs. `queue`, `notes`, `base`: draws 1 and 2, 12 packages each, 36, 36 and 48 runs. `solo`: draws 1 to 3, 18 packages, 18 runs. These packages may be used to improve the measure. Numbers from them are marked as open.

## Stage 2, sealed

This part was written on 2026-12-29 after stage 1 and before the first run of stage 2. From this commit on the measure is frozen.

The sealed family is called `binheads`: 18 modules that read and write the headers of binary file formats. The subject was drawn by lot from five. A helper agent wrote the list. Nobody who works on the measure has read it; a program checked its form. The file comes into the repository after the last run. Its SHA-256 is

`507ac0859b5a4f57b5c3767b446a62eaf9e16f0fc4140f8ce5e9cb13e1e09323`

The runs: draws 1 to 6, two models, four ways to work.

| Way | programs | agents |
|---|---|---|
| `parallel` | 12 | 36 |
| `queue` | 12 | 36 |
| `base` | 12 | 48 |
| `solo` | 12 | 12 |

`notes` is not tested again. In stage 1 it was the weaker one of the two repairs.

The pass marks (`marks` in `team_shaped/numbers.py` computes them):

1. **The law:** the gap of `parallel` is at least 5 points, and the exact chance of such a gap by luck is at most 1 in 1,000. If not, Conway's law was not found in these teams, and the first screen of the README says so.
2. **The control:** the gap of `solo` lies between -5 and +5 points. If not, the measure sees teams where no team is, and no other result counts.
3. **The clock:** the gap of `queue` is at most half the gap of `parallel`. If not, it is wrong to say that the border comes from working at the same moment.
4. **The repair:** the gap of `base` is at most half the gap of `parallel`. If not, the README may not recommend it.

**What came out** (added after the runs, 2026-12-29): the first mark was missed. The gap was 4.4 points, not 5, with a chance below 1 in 1,000,000,000. The other three marks were passed. One program was built again, because its agent used a tool that the check for "left its folder" cannot follow.

## Stage 3, sealed again

This part was written on 2026-12-29 after stage 2 and before the first run of stage 3.

Points were a bad mark: they depend on how much code the modules can share at all. In the header family of stage 2 even modules by one agent share little. But the ratio was the same: two modules of the same agent had 2.6 times as much code in common as two modules of different agents, in stage 1 and in stage 2. A mark may not be changed after the test. So the ratio gets its own test with a new list and new agents, and the missed mark stays on the first screen of the README. The measure itself does not change.

The new family is called `dnsrecords`: DNS records in their text form. The subject was drawn by lot from the four that were left. Again a helper agent wrote the list, and nobody who works on the measure has read it. Its SHA-256 is

`9bc60d9d7a02a4d7ee14254785d7dc6043612c86df318011f492b3aed061facb`

The runs: draws 1 to 6, two models, `parallel` (12 programs, 36 agents) and `solo` (12 programs, 12 agents). `queue` and `base` passed their marks in stage 2 and are not tested again.

The pass marks:

1. **The law, as a ratio:** in `parallel`, two modules of the same agent have at least 1.5 times as much code in common as two modules of different agents, the exact chance of the gap is at most 1 in 1,000, and at least 9 of the 36 teams are read from the code (guessing finds about 1). If one of these three fails, the README says on its first screen that the trace of the team was not confirmed.
2. **The control:** in `solo` the ratio lies between 0.8 and 1.25, and at most 4 of the 36 teams are read.

There is no fourth stage. Whatever comes out here is the result.

**What came out** (added after the runs, 2026-12-29): both marks were passed. In `parallel` the ratio was 5.2, with a chance below 1 in 1,000,000,000, and all 36 of 36 teams were read. In `solo` the ratio was 1.0, and 2 of 36 teams were read. All 24 programs counted at the first try.

## Runs that do not count

A run that wrote or read outside its folder, used the internet, or stopped with an error. If one run of a package does not count, the whole package is built again with new agents. The number of such cases is reported.

## Changes

- Before this plan there was a pilot with 4 programs and 12 agents. Its measure counted only imports, so it was blind for copied helpers. That led to the measure above. The pilot also showed agents that wrote test files outside their folder; since then the task names a folder `tmp` for them. Pilot runs are not in the data.
- 2026-12-29, stage 1: a piece has 12 words. 8 and 20 words, a weight for rare pieces, and leaving out pieces that other programs have too were tried on the open packages. None was clearly better, so the plain version stayed.
- 2026-12-29, stage 1: Haiku and Sonnet teams get the same draws. At first they counted as independent cases. That was wrong, because a lucky lot helps both. Now the exact chance and the interval deal and draw whole lots.
- 2026-12-29, during stage 3: the program can also look only at the file that belongs to a module, and follow no import. This was added after stage 2, so it has no pass mark. It showed that `base` passed its mark, but does not remove the border: in the files that the agents wrote alone, the teams can still be read. That is why the README does not call `base` a repair.
- 2026-12-29, during stage 3: a comparison with simpler measures (`tests/test_simpler.py`), also without a pass mark. It was written while the last agents of stage 3 were at work, and critics added the best rule after the runs.
- 2026-12-29, after the freeze: `code.py` and `charts.py` changed several more times: to be faster, for rare ways to import that no program here uses, for files with other encodings, for the packed files, and to look only at some functions. `git log -- team_shaped/code.py` shows every change. The frozen version (commit 74a969c) and the present one give exactly the same values for all 144 programs. A test compares them with a checksum.
- 2026-12-29, after the first critics: for the exact chance the gaps are rounded to 0.01 points and no longer to 0.1. That moved the last digit of some chances, for example 1 in 340 to 1 in 370 for `base` in stage 2. No mark changed.
- 2026-12-29, after all runs: the 2,124 small files of the three tests were packed into three files (`data/*.jsonl`), and no byte of them changed. The time of each commit up to this point is in `docs/history.bundle`.

After the runs, fresh critics looked for mistakes. This is what they found in the plan and in the counting:

- The first page of the README did not say what stage 2 promised for a missed first mark. Now it does.
- The question says that Conway's law "was only observed in companies". That is wrong. There were two small studies with teams of people in 2013. The README names them.
- Stage 3 says that on the headers of binary files "even modules by one agent share little". That is true for agents at the same moment (7%), but one agent alone had 26%. The second round of critics found the difference: none of the 36 agents at the same moment wrote a helper file, but one agent alone did in 11 of 12 programs. Why they did not is not known.
- With pieces of 8 and 20 words the ratio of the last test is 3.4 and 10.4 instead of 5.2. All 36 agents are found each time. The missed mark of stage 2 depends on this choice: its gap is 5.9 points with 8 words (that would have passed), 4.4 with 12, and 3.0 with 20.
- The 95% intervals came from drawing the lots again (bootstrap). With six lots this holds the true value in only about 85 of 100 cases. Now they use Student's t.
- The check that every agent got exactly its task compared only the first 200 letters. Now it compares the whole text. All 372 recordings passed it again.
- The check for "left its folder" did not see some absolute paths. Now it does. All 372 recordings passed it again.
- When the text of stage 2 was committed, the last agent of stage 1 was still at work, for 17 more seconds. Its program was not used for the marks.
- Nobody could check how the sealed lists were made. Now [docs/orders.md](docs/orders.md) holds the five subjects, the two lots and the two orders for the helper agents.
- The strong result of stage 3 has a simple reason: 33 of the 36 agents wrote a helper file of their own. The import lines alone find 34 of 36 agents there, but only 1.3 of 36 in stage 2, which is guessing. The README says so now.
- The trace is not only in helper functions. The functions that every module must have show it too: they alone give 2.3, 2.1 and 2.2 times in the three stages (one agent alone: 0.9, 0.9 and 1.0). This was computed after the runs.
- The import lines alone show nothing in stage 2, because no agent of `parallel` wrote a helper file. A table had shown "0 divided by 0" as a strong trace.
- The control could hardly be missed. The modules of a `solo` program are dealt by a lottery that nobody hears of, so every measure gives about 0 points and a ratio of about 1.0. It is a check for mistakes in the program, no more.
- The ratio was called "the same in stage 1 and in stage 2". That is true for the average of the three open lists. For each list alone it was 3.6, 1.8 and 4.3.
- 2026-12-31: `code.py` changed again, for `scan` on other packages: folders without `__init__.py`, a helper with the name of its file, an import with `None` as a way out, and the names of fields and of lists of choices in a class. The values of all 144 programs are still exactly the frozen ones (a test compares them).
