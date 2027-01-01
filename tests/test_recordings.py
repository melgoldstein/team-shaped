"""What may be published, and which runs count."""

import json
import tempfile
import unittest
from pathlib import Path

from team_shaped import recordings as rec


class Cleaning(unittest.TestCase):
    clean = rec.Cleaner("C:/Users/jane/work/p1a2b3", home="C:/Users/jane")

    def test_every_spelling_of_the_folder_is_replaced(self):
        for path in (
            "C:/Users/jane/work/p1a2b3/x.py",
            r"C:\Users\jane\work\p1a2b3/x.py",
            "/c/Users/jane/work/p1a2b3/x.py",
            r"C:\\Users\\jane\\work\\p1a2b3/x.py",
            "c:/users/jane/work/p1a2b3/x.py",
            r"C:\\Users/jane\work/p1a2b3/x.py",
            r"..\jane\work\p1a2b3/x.py",
            r"work\p1a2b3/x.py",
            r"work\\p1a2b3/x.py",
        ):
            self.assertEqual(self.clean(path), "<folder>/x.py")

    def test_other_paths_the_user_name_and_mail_are_replaced(self):
        text = (
            "drwx 1 jane 197609 in /c/Users/jane/secret/plan.txt, JANE@mail.host.org, but Janet and a@example.com stay"
        )
        self.assertEqual(self.clean(text), "drwx 1 <user> 197609 in <path>, <email>, but Janet and a@example.com stay")

    def test_a_neighbour_with_a_longer_name_is_another_folder(self):
        self.assertEqual(self.clean(r"C:\\Users/jane/work/p1a2b34/x.py and /c/Users/jane\work"), "<path> and <path>")

    def test_nested_tool_input(self):
        self.assertEqual(self.clean({"a": ["C:/Users/jane/x"], "n": 3}), {"a": ["<path>"], "n": 3})


class StayInTheFolder(unittest.TestCase):
    def test_inside(self):
        for command in (
            "cd <folder> && cat SPEC.md && ls -R .",
            "cd <folder>/pkg; cat ../SPEC.md; cd .. && ./py tmp/t.py",
            "cd <folder>/pkg && (cd .. && ./py tmp/a.py) && cat ../SPEC.md",
            'ls "<folder>/tmp" 2>/dev/null',
            'mkdir "<folder>/a" && cat > "<folder>/a/b" <<EOF\nx\nEOF\necho ok',
            "cd <folder> && cd pkg/.. && cat ./SPEC.md",
            "cd <folder> && cat > tmp/x.py <<'EOF'\nopen('/tmp/y'); '../../z'\nEOF\n./py tmp/x.py",
        ):
            self.assertIsNone(rec.escapes(command), command)

    def test_outside(self):
        for command in (
            "cd <folder> && cat ../other/x.py",
            "cd <folder>/pkg && cat ../../x",
            "ls",
            "cat /tmp/t.py; ls <folder>",
            "cd <folder> && cd .. && ls",
            "cat <path>/notes.md <folder>/x",
            "cd <folder>; curl http://x.org",
            "cd /c/windows; ls <folder>",
            "cd <folder> && (cd pkg && ls) && cat ../x",
            "cd <folder> && cat /etc/passwd",
            "cd <folder> && ls / && ls pkg",
            "cd <folder> && cat C:/windows/win.ini",
            "cd <folder> && ./py - <<'EOF'\nopen('C:/windows/win.ini')\nEOF",
            "cd <folder> && ./py -c 'import urllib.request'",
            "cd <folder> && pushd /c/work && ls",
            "cd <folder>/pkg && ls ../..",
            "cd <folder> && cat $OLDPWD/x",
            "cd <folder> && cat ~root/x",
            "cd <folder> && cd - && ls",
            "cd <folder> && cd && ls",
            "ls <folder>; ls",
            "cat secret.txt && cd <folder>",
            "find / -name x.py; ls <folder>",
            *(f"cd <folder> && {word} x" for word in ("wget", "pip install", "npm i", "git clone", "mktemp")),
            *(f"cd <folder> && cat {place}/x" for place in ("$HOME", "${TMP}", "$TEMP", "<user>", "AppData", "/tmp")),
            *(f"cd <folder> && ./py -c 'import {lib}'" for lib in ("socket", "requests", "http.client")),
        ):
            self.assertIsNotNone(rec.escapes(command), command)

    def test_other_tools(self):
        for tool, given, fine in (
            ("Read", {"file_path": "<folder>/a"}, True),
            ("ToolSearch", "(not kept)", True),
            ("Read", {"file_path": "<path>"}, False),
            ("Write", {"file_path": "<folder>/../b"}, False),
            ("Edit", {}, False),
            ("Glob", "(not kept)", False),
            ("WebSearch", "(not kept)", False),
        ):
            self.assertEqual(rec.left_folder([{"do": tool, "with": given}]) == [], fine, (tool, given))


