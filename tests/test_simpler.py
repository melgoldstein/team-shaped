"""Does the result depend on the measure? Other measures, most of them simpler, get the same programs.

`python -m tests.test_simpler table` prints the tables of the README and of docs/measures.md.
"""

import ast
import functools
import io
import itertools
import math
import sys
import tokenize
import unittest

from team_shaped import charts, lots, numbers, store
from team_shaped.code import Package, in_common, pieces

README = (lots.ROOT / "README.md").read_text(encoding="utf-8")

LAYOUT = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER}


def other_length(package, modules, length):
    """The measure of this project with shorter or longer pieces."""
    code = {(m, name): pieces(node, length) for m, defs in package.defs.items() for name, node in defs.items()}
    return {m: set().union(*(code.get(d, ()) for d in package.reach(m))) for m in modules}


def imports_only(package, modules):
    """Only helpers that both modules import: the same definition, no copies."""
    return {m: {(d, p) for d in package.reach(m) for p in package.pieces_of(d)} for m in modules}


def files(package, module):
    """The file of a module and every file of the package that it imports, also through other files."""
    todo, found, name = [module], [], package.name
    while todo:
        file = todo.pop()
        if file in found or file not in package.trees:
            continue
        found.append(file)
        for node in ast.walk(package.trees[file]):
            if isinstance(node, ast.Import):
                todo += [a.name.split(".")[1] for a in node.names if a.name.startswith(name + ".")]
            elif isinstance(node, ast.ImportFrom) and (node.level or f"{node.module}.".startswith(name + ".")):
                inside = (node.module or "").removeprefix(name).strip(".")
                todo += [inside] if inside else [a.name for a in node.names]
    return found


@functools.cache
def runs_of_words(source, length):
    words = tokenize.generate_tokens(io.StringIO(source.decode("utf-8-sig")).readline)
    words = [w.string for w in words if w.type not in LAYOUT]
    return {tuple(words[i : i + length]) for i in range(len(words) - length + 1)}


def copied_text(package, modules, length=12, imported=False):
    """The rule of a copy finder: so many words in a row are the same, names too."""
    of = {m: files(package, m) if imported else [m] for m in modules}
    return {m: set().union(*(runs_of_words(package.files[f"{f}.py"], length) for f in of[m])) for m in modules}


@functools.cache
def package_of(program):
    return store.package({name: files for s in numbers.STAGES for name, files in store.programs(s).items()}[program])


def compare(measure, r):
    """One program with another measure: code in common for the same agent, for different agents, and agents found."""
    code = measure(package_of(r["id"]), sum(r["chart"], []))
    pairs = itertools.combinations(sorted(code), 2)
    common = {(a, b): len(code[a] & code[b]) / max(1, min(len(code[a]), len(code[b]))) for a, b in pairs}
    gaps = {chart: charts.gap(common, chart) for chart in charts.all_charts(sorted(code), [3, 3, 3])}
    best = [chart for chart, gap in gaps.items() if gap > max(gaps.values()) - 1e-12]
    right = numbers.mean(charts.teams_right(chart, r["chart"]) for chart in best)  # some measures often have a tie
    return *charts.same_and_other(common, r["chart"]), right


THIS = "this measure: pieces of 12 words"
IMPORTS = "only helpers that both modules import"
SIMPLE = "same text: 12 words in a row, also in the files that a module imports"
MEASURES = {
    THIS: lambda r: (r["same"], r["other"], r["right"]),
    "the same with pieces of 8 words": functools.partial(compare, functools.partial(other_length, length=8)),
    "the same with pieces of 20 words": functools.partial(compare, functools.partial(other_length, length=20)),
    IMPORTS: functools.partial(compare, imports_only),
    "same text: 50 words in a row": functools.partial(compare, functools.partial(copied_text, length=50)),
    "same text: 12 words in a row": functools.partial(compare, copied_text),
    SIMPLE: functools.partial(compare, functools.partial(copied_text, imported=True)),
}


@functools.cache
def compared():
    """{measure: {way: for each test (agents found, times as much code in common)}}."""
    out = {name: {} for name in MEASURES}
    for name, way in itertools.product(MEASURES, lots.MODES):
        tests = [[MEASURES[name](r) for r in some if r["mode"] == way] for some in numbers.everything().values()]
        out[name][way] = [
            (sum(n for *_, n in found), numbers.times([(same, other) for same, other, _ in found]) if found else 0)
            for found in tests
        ]
    return out


