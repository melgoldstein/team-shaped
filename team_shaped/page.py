"""Build the demo page and the moving picture of the README from the recorded packages.

The page is one file without any link to the internet. It opens with a riddle: a map
without colours. One click shows who wrote what.
"""

import json
import re
from html import escape
from pathlib import Path

from . import draw
from .numbers import STAGES, groups, percent, readme_parts, summary

HERE = Path(__file__).resolve().parent
TITLES = {
    "parallel": "Three agents, at the same moment",
    "queue": "Three agents, one after the other",
    "notes": "Three agents who announce their helpers in a shared file",
    "base": "One agent writes helpers first, then three agents build",
    "solo": "One agent alone (the colours mean nothing here)",
}


def middle(stages):
    """The team program with the middle gap of the last test: a fixed rule, so that no picture is hand-picked."""
    last = [r for r in list(stages.values())[-1] if r["mode"] == "parallel"]
    return sorted(last, key=lambda r: (r["gap"], r["id"]))[(len(last) - 1) // 2]


def riddles(stages):
    """The team programs in the order in which the page asks: the picture of the README, then the last test first."""
    first = middle(stages)["id"]
    ids = [r["id"] for some in reversed(stages.values()) for r in some if r["mode"] == "parallel"]
    return [first] + [name for name in ids if name != first]


def as_html(table):
    """A table of the README, for the page."""
    out = []
    for i, line in enumerate(table.splitlines()):
        tag = "td" if i else "th"
        cells = "".join(f"<{tag}>{cell}</{tag}>" for cell in escape(line.strip("| ")).split(" | "))
        out += [f"<tr>{cells}</tr>"] * (i != 1)  # line 1 is only the rule under the head
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", "".join(out)).replace("&lt;br&gt;", "<br>")
    return "<table>" + re.sub(r"`(.+?)`", r"<code>\1</code>", text) + "</table>"


def links(r):
    """For each pair of modules with code in common: the share, and the definitions that they share."""
    names = {}
    for a, b, d, e, how in r["helpers"]:
        text = (
            f"{d[1]} ({d[0] or '__init__'}.py)"
            if how == "imported"
            else f"{d[1]} ~ {e[1]}"
            if d[1] != e[1]
            else f"{d[1]} (a copy in each)"
        )
        names.setdefault((a, b), []).append(text)
    return [
        [a, b, round(share, 3), sorted(set(names.get((a, b), [])))[:12]]
        for (a, b), share in r["common"].items()
        if share >= 0.02
    ]


def strip(stages, width=1040):
    """All gaps as dots: for each test one row for each way to work, with the average and its 95% interval."""
    every = [r["gap"] for some in stages.values() for r in some]
    left, right, low_end, top_end = 150, 30, min(every) - 0.02, max(every) + 0.02

    def x(v):
        return round(left + (v - low_end) / (top_end - low_end) * (width - left - right), 1)

    rows, y = [], 0
    for stage, found in stages.items():
        y += 34
        rows.append(f'<text x="0" y="{y}" class="axis">{STAGES[stage]}</text>')
        for (way,), some in groups(found, "mode").items():
            y, s = y + 34, summary(some, chance=False)
            rows.append(f'<text x="0" y="{y + 4}" class="way">{way}</text>')
            for k, r in enumerate(sorted(some, key=lambda r: r["gap"])):
                rows.append(
                    f'<circle cx="{x(r["gap"])}" cy="{y + (k % 3 - 1) * 7}" r="4.5" class="dot" data-id="{r["id"]}">'
                    f"<title>{r['id']}: same agent {percent(r['same'])}, different agents {percent(r['other'])}</title>"
                    "</circle>"
                )
            rows.append(
                f'<line x1="{x(s["gap_range"][0])}" x2="{x(s["gap_range"][1])}" y1="{y}" y2="{y}" class="range"/>'
                f'<line x1="{x(s["gap"])}" x2="{x(s["gap"])}" y1="{y - 11}" y2="{y + 11}" class="mean"/>'
            )
    axis = []
    for tick in range(-30, 70, 10):
        if low_end <= tick / 100 <= top_end:
            colour, words = ("#e3e8ea", f"{tick:+d} points") if tick else ("#7b8a90", "no gap")
            at = x(tick / 100)
            axis.append(
                f'<line x1="{at}" x2="{at}" y1="14" y2="{y + 22}" stroke="{colour}"/>'
                f'<text x="{at}" y="{y + 40}" text-anchor="middle" class="axis">{words}</text>'
            )
    label = "Gap of every program, for each test and each way to work"
    head = f'<svg viewBox="0 0 {width} {y + 46}" class="strip" role="img" aria-label="{label}">'
    return "".join([head, *axis, *rows]) + "</svg>"


def build(stages, out):
    """Write the page. Returns its path."""
    every = sum(stages.values(), [])
    stage_of = {r["id"]: STAGES[stage] for stage, some in stages.items() for r in some}
    by_way = {k[0]: g for k, g in groups(every, "mode").items()}
    _, _, trace, costs, *_ = readme_parts(stages)
    atlas, data = [], {}
    for way, some in by_way.items():
        maps = []
        for r in some:
            drawn = draw.political_map(r["common"], r["chart"], 420, 360, key=r["id"])
            maps.append(f'<button class="mini" data-id="{r["id"]}" title="{r["id"]}">{drawn}</button>')
            data[r["id"]] = {
                "way": way,
                "model": r["model"],
                "family": r["family"],
                "list": stage_of[r["id"]],
                "same": percent(r["same"]),
                "other": percent(r["other"]),
                "gap": round(100 * r["gap"]),
                "right": r["right"],
                "chart": r["chart"],
                "links": links(r),
            }
        tests = {name: [r for r in found if r["mode"] == way] for name, found in stages.items()}
        tests = {STAGES[name]: summary(found, chance=False) for name, found in tests.items() if found}
        atlas.append(
            f'<section class="row"><h3>{escape(TITLES[way])}</h3>'
            "<p>Code in common, two modules of the same agent compared with two modules of different agents: "
            + ", ".join(f"<b>{s['times']:.1f} times</b> as much ({name})" for name, s in tests.items())
            + ". The program found the three modules of "
            + ", ".join(f"<b>{s['right']} of {s['teams']}</b>" for s in tests.values())
            + f' agents; luck finds 1 of 28.</p><div class="minis">{"".join(maps)}</div></section>'
        )
    page = (HERE / "page.html").read_text(encoding="utf-8")
    for mark, text in {
        "ATLAS": "".join(atlas),
        "STRIP": strip(stages),
        "TRACE": as_html(trace),
        "COSTS": as_html(costs),
        "RIDDLES": json.dumps(riddles(stages)),
        "EASY": str(sum(r["mode"] == "parallel" and r["right"] == 3 for r in list(stages.values())[-1])),
        "COUNT": str(len(every)),
        "RUNS": str(sum(r["runs"] for r in every)),
        "DATA": json.dumps(data).replace("</", "<\\/"),
    }.items():
        page = page.replace(f"[[{mark}]]", text)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8", newline="\n")
    return out


MOVE = """<style>
text{font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
.plain,.team,.one,.two{animation:9s infinite}
.team,.two{animation-name:in}.plain,.one{animation-name:out}
@keyframes in{0%,22%{opacity:0}34%,94%{opacity:1}100%{opacity:0}}
@keyframes out{0%,22%{opacity:1}34%,94%{opacity:0}100%{opacity:1}}
@media(prefers-reduced-motion:reduce){
.plain,.one{animation:none;opacity:0}.team,.two{animation:none;opacity:1}}
</style>"""


def moving_picture(stages):
    """Two maps side by side, first only the code, then the colours of the agents.

    Left the team program with the middle gap. Right the same nine modules by one agent alone.
    """
    left, every = middle(stages), sum(stages.values(), [])
    right = next(r for r in every if r["mode"] == "solo" and all(r[k] == left[k] for k in ("family", "draw", "model")))

    def text(x, y, size, words, more=""):
        return f'<text x="{x}" y="{y}" font-size="{size}" fill="{draw.INK}" {more}>{escape(words)}</text>'

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 520" width="960" height="520">',
        MOVE,
        '<rect width="960" height="520" rx="10" fill="#fff"/>',
    ]
    for i, (r, title) in enumerate(
        ((left, "Three agents, at the same moment"), (right, "One agent alone, the same nine modules"))
    ):
        x = 16 + i * 472
        inside = draw.political_map(r["common"], r["chart"], 456, 380, key=f"m{i}")
        out.append(
            text(x + 4, 34, 19, title, 'font-weight="650"') + inside.replace("<svg ", f'<svg x="{x}" y="50" ', 1)
        )
        words = f"same colour: {percent(r['same'])} of the code in common, other colours: {percent(r['other'])}"
        out.append(f'<g class="two">{text(x + 4, 456, 15, words)}</g>')
    for name, words in (
        ("one", "Drawn from the finished code. Land between two modules means: they have code in common."),
        (
            "two",
            "Now the colours. Left: the agent who wrote the module. Right: the same colours, but one agent wrote all.",
        ),
    ):
        middle_line = text(480, 496, 16, words, 'text-anchor="middle"')
        out.append(f'<g class="{name}">{middle_line}</g>')
    return "".join(out) + "</svg>\n"
