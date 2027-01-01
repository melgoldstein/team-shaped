"""Every number of the README, computed again from the programs in `data/`.

`row` measures one program and `summary` puts programs together. `readme_parts` writes what
the README shows, `details` writes docs/numbers.md. Tests compare both files with a fresh
computation.
"""

import ast
import functools
import json
import math
import re

from . import charts, lots, store
from .charts import mean
from .code import in_common, is_text, shared_helpers
from .lots import MODES

STAGES = {"open": "three open lists", "sealed-1": "first sealed list", "sealed-2": "second sealed list"}
WAYS = {
    "parallel": "three agents at the same moment",
    "queue": "three agents, one after the other",
    "notes": "three agents who must announce helpers",
    "base": "one agent writes helpers first, then three",
    "solo": "one agent alone",
}


def lines(package):
    """Lines of code, all laid out in the same way, without comments, docstrings and empty lines."""
    total = 0
    for tree in package.trees.values():
        bodies = [(node, node.body) for node in ast.walk(tree) if isinstance(getattr(node, "body", None), list)]
        for node, body in bodies:
            node.body = [n for n in body if not is_text(n)] or [ast.Pass()] * bool(body)
        total += sum(bool(line.strip()) for line in ast.unparse(tree).splitlines())
        for node, body in bodies:  # the tree is still needed: put the docstrings back
            node.body = body
    return total


def long_lines(text):
    """The lines that are long enough to recognise a file by them; line numbers of a tool are cut off."""
    cut = (re.sub(r"^\s*\d+[\t→]", "", line).strip() for line in text.splitlines())
    return {line for line in cut if len(line) >= 25}


def saw_colleagues(files, mode):
    """For each agent with a colleague at work or finished: did a tool ever show it three longer lines of their code?

    Their code is everything that they gave to a tool, so helper files count too, but not the list NOTES.md."""
    wrote, got = {}, {}
    for path in (p for p in files if p.startswith("agent-")):
        events, agent = store.events(files[path]), int(path[len("agent-") : -len(".jsonl")])
        wrote[agent] = long_lines("\n".join(str(v) for e in events for v in e.get("with", {}).values()))
        got[agent] = long_lines("\n".join(e.get("got", "") for e in events))
    for_all, out = wrote.pop(0, set()), []  # agent 0 of `base` writes the helpers that everybody should read
    for_all |= long_lines(files.get("NOTES.md", ""))
    for agent, mine in sorted(wrote.items()):
        if mode != "solo" and (mode, agent) != ("queue", 1):
            theirs = set().union(*(w for w in wrote.values() if w is not mine)) - mine - for_all
            out.append(len(theirs & got[agent]) >= 3)
    return out


def minutes(about):
    """How long the user waited: agents at the same moment count once, agents one after the other add up."""
    each = [a["seconds"] / 60 for a in about["agents"]]
    return {"queue": sum(each), "base": each[0] + max(each[1:], default=0)}.get(about["mode"], max(each))


def own_helper_files(package, chart):
    """How many agents have a helper file that all their modules import, and no module of another agent?"""
    modules = set(sum(chart, []))
    uses = {m: {source for source, _ in package.imports[m].values()} - modules - {""} for m in modules}
    others = [set().union(*(uses[m] for m in modules - set(hand))) for hand in chart]
    return sum(bool(set.intersection(*(uses[m] for m in hand)) - used) for hand, used in zip(chart, others))


def row(program, files):
    """Everything that is measured about one program, from its files."""
    about = json.loads(files["package.json"])
    package, chart = store.package(files), about["chart"]
    owner = {m: i for i, hand in enumerate(chart) for m in hand}
    common = in_common(package, owner)
    same, other = charts.same_and_other(common, chart)
    sizes = [len(hand) for hand in chart]
    own = in_common(package, owner, imports=False)  # the same, but from the modules' own files only
    demanded = in_common(package, owner, only=lots.read_family(package.name).demanded())
    guess = charts.read(common, sizes)
    helpers = shared_helpers(package, owner)
    return {
        **{k: about[k] for k in ("family", "draw", "mode", "model", "chart")},
        "id": program,
        "runs": len(about["agents"]),
        "tokens": sum(a["output_tokens"] for a in about["agents"]),
        "common": common,
        "same": same,
        "other": other,
        "gap": same - other,
        "guess": guess,
        "right": charts.teams_right(guess, chart),
        "own": charts.same_and_other(own, chart),
        "demanded": charts.same_and_other(demanded, chart),
        "right_own": charts.teams_right(charts.read(own, sizes), chart),
        "helper_files": len(package.trees) - len(owner) - 1,  # one is __init__.py
        "boxes": own_helper_files(package, chart),
        "helpers": helpers,
        "across": sum(how == "imported" and owner[a] != owner[b] for a, b, _, _, how in helpers),
        "missing": package.missing(),
        "lines": lines(package),
        "minutes": minutes(about),
        "saw": saw_colleagues(files, about["mode"]),
    }