class Reading(unittest.TestCase):
    def test_only_task_words_calls_and_results_are_kept(self):
        def line(kind, content, second, **more):
            return json.dumps(
                {
                    "type": kind,
                    "timestamp": f"2026-01-01T00:00:{second:02d}.000Z",
                    "message": {"content": content, **more},
                }
            )

        raw = [
            line("user", "harness text + task", 0),
            line("system", [{"type": "text", "text": "SYSTEM"}], 0),
            line("user", [{"type": "text", "text": "SYSTEM"}], 0),
            json.dumps({"type": "attachment", "timestamp": "2026-01-01T00:00:00.000Z", "attachment": "SYSTEM"}),
            line(
                "assistant",
                [{"type": "thinking", "thinking": "HIDDEN"}],
                1,
                id="m1",
                model="m",
                usage={"output_tokens": 5},
            ),
            line(
                "assistant",
                [
                    {"type": "text", "text": "I start."},
                    {"type": "tool_use", "id": "1", "name": "ToolSearch", "input": {"q": "SECRET"}},
                ],
                2,
                id="m1",
                model="m",
                usage={"output_tokens": 7},
            ),
            line("user", [{"type": "tool_result", "tool_use_id": "1", "content": "LIST OF TOOLS"}], 3),
            line(
                "assistant",
                [{"type": "tool_use", "id": "2", "name": "SubagentHandback", "input": {"message": "Done."}}],
                4,
                id="m2",
                model="m",
                usage={"output_tokens": 2},
            ),
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "agent.jsonl")
            path.write_text("\n".join(raw), encoding="utf-8")
            head, events = rec.read_transcript(path, "the task", folder)
        self.assertEqual(
            (head["model"], head["seconds"], head["output_tokens"], head["task"]), ("m", 4.0, 9, "the task")
        )
        self.assertEqual([next(iter(set(e) - {"at", "with"})) for e in events], ["say", "do", "got", "answer"])
        for word in ("SYSTEM", "HIDDEN", "SECRET", "LIST OF TOOLS", "harness"):
            self.assertNotIn(word, json.dumps(events))


TASK = "Write a and b. " + "Take your time and work with care. " * 9 + "Then stop."


