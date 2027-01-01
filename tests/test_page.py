"""The map must come from the code alone, and the page must work without the internet."""

import contextlib
import io
import json
import re
import shlex
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from team_shaped import __main__ as cli
from team_shaped import draw, lots, numbers, page, store

NAME = "textkit-01-parallel-haiku"
FILES = store.programs("open")[NAME]


class Map(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.row = numbers.row(NAME, FILES)

    def test_who_wrote_what_changes_only_the_colours(self):
        real = self.row["chart"]
        other = [[real[j][i] for j in range(3)] for i in range(3)]  # everybody gets one module of each agent

        def without_colours(chart):
            text = draw.political_map(self.row["common"], chart, 420, 360)
            return re.sub(r'<g class="team"( mask="[^"]*")?>.*?</g>', "", text)

        self.assertEqual(without_colours(real), without_colours(other))
        self.assertNotEqual(
            draw.political_map(self.row["common"], real, 420, 360),
            draw.political_map(self.row["common"], other, 420, 360),
        )

    def test_modules_with_common_code_are_neighbours(self):
        at = draw.places(
            {("a", "b"): 0.4, ("a", "c"): 0.0, ("b", "c"): 0.0, ("a", "d"): 0.0, ("b", "d"): 0.0, ("c", "d"): 0.4}
        )
        near, far = abs(at["a"] - at["b"]), min(abs(at[x] - at[y]) for x in "ab" for y in "cd")
        self.assertLess(2 * near, far)

    def test_the_cells_share_the_whole_frame(self):
        at = {"a": (10, 10), "b": (90, 20), "c": (50, 80)}

        def size(cell):
            return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(cell, cell[1:] + cell[:1]))) / 2

        self.assertAlmostEqual(sum(map(size, draw.nearest(at, 100, 100).values())), 100 * 100)