@functools.cache
def rows(stage):
    """All programs of one stage, measured now, from their files."""
    return [row(program, files) for program, files in sorted(store.programs(stage).items())]


def everything():
    return {stage: rows(stage) for stage in STAGES}


def times(pairs):
    """How many times as much code do two modules of the same agent have in common? 1.0: no trace of the team.

    Infinite when only modules of the same agent have code in common, and "not a number" when no two modules have."""
    same, other = map(sum, zip(*pairs))
    return same / other if other else math.inf if same else math.nan


def summary(some, chance=True):
    gaps, pairs, draws = [r["gap"] for r in some], [(r["same"], r["other"]) for r in some], [lot(r) for r in some]
    saw = [s for r in some for s in r["saw"]]
    return {
        "packages": len(some),
        "runs": sum(r["runs"] for r in some),
        "same": mean(r["same"] for r in some),
        "other": mean(r["other"] for r in some),
        "gap": mean(gaps),
        "gap_range": charts.interval(gaps, draws),
        "times": times(pairs),
        "times_range": charts.interval_of_ratio(*zip(*pairs), draws),
        "chance": float(charts.chance([(r["common"], r["chart"]) for r in some])) if chance else None,
        "right": sum(r["right"] for r in some),
        "right_own": sum(r["right_own"] for r in some),
        "times_demanded": times([r["demanded"] for r in some]),
        "boxes": sum(r["boxes"] for r in some),
        "with_helper_files": sum(r["helper_files"] > 0 for r in some),
        "teams": 3 * len(some),
        "luck": 3 * len(some) / 28,
        "lines": mean(r["lines"] for r in some),
        "tokens": mean(r["tokens"] for r in some),
        "minutes": mean(r["minutes"] for r in some),
        "saw": sum(saw),
        "could_see": len(saw),
        "across": sum(r["across"] > 0 for r in some),
    }


def lot(r):
    return r["family"], r["draw"]


def groups(every, *keys):
    """The packages, sorted into groups: groups(rows, "mode", "model")."""
    out = {}
    for r in sorted(every, key=lambda r: (MODES.index(r["mode"]), r["model"], r["family"])):
        out.setdefault(tuple(r[k] for k in keys), []).append(r)
    return out


def percent(x):
    return f"{100 * x:.0f}%"


def points(x):
    return f"{100 * x:+.0f}".replace("+0", "0").replace("-0", "0")


def one_in(chance):
    """A chance in words: 0.0004 -> '1 in 2,500'."""
    if chance > 0.01:
        return f"{chance:.2f}"
    n = 1 / chance
    return f"1 in {float(f'{n:.2g}'):,.0f}" if n < 1e6 else f"less than 1 in {10 ** min(9, len(str(int(n))) - 1):,}"


def equal_draws(every, ways):
    """Only the draws that were given to all these ways of working, so that sizes and times can be compared."""
    have = {}
    for r in every:
        have.setdefault((*lot(r), r["model"]), set()).add(r["mode"])
    return [r for r in every if r["mode"] in ways and have[(*lot(r), r["model"])] >= set(ways)]


def by_way(some):
    return {way: summary(g) for (way,), g in groups(some, "mode").items()}


def table(head, lines):
    return "\n".join("| " + " | ".join(cells) + " |" for cells in [head, ["---"] * len(head), *lines])


def ratio(s):
    return f"**{s['times']:.2f}** ({s['times_range'][0]:.2f} to {s['times_range'][1]:.2f})"


