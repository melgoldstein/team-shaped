"""Team charts: is the gap more than chance, and can the chart be read from the code?

A chart says which agent wrote which modules. In the experiment it was dealt by lot, so
every other chart was equally likely. That gives an exact test without any assumption
about the code: compute the same gap for all other charts, and count.
"""

import itertools
import math
import random
from fractions import Fraction
from functools import cache

GRID = 10_000  # for the exact test the gaps of a lot are rounded to 0.0001, so that sums are whole numbers


@cache
def deals(count, sizes):
    """Every way to split the numbers 0..count-1 into teams of these sizes; the order of teams does not matter."""

    def split(rest, sizes):
        if not rest:
            yield ()
            return
        first, others = rest[0], rest[1:]
        for size in sorted(set(sizes)):
            left = list(sizes)
            left.remove(size)
            for mates in itertools.combinations(others, size - 1):
                for tail in split([m for m in others if m not in mates], left):
                    yield ((first, *mates),) + tail

    return tuple(split(list(range(count)), list(sizes)))


def all_charts(modules, sizes):
    return [tuple(tuple(modules[i] for i in hand) for hand in deal) for deal in deals(len(modules), tuple(sizes))]


def same_and_other(common, chart):
    """Average code in common: for pairs of the same agent, and for pairs of different agents."""
    same = [common[pair] for hand in chart for pair in itertools.combinations(sorted(hand), 2)]
    total, count = sum(common.values()), len(common)
    return sum(same) / len(same), (total - sum(same)) / (count - len(same))


def gap(common, chart):
    same, other = same_and_other(common, chart)
    return same - other


def by_lot(packages):
    """Packages that were built from the same lot belong together: one lot is one independent case."""
    out = {}
    for common, chart in packages:
        out.setdefault(tuple(tuple(sorted(hand)) for hand in chart), []).append(common)
    return out


def chance(packages):
    """Exact chance that lots alone give at least this sum of gaps. `packages`: pairs of (in_common, chart).

    Two teams that got the same lot (say, one of Haiku and one of Sonnet) are dealt again
    together, because a lucky lot would help both. With 9 different lots there are 280 ** 9
    ways to deal, too many to try. But one multiplication counts them all. Write the gaps of
    one lot as a huge number: for each of the 280 charts add a 1 in "digit" number (gap -
    smallest gap). Multiply the numbers of all lots, and digit s of the product is the number
    of ways to reach the sum s. The digits are so wide that they never overflow. To add up
    all digits from the seen sum upwards, cut off the lower ones and take the rest modulo
    (base - 1), like casting out nines.
    """
    every, seen = [], 0
    for chart, commons in by_lot(packages).items():
        deals = all_charts(sorted(sum(map(list, chart), [])), [len(hand) for hand in chart])
        gaps = [sum(gap(common, deal) for common in commons) for deal in deals]
        low = min(gaps)
        steps = [round((g - low) * GRID) for g in gaps]
        every.append(steps)
        seen += steps[[set(map(frozenset, deal)) for deal in deals].index(set(map(frozenset, chart)))]
    ways = math.prod(map(len, every))
    wide = ways.bit_length() + 1
    factors = [sum(1 << wide * g for g in gaps) for gaps in every]
    while len(factors) > 1:  # always two numbers of about the same length: ten times faster than one by one
        factors = [a * b for a, b in itertools.zip_longest(factors[::2], factors[1::2], fillvalue=1)]
    return Fraction((factors[0] >> wide * seen) % ((1 << wide) - 1), ways)


def chance_for_any_team(common, chart, most=20_000):
    """The same question for one program and teams of any size. Exact, if there are at most so many ways to deal."""
    sizes = [len(hand) for hand in chart]
    equal = [sizes.count(size) for size in set(sizes)]  # teams of the same size may change places
    ways = math.factorial(sum(sizes)) // math.prod(map(math.factorial, sizes + equal))
    return float(chance([(common, chart)])) if ways <= most else chance_by_shuffling(common, chart)


def chance_by_shuffling(common, chart, rounds=5000, seed=1):
    """Deal again `rounds` times and count, because nobody can try all charts of a large team."""
    rng, seen = random.Random(seed), gap(common, chart)
    modules, hits = [m for hand in chart for m in hand], 0
    for _ in range(rounds):
        rng.shuffle(modules)
        cards = iter(modules)
        hits += gap(common, [[next(cards) for _ in hand] for hand in chart]) >= seen - 1e-12
    return (hits + 1) / (rounds + 1)


def read(common, sizes):
    """The chart that fits the code best: the one with the largest gap."""
    modules = sorted({m for pair in common for m in pair})
    return max(all_charts(modules, sizes), key=lambda c: gap(common, c))


def teams_right(guess, chart):
    """How many teams of the real chart are exactly in the guess."""
    return len({frozenset(h) for h in guess} & {frozenset(h) for h in chart})


def mean(values):
    values = list(values)
    return sum(values) / len(values)


T95 = (12.71, 4.30, 3.18, 2.78, 2.57, 2.45, 2.36, 2.31, 2.26, 2.23, 2.20, 2.18, 2.16, 2.14, 2.13)  # Student's t


def interval(values, lots):
    """95% interval of the average. Values from one lot count as one case, because a lucky lot helps all of them."""
    together = {}
    for value, lot in zip(values, lots, strict=True):
        together.setdefault(lot, []).append(value)
    each, average = [mean(pile) for pile in together.values()], mean(values)
    free = len(each) - 1
    half = T95[min(free, len(T95)) - 1] * math.sqrt(sum((x - average) ** 2 for x in each) / free / len(each))
    return average - half, average + half


def interval_of_ratio(tops, bottoms, lots):
    """95% interval of sum(tops) / sum(bottoms), for the logarithm (delta method), so it can never go below zero."""
    ratio, middle = sum(tops) / sum(bottoms), mean(tops)
    low, high = interval([(a - ratio * b) / middle for a, b in zip(tops, bottoms, strict=True)], lots)
    return ratio * math.exp(low), ratio * math.exp(high)
