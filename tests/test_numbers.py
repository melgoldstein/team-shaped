"""The marks must be the ones of the plan, a bad result must miss them, and the README must tell the truth."""

import hashlib
import re
import unittest

from team_shaped import lots, numbers

README, PLAN = ((lots.ROOT / name).read_text(encoding="utf-8") for name in ("README.md", "PLAN.md"))


def result(gap=0.0, times=1.0, chance=1.0, right=0):
    return {"gap": gap, "times": times, "chance": chance, "right": right, "teams": 36}


GOOD = {
    "sealed-1": {
        "parallel": result(gap=0.05, chance=0.001),
        "queue": result(gap=0.025),
        "base": result(gap=0.025),
        "solo": result(gap=-0.05),
    },
    "sealed-2": {"parallel": result(times=1.5, chance=0.001, right=9), "solo": result(times=1.25, right=4)},
}


def passed(stage, **change):
    some = {way: dict(s) for way, s in GOOD[stage].items()}
    for way, values in change.items():
        some[way] |= values
    return [ok for _, _, ok in numbers.marks(stage, some)]


class Frozen(unittest.TestCase):
    def test_the_measure_still_gives_the_values_of_the_frozen_one(self):
        """The checksum of all 5,184 shares was made with the code of commit 74a969c, from before the sealed runs."""
        lines = [
            f"{r['id']} {a} {b} {share:.9f}"
            for some in numbers.everything().values()
            for r in some
            for (a, b), share in r["common"].items()
        ]
        self.assertEqual(len(lines), 5184)
        self.assertEqual(hashlib.sha256("\n".join(sorted(lines)).encode()).hexdigest()[:16], "88c9369930f868a1")


class Marks(unittest.TestCase):
    def test_on_the_border_is_passed(self):
        self.assertEqual(passed("sealed-1"), [True] * 4)
        self.assertEqual(passed("sealed-1", solo={"gap": 0.05}), [True] * 4)
        self.assertEqual(passed("sealed-2"), [True] * 2)
        self.assertEqual(passed("sealed-2", solo={"times": 0.8}), [True] * 2)

    def test_a_little_worse_is_missed(self):
        for stage, mark, change in (
            ("sealed-1", 0, {"parallel": {"gap": 0.0501, "chance": 0.0011}}),
            ("sealed-1", 1, {"solo": {"gap": 0.051}}),
            ("sealed-1", 1, {"solo": {"gap": -0.051}}),
            ("sealed-1", 2, {"queue": {"gap": 0.026}}),
            ("sealed-1", 3, {"base": {"gap": 0.026}}),
            ("sealed-2", 0, {"parallel": {"times": 1.49}}),
            ("sealed-2", 0, {"parallel": {"chance": 0.0011}}),
            ("sealed-2", 0, {"parallel": {"right": 8}}),
            ("sealed-2", 1, {"solo": {"times": 1.26}}),
            ("sealed-2", 1, {"solo": {"times": 0.79}}),
            ("sealed-2", 1, {"solo": {"right": 5}}),
        ):
            missed = [i for i, ok in enumerate(passed(stage, **change)) if not ok]
            self.assertEqual(missed, [mark], (stage, change))
        low = passed("sealed-1", parallel={"gap": 0.049}, queue={"gap": 0}, base={"gap": 0})
        self.assertEqual(low, [False, True, True, True])

    def test_the_marks_are_the_ones_of_the_plan(self):
        """Every number in a mark stands in the same place of the plan, which was committed before the runs."""
        plan = re.findall(r"^\d\. (\*\*The .*)$", PLAN, re.M)
        mine = [text for stage in GOOD for text, _, _ in numbers.marks(stage, GOOD[stage])]
        self.assertEqual(len(plan), len(mine))
        for theirs, text in zip(plan, mine):
            found, wanted = (re.findall(r"-?\d[\d.,]*\b|half", s) for s in (text, theirs))
            self.assertEqual(found, wanted[: len(found)], text)

    def test_the_sealed_lists_did_not_change(self):
        for name in ("binheads", "dnsrecords"):
            data = (lots.ROOT / "families" / f"{name}.md").read_bytes().replace(b"\r\n", b"\n")
            self.assertIn(hashlib.sha256(data).hexdigest(), PLAN, name)


class WhoSawWhat(unittest.TestCase):
    def test_only_one_agent_of_a_parallel_team_saw_code_of_a_colleague(self):
        saw = {r["id"]: r["saw"] for some in numbers.everything().values() for r in some if r["mode"] == "parallel"}
        self.assertEqual(
            {name: s for name, s in saw.items() if any(s)}, {"dnsrecords-04-parallel-haiku": [False, False, True]}
        )

    def test_the_second_and_third_agent_of_a_queue_always_saw_it(self):
        saw = [r["saw"] for some in numbers.everything().values() for r in some if r["mode"] == "queue"]
        self.assertEqual(saw, [[True, True]] * 24)


class Words(unittest.TestCase):
    def test_a_chance_in_words(self):
        for chance, words in (
            (0.5, "0.50"),
            (0.004, "1 in 250"),
            (1 / 280, "1 in 280"),
            (1e-12, "less than 1 in 1,000,000,000"),
        ):
            self.assertEqual(numbers.one_in(chance), words)

    def test_one_agent_alone_is_the_cheapest_but_not_the_fastest(self):
        """The README says so in words, below the table of the costs."""
        found = sum((numbers.everything()[stage] for stage in ("open", "sealed-1")), [])
        cost = numbers.by_way(numbers.equal_draws(found, numbers.COMPARED))
        order = {key: sorted(cost, key=lambda way: cost[way][key]) for key in ("minutes", "tokens", "lines")}
        self.assertEqual(order["minutes"], ["parallel", "base", "solo", "queue"])
        self.assertEqual((order["tokens"][0], order["lines"][0]), ("solo", "solo"))

    def test_the_facts_of_the_readme(self):
        every = sum(numbers.everything().values(), [])
        tests = unittest.TestLoader().discover(str(lots.ROOT / "tests"))
        for words in (
            f"{len(every)} small Python packages by {sum(r['runs'] for r in every)} agents",
            f"The other {sum(not r['missing'] for r in every)} programs start",
            f"about {round(numbers.mean(r['lines'] for r in every), -2):.0f} lines",
            f"runs {tests.countTestCases()} tests",
        ):
            self.assertTrue((words) in README, words)


if __name__ == "__main__":
    unittest.main()