def trace(found):
    """The main table: the trace of the team in every stage. `found`: {stage: {way: summary}}."""
    lines = [
        [f"`{way}`: {WAYS[way]}"]
        + [
            f"{ratio(s[way])}<br>{s[way]['right']} of {s[way]['teams']} agents" if way in s else "not tested"
            for s in found.values()
        ]
        for way in MODES
    ]
    return table(["Way to work", *STAGES.values()], lines)


COMPARED = ("parallel", "queue", "base", "solo")


def costs(cost):
    """What the ways cost, on the draws that all four of them got. `cost`: {way: summary}."""
    return table(
        ["Way to work", "programs", "minutes of work", "tokens written", "lines of code"],
        [
            [f"`{way}`", str(s["packages"]), f"{s['minutes']:.1f}", f"{s['tokens']:,.0f}", f"{s['lines']:.0f}"]
            for way, s in cost.items()
        ],
    )


def marks(stage, s):
    """The pass marks of a sealed stage, fixed in PLAN.md before its runs: (text, what came out, passed)."""
    team, alone = s["parallel"], s["solo"]
    if stage == "sealed-1":
        half, queue, base = team["gap"] / 2, s["queue"]["gap"], s["base"]["gap"]
        return [
            (
                "**The law:** the gap of `parallel` is at least 5 points, its chance at most 1 in 1,000",
                f"{100 * team['gap']:.1f} points, {one_in(team['chance'])}",
                team["gap"] >= 0.05 and team["chance"] <= 0.001,
            ),
            (
                "**The control:** the gap of `solo` lies between -5 and +5 points",
                f"{100 * alone['gap']:.1f} points",
                abs(alone["gap"]) <= 0.05,
            ),
            (
                "**The clock:** the gap of `queue` is at most half the gap of `parallel`",
                f"{100 * queue:.1f} points",
                queue <= half,
            ),
            (
                "**The repair** (its name in the plan; it only hides the border)**:** the gap of `base` is at most "
                "half the gap of `parallel`",
                f"{100 * base:.1f} points",
                base <= half,
            ),
        ]
    return [
        (
            "**The law, as a ratio:** in `parallel`, two modules of the same agent have at least 1.5 times as much "
            "code in common, the chance is at most 1 in 1,000, and at least 9 of 36 agents are found",
            f"{team['times']:.1f} times, {one_in(team['chance'])}, {team['right']} of {team['teams']} agents",
            team["times"] >= 1.5 and team["chance"] <= 0.001 and team["right"] >= 9,
        ),
        (
            "**The control:** in `solo` the ratio lies between 0.8 and 1.25, and at most 4 of 36 agents are found",
            f"{alone['times']:.1f} times, {alone['right']} of {alone['teams']} agents",
            0.8 <= alone["times"] <= 1.25 and alone["right"] <= 4,
        ),
    ]


def marks_table(stage, s):
    head = [f"{STAGES[stage].capitalize()}: fixed before the runs", "What came out", "Passed?"]
    return table(head, [[text, result, "yes" if passed else "**no**"] for text, result, passed in marks(stage, s)])


def answer(found):
    """The first lines of the README."""
    first, last = found["sealed-1"], found["sealed-2"]
    team, before, early = last["parallel"], first["parallel"], found["open"]["parallel"]
    assert f"{early['times']:.1f}" == f"{before['times']:.1f}" and team["times"] > early["times"]
    (_, _, first_mark), *others = marks("sealed-1", first)
    assert not first_mark and all(passed for _, _, passed in others)  # the text below says so
    return (
        f"**Yes.** Two modules by the same agent have **{team['times']:.1f} times** as much code in common as two "
        f"modules by different agents. The main reason is simple: {team['boxes']} of these {team['teams']} agents "
        "wrote a helper file of their own, so the import lines alone nearly show the team. A small program gets only "
        "the finished code, knows that three agents wrote three modules each, and "
        f"finds the modules of **{team['right']} of {team['teams']} agents**. Guessing finds "
        f"about {team['luck']:.0f}. When one agent writes everything, the same lottery gives "
        f"{last['solo']['times']:.1f} times.\n\n"
        "This is the last and clearest of three tests. In the two before, the program found "
        f"{early['right']} of {early['teams']} and {before['right']} of {before['teams']} agents, with "
        f"{early['times']:.1f} times as much code in common in both. **The second one missed the mark that was fixed "
        "before it:** the code in common had to differ by 5 percentage points or more, and it differed by "
        f"{100 * before['gap']:.1f}. For this case [the plan](PLAN.md) says: \"Conway's law was not found in these "
        'teams." [More about the marks](#the-marks-that-were-fixed-before).'
    )


