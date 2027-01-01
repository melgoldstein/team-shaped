"""Draw a package as a political map: modules are towns, code in common is land, agents are countries.

Geographers can rebuild a map from nothing but a table of distances. The same method
(multidimensional scaling) works here: two modules are near when they have much code in
common. So land and towns come from the code alone. Who wrote what is only used afterwards, for
the colours. If the colours form three closed countries, the code has the shape of the team.
"""

import math
import random
import re
from html import escape

COLOURS = ("#257de0", "#f47230", "#00b894")  # checked for colour-blind readers; the towns differ in shape too
TINTS = ("#a8cbf3", "#fbc6a6", "#96dfd0")
SEA, SHALLOW, COAST, LAND, INK = "#d9e9ef", "#eaf4f6", "#b9a775", "#f6eed8", "#23343b"
BRIDGE = 0.08  # from this share on, land connects two towns


def distance(share):
    """No code in common: far away. All code in common: next to each other."""
    return 1.7 - 1.45 * math.sqrt(share)


def places(common, starts=8, rounds=120):
    """A point for every module so that the distances fit as well as possible (SMACOF, best of several starts)."""
    names = sorted({m for pair in common for m in pair})
    starts = starts if len(names) <= 30 else 2
    index = {m: i for i, m in enumerate(names)}
    others = [[] for _ in names]  # for each module: (other module, distance, weight)
    for (m, n), share in common.items():
        far = distance(share)
        others[index[m]].append((index[n], far, far**-2))
        others[index[n]].append((index[m], far, far**-2))
    heavy = [sum(weight for _, _, weight in row) for row in others]
    best = None
    for start in range(starts):
        rng = random.Random(start)
        at = [complex(rng.uniform(-2, 2), rng.uniform(-2, 2)) for _ in names]
        for _ in range(rounds):
            new = []
            for here, row, total in zip(at, others, heavy):
                pull = 0
                for j, far, weight in row:
                    way = here - at[j]
                    pull += weight * (at[j] + far * way / (abs(way) or 1))
                new.append(pull / total)
            moved, at = max(map(abs, map(complex.__sub__, new, at))), new
            if moved < 0.0003:  # less than a tenth of a pixel
                break
        stress = sum((abs(here - at[j]) / far - 1) ** 2 for here, row in zip(at, others) for j, far, _ in row)
        if best is None or stress < best[0] - 1e-9:
            best = stress, at
    at = dict(zip(names, best[1]))
    middle = sum(at.values()) / len(at)
    spread = sum((p - middle) ** 2 for p in at.values())  # turn the longest side to the left and right
    turn = complex(
        math.cos(-math.atan2(spread.imag, spread.real) / 2), math.sin(-math.atan2(spread.imag, spread.real) / 2)
    )
    return {m: (p - middle) * turn for m, p in at.items()}


def fit(at, width, height, edge=0.34):
    """From map units to pixels: as large as the frame allows. Returns the points and the pixels of one unit."""
    xs, ys = [p.real for p in at.values()], [p.imag for p in at.values()]
    wide, high = max(xs) - min(xs) + 2 * edge, max(ys) - min(ys) + 2 * edge
    unit = min(0.39 * min(width, height), width / wide, height / high)
    x0, y0 = width / 2 - unit * (max(xs) + min(xs)) / 2, height / 2 - unit * (max(ys) + min(ys)) / 2
    return {m: (round(x0 + unit * p.real, 1), round(y0 + unit * p.imag, 1)) for m, p in at.items()}, unit


def nearest(at, width, height):
    """For each town the part of the frame that is nearer to it than to any other town (Voronoi cells)."""
    cells = {}
    for m, (x, y) in at.items():
        cell = [(0, 0), (width, 0), (width, height), (0, height)]
        for n, (u, v) in at.items():
            if n == m:
                continue
            side = [
                (px - (x + u) / 2) * (u - x) + (py - (y + v) / 2) * (v - y) for px, py in cell
            ]  # below 0: on our side
            cut = []
            for i, (p, s) in enumerate(zip(cell, side)):
                q, t = cell[i - 1], side[i - 1]
                if (s < 0) != (t < 0):
                    cut.append((q[0] + (p[0] - q[0]) * t / (t - s), q[1] + (p[1] - q[1]) * t / (t - s)))
                if s < 0:
                    cut.append(p)
            cell = cut
        cells[m] = cell
    return cells


def colours(owner, count):
    """(strong, pale). Only the first three are checked for colour-blind readers, so more owners also get a number."""
    if count <= 3:
        return COLOURS[owner], TINTS[owner]
    return f"hsl({360 * owner // count},65%,40%)", f"hsl({360 * owner // count},60%,80%)"


def town(x, y, owner, size, count=3):
    """The towns of up to three owners are circles, squares and triangles. Without an owner it is a grey dot."""
    colour = "#7b8a90" if owner is None else colours(owner, count)[0]
    look = f'fill="{colour}" stroke="#fff" stroke-width="{size * 0.28:.1f}"'
    if owner is not None and count > 3:
        place = f'x="{x}" y="{y + size * 0.55:.1f}" font-size="{size * 1.5:.1f}" text-anchor="middle"'
        return f'<circle cx="{x}" cy="{y}" r="{size * 1.4:.1f}" {look}/><text {place} fill="#fff">{owner + 1}</text>'
    if not owner:
        return f'<circle cx="{x}" cy="{y}" r="{size}" {look}/>'
    if owner == 1:
        s = size * 0.9
        return f'<rect x="{x - s:.1f}" y="{y - s:.1f}" width="{2 * s:.1f}" height="{2 * s:.1f}" rx="1.5" {look}/>'
    s, foot = size * 1.25, y + size
    return f'<path d="M{x} {y - s:.1f}L{x + s:.1f} {foot:.1f}L{x - s:.1f} {foot:.1f}Z" stroke-linejoin="round" {look}/>'


