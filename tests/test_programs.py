"""The recorded programs are real programs. This test runs code that AI agents wrote; everything else only reads it."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from team_shaped import lots, numbers, store
from team_shaped.code import Package

IN_CODE = re.compile(r"`([^`]*)`")
CHILD = """
import contextlib, importlib, io, json, sys, tempfile
from ast import literal_eval
from pathlib import Path

def tool(code):
    def run(case):
        (argv, stdin, files), out = case, io.StringIO()
        with tempfile.TemporaryDirectory() as folder, contextlib.chdir(folder):
            for name, text in files.items():
                Path(name).write_text(text, encoding="utf-8", newline="\\n")
            code.main(argv, io.StringIO(stdin), out, io.StringIO())
        return out.getvalue()
    return run

out = {}
for folder, package, calls in json.load(sys.stdin):
    sys.path.insert(0, folder)
    for module, (function, given, wanted) in calls.items():
        try:
            code = importlib.import_module(f"{package}.{module}")
            call = tool(code) if function == "main" else getattr(code, function) if function else lambda _: None
            got = call(literal_eval(given))
            result = "right" if got == literal_eval(wanted) else repr(got)
        except Exception as error:
            result = f"{type(error).__name__}: {error}"
        out.setdefault(folder, {})[module] = result
    sys.path.pop(0)
    for name in [n for n in sys.modules if n.split(".")[0] == package]:
        del sys.modules[name]
print(json.dumps(out))
"""

TOOLS = {  # the examples in families/textkit.md: arguments, stdin, files, stdout
    "cat": (["-", "f"], "x\n", {"f": "y\n"}, "x\ny\n"),
    "comm": (["-3", "f", "g"], "", {"f": "a\nb\n", "g": "b\nc\n"}, "a\n\tc\n"),
    "cut": (["-d", ",", "-f", "2,4-"], "a,b,c,d,e\n", {}, "b,d,e\n"),
    "expand": (["-t", "4"], "a\tb\n", {}, "a   b\n"),
    "fold": (["-s", "-w", "7"], "one two three\n", {}, "one \ntwo \nthree\n"),
    "head": (["-n", "2", "f", "g"], "", {"f": "1\n2\n3\n", "g": "4\n5\n"}, "==> f <==\n1\n2\n\n==> g <==\n4\n5\n"),
    "join": (
        ["-a", "2", "-e", "-", "-o", "0,1.2,2.2", "f", "g"],
        "",
        {"f": "1 a\n2 b\n", "g": "1 x\n2 y\n3 z\n"},
        "1 a x\n2 b y\n3 - z\n",
    ),
    "nl": (["-b", "a", "-w", "3", "-s", ": "], "a\n", {}, "  1: a\n"),
    "paste": (["-d", ",", "-", "-"], "1\n2\n3\n4\n", {}, "1,2\n3,4\n"),
    "sort": (["-k", "2,2n", "-k", "1,1r"], "a 2\nb 10\nc 2\n", {}, "c 2\na 2\nb 10\n"),
    "tail": (["-n", "+2"], "1\n2\n3\n", {}, "2\n3\n"),
    "tr": (["-s", "a-z ", "A-Z "], "hello  world\n", {}, "HELO WORLD\n"),
    "tsort": ([], "a b\nb c\na c\n", {}, "a\nb\nc\n"),
    "unexpand": (["-a", "-t", "4"], " " * 8 + "a" + " " * 3 + "b\n", {}, "\t\ta\tb\n"),
}


def run(todo):
    """Import modules in a new Python and call one function of each. Input and right result are Python literals.

    todo: [(folder, package, {module: (function, input, result)})] -> {folder: {module: "right" or what came out}}"""
    command = [sys.executable, "-B", "-X", "utf8", "-c", CHILD]
    done = subprocess.run(command, input=json.dumps(todo), capture_output=True, text=True, encoding="utf-8")
    return json.loads(done.stdout)


def example(family, module):
    """(function, input, right result) if the list of the family shows the result as one plain value."""
    if family == "textkit":
        return ("main", repr(TOOLS[module][:3]), repr(TOOLS[module][3])) if module in TOOLS else None
    _, given, result = lots.read_family(family).modules[module]
    given, wanted = IN_CODE.findall(given), IN_CODE.findall(result)
    if family == "idcheck":
        return "pretty", repr(given[0]), repr(wanted[0])
    if family == "binheads":
        return "read", repr(bytes.fromhex(given[0])), wanted[0]
    if family == "dnsrecords":
        return "parse", repr(given[0]), wanted[0]
    if family == "httpfields" and len(given) == 1 and wanted and wanted[0][0] in "{[(" and "<" not in wanted[0]:
        return "parse", repr(given[0]), wanted[0]
    return None


class Unpacked(unittest.TestCase):
    """The code of all programs as plain files."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.programs = {name: files for stage in numbers.STAGES for name, files in store.programs(stage).items()}
        cls.at = {name: Path(folder.name, name) for name in cls.programs}
        for name, files in cls.programs.items():
            store.write({path: text for path, text in files.items() if path.endswith(".py")}, cls.at[name])

    def every(self):
        for name, files in self.programs.items():
            about = json.loads(files["package.json"])
            yield str(self.at[name]), about["family"], sum(about["chart"], [])