def in_short(stages):
    """The main result for the terminal."""
    lines = ["Three agents at the same moment, and what the program found from the code alone:"]
    for stage, some in stages.items():
        s = summary([r for r in some if r["mode"] == "parallel"], chance=False)
        lines.append(
            f"  {STAGES[stage]}: the modules of {s['right']} of {s['teams']} agents. Two modules by the same agent "
            f"have {s['times']:.1f} times as much code in common."
        )
    return "\n".join(lines)


def headline(found, stages):
    """The results in short."""
    first, every = found["sealed-1"], [s["parallel"] for s in found.values()]
    base, last = [found["open"]["base"], first["base"]], found["sealed-2"]["parallel"]
    team, alone = ([f"{s[way]['times_demanded']:.1f}" for s in found.values()] for way in ("parallel", "solo"))
    notes = by_way(equal_draws(stages["open"], ("parallel", "notes")))
    rows_of_teams = [r for some in stages.values() for r in some if r["mode"] == "parallel"]
    lists = sorted((summary(g, chance=False)["times"], *name) for name, g in groups(rows_of_teams, "family").items())
    early = groups([r for r in rows_of_teams if r not in stages["sealed-2"]], "model")
    haiku, sonnet = (summary(early[name,], chance=False) for name in ("haiku", "sonnet"))
    haiku_own = sum(
        r["right_own"] for some in stages.values() for r in some if (r["mode"], r["model"]) == ("base", "haiku")
    )

    def total(some, key):
        return sum(s[key] for s in some)

    lines = [
        "**It is not luck.** In each of the three tests, the chance that the lottery alone gives such a difference is "
        f"{one_in(max(s['chance'] for s in every))}.",
        f"**The trace is in two places.** In helper functions: in the last test {last['boxes']} of {last['teams']} "
        "agents even wrote a helper file of their own, and without these files the program finds only "
        f"{last['right_own']} of {last['teams']}. And in the functions that every module must have, such as `parse` "
        f"and `build`: they alone give {team[0]}, {team[1]} and {team[2]} times in the three tests, and {alone[0]}, "
        f"{alone[1]} and {alone[2]} for one agent alone.",
        "**It nearly goes away when the agents work one after the other.** On the same list of modules the ratio "
        f"falls from {first['parallel']['times']:.2f} to {first['queue']['times']:.2f}. The price is time: "
        f"{first['queue']['minutes']:.1f} instead of {first['parallel']['minutes']:.1f} minutes there. The agents "
        f"of `parallel` may read each other's files too, but only {total(every, 'saw')} of "
        f"{total(every, 'could_see')} did.",
        "**A shared file for notes helps only in part.** When the agents announce their helpers there, the ratio falls "
        f"from {notes['parallel']['times']:.2f} to {notes['notes']['times']:.2f} on the same lotteries, but the "
        f"program still finds {notes['notes']['right']} of {notes['notes']['teams']} agents instead of "
        f"{notes['parallel']['right']}.",
        "**Shared helper functions hide it, they do not remove it.** When one more agent writes them first, the "
        f"ratio falls to {first['base']['times']:.2f}. But in the files that each agent wrote alone, the program "
        f"still finds {total(base, 'right_own')} of {total(base, 'teams')} agents (by luck: "
        f"{total(base, 'luck'):.1f}), {haiku_own} of them Haiku agents.",
        f"**It is not always this clear.** The ratio goes from {lists[0][0]:.1f} (`{lists[0][1]}`) to "
        f"{lists[-1][0]:.1f} (`{lists[-1][1]}`). Before the last test, the program found {haiku['right']} of "
        f"{haiku['teams']} Haiku agents, but only {sonnet['right']} of {sonnet['teams']} Sonnet agents.",
    ]
    return "\n".join(f"- {line}" for line in lines)