def tables():
    """The short table of the README and the long one of docs/measures.md."""
    agents = {
        way: [3 * sum(r["mode"] == way for r in some) for some in numbers.everything().values()] for way in lots.MODES
    }

    def short_form(count):
        return f"{count:.1f}".removesuffix(".0")

    def words(ways):
        shown = ("nothing" if math.isnan(t) else "all" if math.isinf(t) else f"{t:.1f}" for _, t in ways["parallel"])
        return ", ".join(shown)

    head = ["Agents found by", *(f"`{way}`" for way in lots.MODES), "times as much in `parallel`"]
    long = [
        [
            name,
            *(f"{short_form(sum(n for n, _ in ways[way]))} of {sum(agents[way])}" for way in lots.MODES),
            words(ways),
        ]
        for name, ways in compared().items()
    ]
    long.append(["guessing", *(f"{sum(n) / 28:.1f}" for n in agents.values()), "1.0"])
    short = [
        [name, *(f"{short_form(n)} of {of}" for (n, _), of in zip(ways["parallel"], agents["parallel"])), words(ways)]
        for name, ways in compared().items()
    ]
    short.append(["guessing", *(f"{n / 28:.1f}" for n in agents["parallel"]), "1.0"])
    tests = ["Agents of `parallel` found by", *numbers.STAGES.values(), "times as much"]
    return numbers.table(tests, short), numbers.table(head, long)


def in_words():
    """The two things that the README says about the best of the other measures."""
    total = {name: sum(n for n, _ in ways["parallel"]) for name, ways in compared().items()}
    ratios = [t for _, t in compared()[SIMPLE]["parallel"]]
    return (
        f"finds {total[SIMPLE]:.0f} of 126 agents instead of {total[THIS]}",
        "the ratio is {:.1f}, {:.1f} and {:.1f}".format(*ratios),
    )


class Simpler(unittest.TestCase):
    def test_the_readme_says_what_the_other_measures_find(self):
        short, long = tables()
        total = {name: sum(n for n, _ in ways["parallel"]) for name, ways in compared().items()}
        self.assertEqual(max(total, key=total.get), SIMPLE)  # a simpler rule finds more, and the README must say so
        self.assertEqual(sum(n > total[THIS] for n in total.values()), 3)
        self.assertIn("Three of the six find more agents than the first line", README)
        for words in (short, *in_words()):
            self.assertTrue(words in README, words)
        self.assertTrue(long in (lots.ROOT / "docs" / "measures.md").read_text(encoding="utf-8"), long)

    def test_with_shorter_pieces_the_missed_mark_would_be_passed(self):
        measure = next(MEASURES[name] for name in MEASURES if "pieces of 8 words" in name)
        both = [measure(r) for r in numbers.everything()["sealed-1"] if r["mode"] == "parallel"]
        gap = 100 * numbers.mean(same - other for same, other, _ in both)
        self.assertIn(f"with pieces of 8 words instead of 12 the gap is {gap:.1f} points", README)

    def test_the_minutes_of_one_agent_alone(self):
        found = sum((numbers.everything()[stage] for stage in ("open", "sealed-1")), [])
        cost = numbers.by_way(numbers.equal_draws(found, numbers.COMPARED))
        solo, team = (f"{cost[way]['minutes']:.1f}" for way in ("solo", "parallel"))
        self.assertIn(f"it takes {solo} minutes, and three agents at the same moment take {team}.", README)

    def test_every_measure_shows_the_team_with_one_exception(self):
        """In the first sealed test nobody wrote a helper file, so import lines have nothing to show there."""
        for name, ways in compared().items():
            for stage, (_, times) in zip(numbers.STAGES, ways["parallel"]):
                if (name, stage) == (IMPORTS, "sealed-1"):
                    self.assertTrue(math.isnan(times))
                else:
                    self.assertGreater(times, 1.5, (name, stage))
            self.assertGreater(sum(n for n, _ in ways["parallel"]), 4 * sum(n for n, _ in ways["solo"]), name)

    def test_each_one_sees_only_its_part(self):
        body = "def {}(x):\n    return [{} * 7 for {} in range(x) if {} % 3 == 1 and {} != 5 or {} > 10 and {} < 99]\n"
        same, renamed = body.format("f", *"iiiiii"), body.format("g", *"kkkkkk")
        user = "from .{} import f\n\n\ndef {}(x):\n    return f(x)\n"
        files = {"helper": same, "a": user.format("helper", "a"), "b": user.format("helper", "b")}  # both import it
        files |= {"c": same * 2, "d": same * 2, "e": renamed * 2}  # d has a copy, e one with other names
        package = Package("pkg", {f"{name}.py": text.encode() for name, text in files.items()})
        for (a, b), sees in {("a", "b"): "imports text", ("c", "d"): "own copied text", ("c", "e"): "own"}.items():
            self.assertGreater(in_common(package, [a, b])[a, b], 0)
            self.assertEqual(in_common(package, [a, b], imports=False)[a, b] > 0, "own" in sees, (a, b))
            everywhere = functools.partial(copied_text, imported=True)
            for name, measure in {"imports": imports_only, "copied": copied_text, "text": everywhere}.items():
                code = measure(package, [a, b])
                self.assertEqual(bool(code[a] & code[b]), name in sees, (a, b, name))


if __name__ == "__main__":
    if sys.argv[1:] == ["table"]:
        print("\n\n".join(tables()))
    else:
        unittest.main()