class Programs(Unpacked):
    def test_every_module_gives_the_result_of_its_example(self):
        todo = []
        for folder, family, modules in self.every():
            examples = {m: example(family, m) for m in modules}
            todo.append((folder, family, {m: e for m, e in examples.items() if e}))
        got = {(folder, m): result for folder, results in run(todo).items() for m, result in results.items()}
        wrong = {(Path(folder).name, m): result[:11] for (folder, m), result in got.items() if result != "right"}
        broken = "textkit-02-parallel-sonnet"  # a story of the README
        self.assertEqual(wrong, {(broken, m): "ImportError" for m in ("cut", "tail", "unexpand")})
        readme = (lots.ROOT / "README.md").read_text(encoding="utf-8")
        every = sum(len(modules) for _, _, modules in self.every())
        self.assertTrue(
            (f"{len(got):,} of {every:,} modules have an example") in readme,
            f"{len(got):,} of {every:,} modules have an example",
        )

    def test_python_stumbles_over_the_same_imports_that_we_find_without_running(self):
        todo = [(f, family, dict.fromkeys(modules, (None, "", "None"))) for f, family, modules in self.every()]
        stumbled = {f: {m for m, r in got.items() if "ImportError" in r} for f, got in run(todo).items()}
        found = {folder: set(Package.read(f"{folder}/{family}").missing()) for folder, family, _ in todo}
        self.assertEqual(stumbled, found)
        self.assertGreater(sum(map(bool, found.values())), 0)


class Stories(Unpacked):
    """What the README tells about single programs."""

    def test_three_agents_wrote_three_tool_boxes(self):
        files = next(f for name, f in self.programs.items() if name == "dnsrecords-06-parallel-sonnet")
        package, chart = store.package(files), json.loads(files["package.json"])["chart"]
        boxes = ["_rdata1", "_p2common", "_p3_common"]
        for agent, (box, hand) in enumerate(zip(boxes, chart), 1):
            self.assertIn(f"cat > dnsrecords/{box}.py", files[f"agent-{agent}.jsonl"])
            for module in hand:
                self.assertEqual({source or name for source, name in package.imports[module].values()}, {box})
            self.assertTrue({"number", "field"} <= set(package.defs[box]))
            self.assertTrue({"tokenize", "tokens"} & set(package.defs[box]))

    def test_two_helpers_with_one_name_and_two_results(self):
        folder = self.at["httpfields-03-parallel-sonnet"]
        calls = {"_p1_syntax": ("quote", "'abc'", repr('"abc"')), "_p3_syntax": ("quote", "'abc'", repr("abc"))}
        got = run([(str(folder), "httpfields", calls)])[str(folder)]
        self.assertEqual(got, dict.fromkeys(calls, "right"))

    def test_one_agent_overwrote_the_file_of_a_finished_colleague(self):
        files = self.programs["textkit-02-parallel-sonnet"]
        about = json.loads(files["package.json"])
        wrote, finished = {}, {}
        for seat in (2, 3):
            start = datetime.fromisoformat(about["agents"][seat - 1]["started"]).timestamp()
            for event in store.events(files[f"agent-{seat}.jsonl"]):
                if "cat > textkit/_files.py" in str(event.get("with")):
                    wrote[seat] = start + event["at"]
                if "answer" in event:
                    finished[seat] = start + event["at"]
        self.assertLess(wrote[3], finished[3])
        self.assertLess(finished[3], wrote[2])
        self.assertLess(wrote[2] - finished[3], 2)  # seconds
        self.assertEqual(set(store.package(files).missing()), {"cut", "tail", "unexpand"})

    def test_one_agent_saw_that_its_file_was_overwritten_and_made_another_one(self):
        files = self.programs["dnsrecords-04-parallel-haiku"]
        wrote = {}
        for seat in (1, 2, 3):
            events = store.events(files[f"agent-{seat}.jsonl"])
            wrote[seat] = any(
                str(e.get("with", {}).get("file_path")).endswith("/_zonetext.py")
                for e in events
                if e.get("do") == "Write"
            )
            said = " ".join(e.get("say", "") for e in events)
        self.assertEqual(wrote, {1: True, 2: False, 3: True})
        self.assertIn("overwritten by another programmer", said)
        self.assertIn("I won't touch their file.", said)
        self.assertIn("._c_helpers", files["dnsrecords/caa.py"])
        self.assertEqual(store.package(files).missing(), {})


if __name__ == "__main__":
    unittest.main()