def why_two(found):
    """What is known about the missed mark."""
    team, alone = found["sealed-1"]["parallel"], found["sealed-1"]["solo"]
    assert team["with_helper_files"] == 0
    return (
        "Why a second sealed test? The first mark was written in points, and that was a bad choice. On the headers of "
        f"binary files none of the {team['teams']} agents who worked at the same moment wrote a helper file, so even "
        f"their own modules had only {percent(team['same'])} in common. With these "
        f"{percent(team['same'])} a gap of 5 points needs a ratio of "
        f"{team['same'] / (team['same'] - 0.05):.1f}. One agent alone wrote a helper file in "
        f"{alone['with_helper_files']} of {alone['packages']} programs and had {percent(alone['same'])}. Why the teams "
        "did not is not known. Their ratio was as large as on the open lists. But a mark may not be changed after the "
        "test, so the ratio got a new list, new agents and its own marks."
    )


def looked(some):
    """What the `notes` programs say about reading the code of a colleague."""
    notes = [r for r in some if r["mode"] == "notes"]
    yes, no = ([r for r in notes if any(r["saw"]) == saw] for saw in (True, False))
    return (
        f"A hint from the {len(notes)} `notes` programs, seen after the runs: where an agent read code of a colleague "
        f"({len(yes)} programs) the ratio is {summary(yes, chance=False)['times']:.1f}, where nobody did ({len(no)}) "
        f"it is {summary(no, chance=False)['times']:.1f}."
    )


def details(stages):
    """Everything that is too much for the README."""
    out = [
        "# All numbers\n\nWritten by `python -m team_shaped numbers --out docs/numbers.md`. The intervals of rows with "
        "two or three lots are very wide, because so few lots say little. For the chance the gaps are rounded to 0.01 "
        "points, so its last digit can be off by one. In `base` every agent read the helper file that was there "
        "before; only the files of the other two count as a colleague's code. A helper file counts as an own one when "
        "all three modules of the agent and no others import it.\n"
    ]
    head = ["", "programs (agents)", "same agent", "different agents", "gap in points (95%)", "times as much (95%)"]
    head += [
        "chance of the gap",
        "agents found (by luck)",
        "from own files only",
        "agents with an own helper file",
        "times as much in the demanded functions",
        "saw a colleague's code",
        "two agents use one helper",
        "lines",
    ]
    for stage, some in stages.items():
        lines = []
        for keys in (("mode",), ("mode", "model"), ("mode", "family")):
            if len(keys) == 1 or len({r[keys[1]] for r in some}) > 1:
                for name, group in groups(some, *keys).items():
                    s = summary(group)
                    low, high = map(points, s["gap_range"])
                    lines.append(
                        [" ".join(name) if len(keys) > 1 else f"**{name[0]}**", f"{s['packages']} ({s['runs']})"]
                        + [percent(s["same"]), percent(s["other"]), f"{points(s['gap'])} ({low} to {high})", ratio(s)]
                        + [one_in(s["chance"]), f"{s['right']} of {s['teams']} ({s['luck']:.1f})", f"{s['right_own']}"]
                        + [f"{s['boxes']}" if s["could_see"] else "-", f"{s['times_demanded']:.2f}"]
                        + [f"{s['saw']} of {s['could_see']} agents" if s["could_see"] else "-"]
                        + [f"{s['across']} of {s['packages']}" if s["could_see"] else "-", f"{s['lines']:.0f}"]
                    )
        out.append(f"## {STAGES[stage].capitalize()}\n\n{table(head, lines)}\n")
        for r in some:
            if r["missing"]:
                gone = "; ".join(f"`{module}` needs {', '.join(names)}" for module, names in r["missing"].items())
                out.append(f"Cannot start: `{r['id']}`. These names are gone: {gone}.\n")
    return "\n".join(out)


def readme_parts(stages):
    """Every text of the README that holds results."""
    found = {stage: by_way(some) for stage, some in stages.items()}
    cost = by_way(equal_draws(stages["open"] + stages["sealed-1"], COMPARED))
    sealed = [marks_table(stage, found[stage]) for stage in ("sealed-1", "sealed-2")]
    return [
        answer(found),
        headline(found, stages),
        trace(found),
        costs(cost),
        *sealed,
        why_two(found),
        looked(stages["open"]),
    ]
