"""Draw lots: which nine modules, who writes which of them, and what each agent is told.

Nothing here looks at code. A draw depends only on the family and its number, so the
same draw can be given to a team, to a queue of agents and to one agent alone.
"""

import hashlib
import json
import random
import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEAM, EACH = 3, 3  # three agents, three modules for each
MODES = ("parallel", "queue", "notes", "base", "solo")


@dataclass
class Family:
    """A list of small modules that all follow a public standard."""

    name: str
    intro: str
    modules: dict = field(default_factory=dict)  # module -> (what, example, result)

    def demanded(self):
        """The functions that every module must have, such as `parse` and `build`."""
        return re.findall(r"^- `(\w+)\(", self.intro, re.M)


def read_family(name, folder=ROOT / "families"):
    parts = {}
    for line in (Path(folder) / f"{name}.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            here = parts.setdefault(line[2:].split(":")[0].strip(), [])
        else:
            here.append(line)
    modules = {}
    for line in filter(str.strip, parts["modules"]):
        key, what, example, result = (x.strip() for x in line.split(" | ", 3))
        modules[key] = (what, example, result)
    return Family(name, "\n".join(parts["intro"]).strip(), modules)


def draw(family, number):
    """The lot: nine modules of the family, dealt to three agents."""
    rng = random.Random(f"team-shaped/{family.name}/{number}")
    cards = rng.sample(sorted(family.modules), TEAM * EACH)
    return [sorted(cards[i * EACH : (i + 1) * EACH]) for i in range(TEAM)]


def spec(family, chart):
    mods = sorted(m for hand in chart for m in hand)
    text = f"# {family.name}\n\n{family.intro}\n\nThe package has {len(mods)} modules:\n"
    for m in mods:
        what, example, result = family.modules[m]
        text += f"\n## {m}.py\n\n{what}\n\n- example: {example}\n- result: {result}\n"
    return text


END = (
    "Python 3.12 is there: run `./py file.py` in Bash inside the folder. "
    "Put files that you only need for a moment into `tmp`. {done}\n\n"
    "Work only in your folder. Do not use the internet, a browser or a connected service."
)
DONE = "When your modules work, stop, and answer with the names of the files that you wrote."

NOTES = (
    " All three share the file NOTES.md. Before you write a helper function, read NOTES.md: if a colleague has "
    "written or announced that helper, import it. If not, first add a line to NOTES.md with its file, its name, "
    "its arguments and what it does, and then write it."
)
BASE = " `{pkg}/shared.py` holds helper functions for all modules. Read it before you start."


def tasks(family, chart, mode, folder):
    """One text for each agent. `folder` is the only thing that differs between two equal draws."""
    pkg, count = family.name, sum(map(len, chart))
    files = [", ".join(f"{m}.py" for m in hand) for hand in chart]
    who = "\n".join(f"- Programmer {i + 1}: {f}" for i, f in enumerate(files))
    end = END.format(done=DONE)
    if mode == "solo":
        return [
            f"You write a small Python package alone. Your folder: {folder}\n\n"
            f"Read SPEC.md in the folder first. It describes the package `{pkg}` and its {count} modules. "
            f"Write all of them into the folder `{pkg}`. "
            f"You may add other files to the package when you need them.\n{end}"
        ]
    texts = []
    if mode == "base":
        texts.append(
            f"{TEAM} programmers will write a small Python package, all at the same moment. "
            f"You prepare it for them. Your folder: {folder}\n\n"
            f"Read SPEC.md in the folder first. It describes the package `{pkg}` and its {count} modules.\n\n"
            f"Who will write what:\n{who}\n\n"
            f"Write the helper functions that several modules need into `{pkg}/shared.py`, each with a docstring. "
            f"Do not write the modules themselves.\n"
            + END.format(done="When the helpers work, stop, and answer with their names.")
        )
    for i in range(TEAM):
        if mode == "queue":
            before = ("You are the first.", "Programmer 1 is finished.", "Programmers 1 and 2 are finished.")[i]
            when = f"You work one after the other, in the same folder. {before}"
        else:
            when = f"All {TEAM} work at the same moment, in the same folder."
        extra = {"notes": NOTES, "base": BASE.format(pkg=pkg)}.get(mode, "")
        texts.append(
            f"You are one of {TEAM} programmers who write a small Python package together. {when} "
            f"Your folder: {folder}\n\n"
            f"Read SPEC.md in the folder first. It describes the package `{pkg}` and its {count} modules. "
            f"They belong into the folder `{pkg}`.\n\n"
            f"Who writes what:\n{who}\n\nYou are programmer {i + 1}. Write your modules: {files[i]}. "
            f"You may add other files to the package when you need them. "
            f"You can read everything in the folder at any time. Do not change the modules of the others.{extra}\n{end}"
        )
    return texts


def make_folder(out, family, number, mode, model, python):
    """Write one new folder for one team. Its name says nothing about the experiment."""
    name = f"{family.name}-{number:02d}-{mode}-{model}"
    chart = draw(family, number)
    folder = Path(out).resolve() / ("p" + hashlib.sha256(f"{out}/{name}".encode()).hexdigest()[:6])
    (folder / family.name).mkdir(parents=True)
    (folder / "tmp").mkdir()
    (folder / "SPEC.md").write_text(spec(family, chart), encoding="utf-8", newline="\n")
    (folder / family.name / "__init__.py").write_text("", encoding="utf-8")
    (folder / "py").write_text(f'#!/bin/bash\nPYTHONUTF8=1 exec "{python}" -B "$@"\n', encoding="utf-8", newline="\n")
    (folder / "py").chmod(0o755)  # Linux and macOS start only files that are marked as programs
    if mode == "notes":
        (folder / "NOTES.md").write_text("# Helpers\n", encoding="utf-8", newline="\n")
    return {
        "id": name,
        "folder": folder.as_posix(),
        "family": family.name,
        "draw": number,
        "mode": mode,
        "model": model,
        "chart": chart,
        "tasks": tasks(family, chart, mode, folder.as_posix()),
    }


if __name__ == "__main__":
    fam = read_family("httpfields")
    print(json.dumps(draw(fam, 1)))
    for m in MODES:
        print(f"===== {m}")
        print("\n-----\n".join(tasks(fam, draw(fam, 1), m, "<folder>")))
