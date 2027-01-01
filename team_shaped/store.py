"""The recorded programs, packed: one file for each stage, and in it one line for each small file.

A line looks like {"file": "textkit-01-solo-haiku/textkit/cut.py", "text": "..."}. So 2,124
small files become three. `python -m team_shaped unpack` writes them as plain files again.
"""

import functools
import json
from pathlib import Path

from .code import Package
from .lots import ROOT

DATA = ROOT / "data"


def pack(folder, out):
    """Put all files below `folder` into the file `out`. No byte changes; a file that is not UTF-8 stops it."""
    with open(out, "w", encoding="utf-8", newline="\n") as packed:
        for path in sorted(p for p in Path(folder).rglob("*") if p.is_file()):
            line = {"file": path.relative_to(folder).as_posix(), "text": path.read_bytes().decode("utf-8")}
            packed.write(json.dumps(line, ensure_ascii=False) + "\n")


@functools.cache
def programs(stage):
    """name of a program -> its files: {path: text}. The caller must not change them."""
    out = {}
    with open(DATA / f"{stage}.jsonl", encoding="utf-8") as packed:
        for line in map(json.loads, packed):
            program, path = line["file"].split("/", 1)
            out.setdefault(program, {})[path] = line["text"]
    return out


def write(files, folder):
    """The files of one program as plain files again."""
    for path, text in files.items():
        target = Path(folder, path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="")


def package(files):
    """The Python code of one program, ready to be measured."""
    inside = json.loads(files["package.json"])["family"] + "/"
    code = {p.removeprefix(inside): t.encode() for p, t in files.items() if p.startswith(inside) and p.endswith(".py")}
    return Package(inside[:-1], code)


def events(recording):
    """What one agent said, did and got back, in this order."""
    return [json.loads(line) for line in recording.split("\n") if line]
