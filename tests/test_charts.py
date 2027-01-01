"""The chance value must be exact, and it must stay honest when there is nothing to find."""

import itertools
import math
import random
import unittest
from collections import Counter
from fractions import Fraction
from unittest import mock

from team_shaped import charts

M = list("abcdefghi")
CHART = (("a", "b", "c"), ("d", "e", "f"), ("g", "h", "i"))
EVERY = charts.all_charts(M, [3, 3, 3])


def noise(seed):
    rng = random.Random(seed)
    return {p: rng.random() for p in itertools.combinations(M, 2)}


def clear_print():
    owner = {m: i for i, h in enumerate(CHART) for m in h}
    return {(a, b): 0.5 if owner[a] == owner[b] else 0.1 for a, b in itertools.combinations(M, 2)}


def other_lot(number):
    """The modules of another lot have other names."""

    def name(m):
        return f"{m}{number}"

    return lambda common: {(name(a), name(b)): v for (a, b), v in common.items()}, tuple(
        tuple(map(name, h)) for h in CHART
    )


class Charts(unittest.TestCase):
    def test_guessing_names_one_team_of_28(self):
        guesses = charts.all_charts(M, [3, 3, 3])
        right = sum(charts.teams_right(guess, CHART) for guess in guesses)
        self.assertEqual(Fraction(right, 3 * len(guesses)), Fraction(1, 28))

    def test_there_are_280_ways_to_deal_nine_modules_to_three_agents(self):
        every = list(charts.all_charts(M, [3, 3, 3]))
        self.assertEqual(len(every), 280)
        self.assertEqual(len({frozenset(map(frozenset, c)) for c in every}), 280)
        self.assertEqual(len(list(charts.all_charts(M, [4, 3, 2]))), 1260)

    def test_the_two_averages_by_hand(self):
        """Four modules, two agents: two pairs by the same agent, four pairs by different agents."""
        common = {("a", "b"): 0.9, ("c", "d"): 0.5, ("a", "c"): 0.1, ("a", "d"): 0.2, ("b", "c"): 0.3, ("b", "d"): 0.2}
        chart = (("b", "a"), ("c", "d"))
        same, other = charts.same_and_other(common, chart)
        self.assertAlmostEqual(same, (0.9 + 0.5) / 2)
        self.assertAlmostEqual(other, (0.1 + 0.2 + 0.3 + 0.2) / 4)
        self.assertAlmostEqual(charts.gap(common, chart), 0.5)

    def test_a_clear_print_is_read_and_has_the_smallest_chance(self):
        common = clear_print()
        self.assertEqual(charts.chance([(common, CHART)]), Fraction(1, 280))
        lots = [other_lot(i) for i in range(3)]
        self.assertEqual(charts.chance([(rename(common), chart) for rename, chart in lots]), Fraction(1, 280**3))
        self.assertEqual(charts.teams_right(charts.read(common, [3, 3, 3]), CHART), 3)

    def test_two_teams_with_the_same_lot_are_only_one_case(self):
        """Without this rule a lucky lot would count twice, and the chance would look far too small."""
        x, y = noise(1), noise(2)
        both = [charts.gap(x, c) + charts.gap(y, c) for c in EVERY]
        seen = charts.gap(x, CHART) + charts.gap(y, CHART)
        self.assertEqual(charts.chance([(x, CHART), (y, CHART)]), Fraction(sum(b > seen - 1e-9 for b in both), 280))
        self.assertEqual(charts.chance([(x, CHART)] * 5), charts.chance([(x, CHART)]))

    def test_two_lots_together_equal_the_long_way(self):
        x, y = noise(1), noise(2)
        gx, gy = ([charts.gap(n, c) for c in EVERY] for n in (x, y))
        seen = charts.gap(x, CHART) + charts.gap(y, CHART)
        rename, chart = other_lot(2)
        lots = [(x, CHART), (rename(y), chart)]
        exact = Fraction(sum(a + b > seen - 1e-9 for a in gx for b in gy), 280 * 280)
        self.assertAlmostEqual(charts.chance(lots), exact, delta=0.0005)  # it rounds the gaps to 0.0001
        with mock.patch.object(charts, "GRID", 10**7):
            self.assertEqual(charts.chance(lots), exact)

    @mock.patch.object(charts, "GRID", 1000)
    def test_thirty_lots_of_280_charts(self):
        exact = float(charts.chance([(other_lot(i)[0](noise(i)), other_lot(i)[1]) for i in range(30)]))
        seen = sum(charts.gap(noise(i), CHART) for i in range(30))
        rng, every = random.Random(5), [[charts.gap(noise(i), c) for c in EVERY] for i in range(30)]
        tries = 20000
        found = sum(sum(rng.choice(g) for g in every) >= seen for _ in range(tries)) / tries
        self.assertAlmostEqual(exact, found, delta=0.015)

    def test_without_a_print_small_chances_are_as_rare_as_promised(self):
        for seed in range(3):
            common = noise(seed)
            values = [charts.chance([(common, c)]) for c in charts.all_charts(M, [3, 3, 3])]
            self.assertEqual(max(values), 1)
            for level in (0.01, 0.05, 0.2):
                self.assertLessEqual(sum(v <= level for v in values) / 280, level)

    def test_shuffling_finds_the_same_chance_as_counting(self):
        for common, delta in ((noise(4), 0.02), (clear_print(), 0.002)):
            gaps = [charts.gap(common, c) for c in charts.all_charts(M, [3, 3, 3])]
            exact = sum(g >= charts.gap(common, CHART) - 1e-9 for g in gaps) / 280
            self.assertAlmostEqual(charts.chance_by_shuffling(common, CHART, rounds=8000, seed=3), exact, delta=delta)
        self.assertEqual(charts.chance_by_shuffling(clear_print(), CHART, rounds=0), 1)  # nothing tried, nothing shown

    def test_a_small_team_of_any_size_gets_the_exact_chance(self):
        def pairs(chart):
            modules = sorted(m for hand in chart for m in hand)
            together = {frozenset(pair) for hand in chart for pair in itertools.combinations(hand, 2)}
            return {pair: float(frozenset(pair) in together) for pair in itertools.combinations(modules, 2)}

        for chart, ways in (("abc", "def"), 10), (("ab", "cde"), 10), (("ab", "cd", "e"), 15), (("abcd", "ef"), 15):
            chart = [list(hand) for hand in chart]
            self.assertAlmostEqual(charts.chance_for_any_team(pairs(chart), chart), 1 / ways, msg=chart)
        large = [[f"{owner}{i}" for i in range(6)] for owner in "abc"]  # 2,858,856 ways: too many to try
        self.assertEqual(charts.chance_for_any_team(pairs(large), large), 1 / 5001)

    def test_the_intervals_hold_the_truth_in_about_95_of_100_cases(self):
        rng, held, times = random.Random(2), Counter(), 2000
        for _ in range(times):  # six lots, as in the sealed tests; true average 1, true ratio 2
            level = [rng.lognormvariate(0, 0.3) for _ in range(6)]
            tops, bottoms = ([a * x * rng.lognormvariate(0, 0.3) for x in level] for a in (2, 1))
            low, high = charts.interval_of_ratio(tops, bottoms, range(6))
            held["ratio"] += low <= 2 <= high
            low, high = charts.interval([rng.gauss(1, 0.5) for _ in range(6)], range(6))
            held["average"] += low <= 1 <= high
        for name in ("ratio", "average"):
            self.assertAlmostEqual(held[name] / times, 0.95, delta=0.025, msg=name)

    def test_two_teams_with_the_same_lot_are_one_case_for_the_interval(self):
        values = [0, 0, 1, 1, 2, 2]
        self.assertEqual(charts.interval(values, "aabbcc"), charts.interval([0, 1, 2], "abc"))
        low, high = charts.interval([0, 1, 2], "abc")
        self.assertAlmostEqual(low, 1 - 4.30 / 3**0.5)
        self.assertAlmostEqual(high, 1 + 4.30 / 3**0.5)
        self.assertGreater(low, charts.interval(values, "abcdef")[0] - 2.5)

    def test_the_ratio_interval_by_hand(self):
        """Two lots, 4/1 and 2/2: ratio 6/3 = 2. The logarithm moves by (4 - 2) / 3 and (2 - 4) / 3, so +-0.667."""
        low, high = charts.interval_of_ratio([4, 2], [1, 2], "ab")
        self.assertAlmostEqual(math.log(high / 2), 12.71 * 2 / 3, places=2)
        self.assertAlmostEqual(low * high, 4)


if __name__ == "__main__":
    unittest.main()
