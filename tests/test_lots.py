"""The lots must stay the same for ever, and the texts must not give the experiment away."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from team_shaped import lots

FAMILIES = {p.stem: lots.read_family(p.stem) for p in sorted((lots.ROOT / "families").glob("*.md"))}


class Lots(unittest.TestCase):
    def test_a_draw_never_changes(self):
        every = json.dumps(
            [
                [name, n, lots.draw(FAMILIES[name], n)]
                for name in ("httpfields", "idcheck", "textkit")
                for n in range(1, 11)
            ]
        )
        self.assertEqual(hashlib.sha256(every.encode()).hexdigest()[:16], "18497910dabbae98")

    def test_nine_different_modules_three_for_each(self):
        for family in FAMILIES.values():
            for n in range(1, 20):
                chart = lots.draw(family, n)
                self.assertEqual([len(h) for h in chart], [3, 3, 3])
                self.assertEqual(len({m for h in chart for m in h}), 9)

    def test_every_pair_of_modules_can_meet(self):
        """No seat is special: over many draws, each module sits in each place about equally often."""
        family, seats = FAMILIES["httpfields"], Counter()
        for n in range(3000):
            seats.update((m, seat) for seat, hand in enumerate(lots.draw(family, n)) for m in hand)
        expected = 3000 * 3 / len(family.modules)
        self.assertLess(max(abs(c - expected) for c in seats.values()), 0.2 * expected)


class Folders(unittest.TestCase):
    def test_what_an_agent_finds_in_its_folder(self):
        family, chart = FAMILIES["textkit"], lots.draw(FAMILIES["textkit"], 1)
        with tempfile.TemporaryDirectory() as top:
            for mode in lots.MODES:
                build = lots.make_folder(top, family, 1, mode, "haiku", sys.executable)
                folder = Path(build["folder"])
                self.assertEqual(folder.parent, Path(top).resolve())
                self.assertRegex(folder.name, "^p[0-9a-f]{6}$")  # no word about the way of working
                names = {p.relative_to(folder).as_posix() for p in folder.rglob("*")}
                notes = {"NOTES.md"} if mode == "notes" else set()
                self.assertEqual(names, {"SPEC.md", "py", "tmp", "textkit", "textkit/__init__.py"} | notes)
                spec = (folder / "SPEC.md").read_text(encoding="utf-8")
                self.assertEqual({m for m in family.modules if f"`{m}`" in spec}, {m for hand in chart for m in hand})
                self.assertIn(f'"{sys.executable}"', (folder / "py").read_text(encoding="utf-8"))
                self.assertEqual(build["tasks"], lots.tasks(family, chart, mode, folder.as_posix()))
                self.assertEqual((build["id"], build["chart"]), (f"textkit-01-{mode}-haiku", chart))
            self.assertEqual(len(list(Path(top).iterdir())), len(lots.MODES))


class Texts(unittest.TestCase):
    def test_nobody_is_told_what_is_measured(self):
        for family in FAMILIES.values():
            for mode in lots.MODES:
                for text in lots.tasks(family, lots.draw(family, 1), mode, "<folder>"):
                    for word in ("conway", "measure", "experiment", "in common", "duplicate", "copy", "chart", "lots"):
                        self.assertNotIn(word, text.lower())

    def test_teams_differ_only_in_the_way_they_work(self):
        family = FAMILIES["textkit"]
        texts = {
            mode: lots.tasks(family, lots.draw(family, 1), mode, "<folder>")[-1]
            for mode in ("parallel", "queue", "notes", "base")
        }
        self.assertEqual(
            texts["queue"].replace(
                "You work one after the other, in the same folder. Programmers 1 and 2 are finished.",
                "All 3 work at the same moment, in the same folder.",
            ),
            texts["parallel"],
        )
        self.assertEqual(texts["notes"].replace(lots.NOTES, ""), texts["parallel"])
        self.assertEqual(texts["base"].replace(lots.BASE.format(pkg="textkit"), ""), texts["parallel"])


class Folder(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "Windows has no mark for programs")
    def test_the_agents_can_start_the_file_py(self):
        with tempfile.TemporaryDirectory() as top:
            made = lots.make_folder(top, lots.read_family("httpfields"), 1, "parallel", "new", sys.executable)
            done = subprocess.run(["./py", "-c", "print(6 * 7)"], cwd=made["folder"], capture_output=True, text=True)
        self.assertEqual(done.stdout, "42\n", done.stderr)


if __name__ == "__main__":
    unittest.main()