def broken(name, most=10):
    """A long name in several rows, broken behind underscores and dots."""
    rows = [""]
    for part in re.findall(r"[^_.]*[_.]|[^_.]+$", name):
        if rows[-1] and len(rows[-1] + part) > most:
            rows.append("")
        rows[-1] += part
    return rows


def labels(at, size, width, height, font=11):
    """Names under, over or beside their towns: always the place that hides the least."""
    taken = {m: (x - size, y - size, x + size, y + size) for m, (x, y) in at.items()}
    out = {}
    for m, (x, y) in sorted(at.items(), key=lambda item: item[1][1]):
        rows = broken(m)
        w, h, gap = max(map(len, rows)) * font * 0.56, len(rows) * font, size * 1.3 + 2
        best = None
        for left, top, anchor, tx in (
            (x - w / 2, y + gap, "middle", x),
            (x - w / 2, y - gap - h, "middle", x),
            (x + gap, y - h / 2, "start", x + gap),
            (x - gap - w, y - h / 2, "end", x - gap),
        ):
            box = (left, top, left + w, top + h)
            hidden = sum(
                max(0, min(box[2], o[2]) - max(box[0], o[0])) * max(0, min(box[3], o[3]) - max(box[1], o[1]))
                for n, o in taken.items()
                if n != m
            )
            hidden += 50 * (max(0, -left) + max(0, left + w - width) + max(0, -top) + max(0, top + h - height))
            if best is None or hidden < best[0] - 1:
                best = hidden, box, anchor, tx
        _, box, anchor, tx = best
        taken["name " + m] = box
        spans = "".join(f'<tspan x="{tx:.1f}" dy="{font if i else 0}">{escape(r)}</tspan>' for i, r in enumerate(rows))
        place = f'x="{tx:.1f}" y="{box[1] + font * 0.82:.1f}" font-size="{font}" text-anchor="{anchor}"'
        out[m] = f'<text class="name" {place} fill="{INK}">{spans}</text>'
    return out


def coast(at, common, radius, more, colour):
    """Land around every town, and a bridge where two towns have code in common."""
    out = "".join(f'<circle cx="{x}" cy="{y}" r="{radius + more:.1f}"/>' for x, y in at.values())
    for (a, b), share in common.items():
        if share >= BRIDGE:
            wide = min(1.7, 0.35 + 3 * share) * radius + 2 * more
            out += (
                f'<path d="M{at[a][0]} {at[a][1]}L{at[b][0]} {at[b][1]}" stroke="{colour}" stroke-width="{wide:.1f}"/>'
            )
    return f'<g fill="{colour}" filter="url(#melt)">{out}</g>'


def political_map(common, chart, width, height, key="map", names=True, at=None):
    """One map as a complete <svg>. `chart` only gives the colours: class `team` is with them, class `plain` without."""
    owner = {m: i for i, hand in enumerate(chart) for m in hand}
    at, unit = fit(at or places(common), width, height)
    radius, town_size = 0.3 * unit, max(3.2, min(8, 0.075 * unit))
    blur, melt = max(1.5, radius / 4), f"melt-{key}"
    cells = ""
    for m, cell in nearest(at, width, height).items():
        if cell:
            line, tint = "L".join(f"{x:.1f} {y:.1f}" for x, y in cell), colours(owner[m], len(chart))[1]
            cells += f'<path d="M{line}Z" fill="{tint}" stroke="{tint}"/>'
    # blur the land and cut it off again at one level: circles and bars melt into one coast
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        'class="map">',
        f'<filter id="{melt}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="{blur:.1f}"/>',
        '<feColorMatrix values="1 0 0 0 0 0 1 0 0 0 0 0 1 0 0 0 0 0 24 -10"/></filter>',
        f'<mask id="land-{key}">{coast(at, common, radius, 0, "#fff")}</mask>',
        f'<rect width="{width}" height="{height}" fill="{SEA}"/>',
        coast(at, common, radius, 0.45 * radius, SHALLOW),
        coast(at, common, radius, max(1.2, 0.08 * radius), COAST),
        coast(at, common, radius, 0, LAND),
        f'<g class="team" mask="url(#land-{key})">{cells}</g>',
    ]
    text = labels(at, town_size, width, height) if names else dict.fromkeys(at, "")
    for m, (x, y) in at.items():
        out.append(
            f'<g class="town" data-m="{escape(m)}"><g class="plain">{town(x, y, None, town_size)}</g>'
            f'<g class="team">{town(x, y, owner[m], town_size, len(chart))}</g>{text[m]}</g>'
        )
    return "".join(out).replace("url(#melt)", f"url(#{melt})") + "</svg>"


def with_key(picture, names, width, height):
    """A finished map in the colours of the owners, and under it one row for each owner."""
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height + 24 * len(names) + 12}" '
        'font-family="system-ui,sans-serif"><rect width="100%" height="100%" fill="#fff"/>',
        picture.replace('class="plain"', 'class="plain" display="none"'),
    ]
    for i, name in enumerate(names):
        y = height + 24 * i + 22
        out.append(f'{town(18, y, i, 7, len(names))}<text x="36" y="{y + 5}" fill="{INK}">{escape(name)}</text>')
    return "".join(out) + "</svg>\n"