class Counting(unittest.TestCase):
    """A program counts only when every agent got its task, stayed in its folder, answered, and wrote its modules."""

    def collect(
        self,
        task=TASK,
        command="cat <folder>/x",
        answer=True,
        modules="ab",
        transcripts=1,
        frames=("You work.",),
        mode="solo",
    ):
        def line(kind, content):
            return json.dumps({"type": kind, "timestamp": "2026-01-01T00:00:00Z", "message": {"content": content}})

        with tempfile.TemporaryDirectory() as top:
            folder, runs, out = Path(top, "p1a2b3"), Path(top, "runs"), Path(top, "out")
            Path(folder, "fam").mkdir(parents=True)
            runs.mkdir()
            for name in ["__init__", *modules]:
                Path(folder, "fam", f"{name}.py").write_text("" if name == "__init__" else "x = 1\n", encoding="utf-8")
            use = {"type": "tool_use", "id": "1", "name": "Bash"}
            use["input"] = {"command": command.replace("<folder>", folder.as_posix())}
            done = {"type": "tool_use", "id": "2", "name": rec.ANSWER, "input": {"message": "Done."}}
            for i, frame in enumerate(frames * transcripts):
                about = {"description": f"fam-01-solo-haiku#{i % len(frames)}"}
                Path(runs, f"agent-{i}.meta.json").write_text(json.dumps(about), encoding="utf-8")
                text = [line("user", f"{frame}\n{task}"), line("assistant", [use, done] if answer else [use])]
                Path(runs, f"agent-{i}.jsonl").write_text("\n".join(text), encoding="utf-8")
            Path(folder, "NOTES.md").write_text("# Helpers\n", encoding="utf-8")
            Path(folder, "fam", "__pycache__").mkdir()
            Path(folder, "fam", "__pycache__", "a.cpython-312.pyc").write_text("", encoding="utf-8")
            build = {"id": "fam-01-solo-haiku", "folder": str(folder), "family": "fam", "draw": 1, "mode": mode}
            build |= {"model": "haiku", "chart": [["a"], ["b"]], "tasks": [TASK] * len(frames)}
            problems = rec.collect(runs, [build], out, never="the secret idea")
            saved = {p.relative_to(out).as_posix(): p.read_text(encoding="utf-8") for p in out.rglob("*.*")}
        return " ".join(problems[0][1]) if problems else "", saved

    def test_a_good_program_is_saved(self):
        problems, saved = self.collect()
        self.assertEqual(problems, "")
        home = "fam-01-solo-haiku/"
        self.assertEqual({home + n for n in ("package.json", "agent-1.jsonl")}, {n for n in saved if "/fam/" not in n})
        self.assertEqual(saved[home + "fam/__init__.py"], rec.EMPTY)
        self.assertIn('"cat <folder>/x"', saved[home + "agent-1.jsonl"])

    def test_the_reasons_why_a_program_does_not_count(self):
        for reason, case in (
            ("did not get exactly its task", {"task": TASK.replace("b.", "c.", 1)}),
            ("did not get exactly its task", {"task": TASK.replace("Then stop.", "Then go on.")}),
            ("did not get exactly its task", {"task": TASK + " Prefer your own helper functions."}),
            ("did not get exactly its task", {"frames": ("This is about the secret idea.",)}),
            ("no answer", {"answer": False}),
            ("left its folder", {"command": "cat <folder>/../other"}),
            ("missing b.py", {"modules": "a"}),
            ("0 transcripts", {"transcripts": 0}),
            ("2 transcripts", {"transcripts": 2}),
        ):
            problems, saved = self.collect(**case)
            self.assertIn(reason, problems)
            self.assertEqual(saved, {}, reason)

    def test_what_is_saved_for_the_other_ways_of_working(self):
        files = {"package.json", "fam/__init__.py", "fam/a.py", "fam/b.py"}
        for mode, more in {
            "notes": {"agent-1.jsonl", "agent-2.jsonl", "NOTES.md"},
            "base": {"agent-0.jsonl", "agent-1.jsonl"},  # agent 0 writes the helpers for the others
        }.items():
            problems, saved = self.collect(mode=mode, frames=("You work.", "You work."))
            self.assertEqual((problems, set(saved)), ("", {f"fam-01-solo-haiku/{name}" for name in files | more}))

    def test_the_words_before_the_task_must_be_the_same_for_all(self):
        self.assertEqual(self.collect(frames=("You work.", "You work."))[0], "")
        self.assertIn("words before the task", self.collect(frames=("You work.", "You work alone."))[0])


if __name__ == "__main__":
    unittest.main()
