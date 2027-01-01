"""The recorded packages must be what the lots said, complete, and free of private things."""

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from team_shaped import lots, numbers, page, store
from team_shaped.recordings import left_folder

PROGRAMS = {name: files for stage in numbers.STAGES for name, files in store.programs(stage).items()}
README = (lots.ROOT / "README.md").read_text(encoding="utf-8")
PRIVATE = re.compile(
    r"[A-Za-z]:[\\/]+Users|/[a-z]/Users|(?<![\w.])/home/|AppData|[\w.+-]+@(?!(?:[\w-]+\.)*example\.)[\w-]+\.(com|net|org|edu)\b",
    re.I,
)


class Data(unittest.TestCase):
    def test_every_package_is_what_the_lots_said(self):
        for name, files in PROGRAMS.items():
            about = json.loads(files["package.json"])
            with self.subTest(name):
                family = lots.read_family(about["family"])
                self.assertEqual(about["chart"], lots.draw(family, about["draw"]))
                self.assertEqual(
                    [a["task"] for a in about["agents"]], lots.tasks(family, about["chart"], about["mode"], "<folder>")
                )
                self.assertTrue(all(about["model"] in a["model"] for a in about["agents"]))
                for module in sum(about["chart"], []):
                    self.assertIn(f"{about['family']}/{module}.py", files)

    def test_no_agent_left_its_folder(self):
        for name, files in PROGRAMS.items():
            recordings = [store.events(text) for path, text in files.items() if path.startswith("agent-")]
            self.assertEqual(len(recordings), len(json.loads(files["package.json"])["agents"]))
            for events in recordings:
                self.assertEqual(left_folder(events), [], name)
                self.assertTrue(any("answer" in e for e in events), name)

    def test_nothing_private(self):
        for path in lots.ROOT.rglob("*"):
            if (
                path.is_file()
                and path.suffix in (".jsonl", ".json", ".py", ".md", ".svg", ".toml", ".yml")
                and not {".git", "tests", "recordings.py"} & set(path.parts)
            ):
                found = PRIVATE.search(path.read_text(encoding="utf-8"))
                self.assertIsNone(found, f"{path}: {found}")


class Packed(unittest.TestCase):
    def test_packing_and_unpacking_changes_no_byte(self):
        odd = {"a/x.py": "a\r\nb\u2028\x85c\n", "a/deep/\xfc.md": "", "b/agent-1.jsonl": '{"say": "\\n"}\n'}
        with tempfile.TemporaryDirectory() as folder:
            store.write(odd, Path(folder, "in"))
            store.pack(Path(folder, "in"), Path(folder, "odd.jsonl"))
            with mock.patch.object(store, "DATA", Path(folder)):
                again = store.programs("odd")
            self.assertEqual({f"{name}/{p}": text for name, files in again.items() for p, text in files.items()}, odd)
            for path, text in odd.items():
                self.assertEqual(Path(folder, "in", path).read_bytes(), text.encode())

    def test_the_example_folder_is_the_program_of_the_picture(self):
        folder = lots.ROOT / "example"
        plain = {p.relative_to(folder).as_posix(): p.read_text(encoding="utf-8") for p in folder.rglob("*.*")}
        owners = plain.pop("owners.txt")
        self.assertEqual(plain, PROGRAMS[page.middle(numbers.everything())["id"]])
        chart = json.loads(plain["package.json"])["chart"]
        self.assertEqual(owners, "".join(f"agent-{i}: {' '.join(hand)}\n" for i, hand in enumerate(chart, 1)))


class Readme(unittest.TestCase):
    def test_every_result_is_a_fresh_computation(self):
        for part in numbers.readme_parts(numbers.everything()):
            self.assertTrue((part) in README, part)
        details = (lots.ROOT / "docs" / "numbers.md").read_text(encoding="utf-8")
        self.assertEqual(details, numbers.details(numbers.everything()))


if __name__ == "__main__":
    unittest.main()