class Commands(unittest.TestCase):
    def run_it(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            cli.main(list(args))
        return out.getvalue()

    def test_demo_builds_one_file_without_links(self):
        with tempfile.TemporaryDirectory() as folder:
            target, picture = Path(folder, "page.html"), Path(folder, "map.svg")
            self.run_it("demo", "--no-browser", "--out", str(target), "--picture", str(picture))
            text, drawn = target.read_text(encoding="utf-8"), picture.read_text(encoding="utf-8")
        self.assertEqual(drawn, Path(lots.ROOT, "docs", "map.svg").read_text(encoding="utf-8"), "an old picture")
        self.assertEqual(text.count('class="mini"'), sum(len(store.programs(stage)) for stage in numbers.STAGES))
        self.assertNotIn("[[", text.split("<script>")[0])
        self.assertEqual(re.findall(r'(?:src|href)="(?!#)[^"]*"', text), [])
        self.assertIn("<td>36 of 36 agents</td>", page.as_html("| a |\n| - |\n| 36 of 36 agents |"))
        for part in numbers.readme_parts(numbers.everything())[2:4]:  # the page has the same tables as the README
            self.assertIn(page.as_html(part), text)
        self.assertEqual(text.count('class="dot'), text.count('class="mini"'))
        data = json.loads(re.search(r"const DATA=(\{.*?\}),RIDDLES=", text, re.S)[1])
        for r in sum(numbers.everything().values(), []):
            shown = data[r["id"]]
            self.assertEqual((shown["way"], shown["model"], shown["right"]), (r["mode"], r["model"], r["right"]))
            self.assertEqual((shown["same"], shown["other"]), (numbers.percent(r["same"]), numbers.percent(r["other"])))

    def test_the_riddles_begin_with_the_last_test(self):
        def program(mode, gap):
            return {"id": f"{mode}{gap}", "mode": mode, "gap": gap}

        old, new = [program("parallel", 9), program("solo", 1)], [program("parallel", g) for g in (3, 1, 2)]
        self.assertEqual(
            page.riddles({"open": old, "sealed": new}), ["parallel2", "parallel3", "parallel1", "parallel9"]
        )

    def test_scan_your_own_package(self):
        with tempfile.TemporaryDirectory() as folder:
            owners, target = Path(folder, "owners.txt"), Path(folder, "map.svg")
            store.write(FILES, folder)
            chart = json.loads(FILES["package.json"])["chart"]
            owners.write_text(
                "".join(f"agent-{i}: {' '.join(hand)}\n" for i, hand in enumerate(chart)), encoding="utf-8"
            )
            text = self.run_it("scan", f"{folder}/textkit", "--owners", str(owners), "--out", str(target))
            self.assertIn("22% for modules of the same owner, 5% for different owners", text)
            self.assertTrue(target.read_text(encoding="utf-8").startswith("<svg"))

    def test_the_example_in_the_readme_shows_what_scan_really_prints(self):
        command = "python -m team_shaped scan example/dnsrecords --owners example/owners.txt"
        readme = (lots.ROOT / "README.md").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as folder, contextlib.chdir(lots.ROOT):
            text = self.run_it(*command.split()[3:], "--out", f"{folder}/map.svg").replace(f"{folder}/", "")
        self.assertTrue(f"```\n{command}\n```\n\n```\n{text}```\n" in readme, text)

    def scan(self, owners, files):
        """What `scan` prints or complains about for a small package, and its map."""
        with tempfile.TemporaryDirectory() as folder:
            for name, text in files.items():
                Path(folder, "pkg", name).parent.mkdir(parents=True, exist_ok=True)
                Path(folder, "pkg", name).write_text(text, encoding="utf-8")
            Path(folder, "owners.txt").write_bytes(owners if isinstance(owners, bytes) else owners.encode())
            command = ["scan", f"{folder}/pkg", "--owners", f"{folder}/owners.txt", "--out", f"{folder}/map.svg"]
            try:
                return self.run_it(*command), Path(folder, "map.svg").read_text(encoding="utf-8")
            except SystemExit as stop:
                return str(stop), None

    def test_scan_says_what_is_wrong(self):
        files = {"a.py": "def f(x):\n    return x\n", "b.py": "", "sub/c.py": "from ..a import f\n", "bad.py": "x = ("}
        for owners, words in {
            "ann: a b": "at least two owners",
            "ann: a\nbob: b": "one of them with two modules",
            "": "at least two owners",
            "ann: a b\nbob: bad": "no readable Python module 'bad'",
            "ann: a b\nbob: sub.c a": "a stands in",
            "ann: a b\nbob sub.c": "no colon after the owner: 'bob sub.c'",
        }.items():
            self.assertIn(words, self.scan(owners, files)[0])
        text = self.scan("# who wrote what\nann: a.py, b\n\nbob: sub.c", files)[0]
        self.assertIn("The map is in", text)
        self.assertIn("Not counted, because Python cannot read it: bad.py", text)
        self.assertIn("this can easily be luck", text)

    def test_scan_takes_paths_in_the_owners_file_and_warns_about_a_folder_src(self):
        files = {"src/pkg/__init__.py": "", "src/pkg/a.py": "x = 1\n", "src/pkg/b.py": "", "src/pkg/c.py": ""}
        text, _ = self.scan("ann: src/pkg/a.py src.pkg.b\nbob: src\\pkg\\c.py", files)
        self.assertIn("The map is in", text)
        self.assertRegex(text, "only when you scan the folder .*/src\n")

    def test_scan_names_only_copies_of_different_owners(self):
        body = "def f(x):\n    return [i * 7 for i in range(x) if i % 3 == 1 and i != 5 or x > 10]\n"
        files = {"a.py": body, "b.py": body, "sub/__init__.py": body, "d.py": "", "\xfc.py": body}
        text, _ = self.scan("ann: a b\nbob: d sub", files)
        self.assertNotIn("f in a.py and f in b.py", text)
        self.assertIn("f in a.py and f in sub/__init__.py. Used by ann, bob", text)
        self.assertNotIn("\xfc.py", text)

    def test_a_console_without_the_letter_does_not_stop_the_scan(self):
        out = io.TextIOWrapper(io.BytesIO(), encoding="ascii")
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(out):
            for name in ("a", "b", "c"):
                Path(folder, f"{name}.py").write_text(
                    "def g\xfc(x):\n    return [x * 3, x + 4, x - 5, x / 6]\n", "utf-8"
                )
            Path(folder, "owners.txt").write_text("Zo\xeb: a b\nbob: c\n", encoding="utf-8")
            cli.main(["scan", folder, "--owners", f"{folder}/owners.txt", "--out", f"{folder}/map.svg"])
        out.flush()
        self.assertIn(b"Used by Zo\\xeb, bob", out.buffer.getvalue())

    def test_without_the_recorded_programs_there_is_one_clear_sentence(self):
        with mock.patch.object(store, "DATA", Path("nowhere")), self.assertRaises(SystemExit) as stop:
            self.run_it("numbers")
        self.assertIn("clone of the repository", str(stop.exception))

    def test_scan_reads_the_files_that_windows_writes(self):
        files = {"a.py": "x = 1\n", "b.py": "y = 2\n", "c.py": "z = 3\n"}
        for name in ("utf-8-sig", "utf-16", "cp1252"):
            text, picture = self.scan("Zo\xeb: a b\r\nJ\xfcrgen: c\r\n".encode(name), files)
            self.assertIn("The map is in", text, name)
            self.assertIn(">J\xfcrgen<", picture, name)

    def test_scan_with_more_owners_than_colours(self):
        """Colours of more than three owners are hard to tell apart, so each town also shows the number of its owner."""
        body = "def f{0}(x):\n    return [i * 7 for i in range(x) if i % 3 == 1 and i != 5 or x > 10]\n"
        files = {f"m{i}.py": body.format(i) for i in range(10)}
        text, picture = self.scan("".join(f"owner-{i}: m{i} m{i + 5}\n" for i in range(5)), files)
        self.assertIn("the same code twice: f0 in m0.py and f1 in m1.py. Used by owner-0, owner-1", text)
        for i in range(5):
            self.assertIn(f">owner-{i}<", picture)
            self.assertEqual(picture.count(f">{i + 1}</text>"), 3)  # two towns and the key

    def test_a_missing_file_gives_one_line(self):
        for folder, words in (("nowhere", "nowhere is not a folder"), (str(lots.ROOT / "team_shaped"), "nofile.txt")):
            with self.assertRaises(SystemExit) as stop:
                self.run_it("scan", folder, "--owners", "nofile.txt")
            self.assertIn(words, str(stop.exception))

    def test_unpack_writes_plain_files(self):
        few = {stage: "" for stage in ("open",)}
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(numbers, "STAGES", few):
            with mock.patch.object(store, "programs", return_value={NAME: FILES}):
                self.assertIn("1 programs", self.run_it("unpack", folder))
            path = Path(folder, "open", NAME, "textkit", "__init__.py")
            self.assertEqual(path.read_text(encoding="utf-8"), FILES["textkit/__init__.py"])

    def test_lottery_shows_the_texts(self):
        text = self.run_it("lottery", "httpfields", "1", "--mode", "base")
        self.assertEqual(text.count("text for agent"), 4)
        self.assertIn(lots.spec(lots.read_family("httpfields"), lots.draw(lots.read_family("httpfields"), 1)), text)

    def test_the_test_can_be_repeated_with_new_agents(self):
        """`lottery --folder` makes the folder. After the agents, the `scan` command that it prints must work."""
        with tempfile.TemporaryDirectory() as top:
            folder = f"{top}/my new"
            text = self.run_it("lottery", "textkit", "1", "--folder", folder)
            with self.assertRaisesRegex(SystemExit, "is there already"):
                self.run_it("lottery", "textkit", "1", "--folder", folder)
            self.assertEqual(text.count("You are one of 3 programmers"), 3)
            command = shlex.split(re.search(r"python -m team_shaped (scan .+ --owners .+)\n", text)[1])
            self.assertTrue(Path(command[1]).parent.joinpath("SPEC.md").is_file())
            self.assertIn(f"Your folder: {Path(command[1]).parent.as_posix()}\n", text)
            for file, data in FILES.items():
                if file.startswith("textkit/"):
                    Path(command[1], file.removeprefix("textkit/")).write_text(data, encoding="utf-8")
            result = self.run_it(*command, "--out", f"{folder}/map.svg")
            self.assertIn("Code in common: ", result)
            self.assertIn("agent-3", Path(folder, "map.svg").read_text(encoding="utf-8"))

    def test_the_first_riddles_are_the_easy_ones(self):
        every = {r["id"]: r for some in numbers.everything().values() for r in some}
        order = [every[name] for name in page.riddles(numbers.everything())]
        self.assertTrue(all(r["right"] == 3 for r in order[:12]))
        self.assertTrue(any(r["right"] < 3 for r in order[12:]))

    def test_the_terminal_shows_the_main_numbers(self):
        text = numbers.in_short(numbers.everything())
        self.assertIn(
            "second sealed list: the modules of 36 of 36 agents. Two modules by the same agent have 5.2", text
        )


if __name__ == "__main__":
    unittest.main()
