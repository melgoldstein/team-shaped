"""Turn the raw transcripts of Claude Code into recordings that can be published.

A raw transcript holds much more than the work: system texts, lists of tools, paths of
this computer. Only four things are kept: the task, what the agent said, its tool calls,
and their results. Thinking is not kept. Every path of this computer, the user name and
real email addresses are replaced.

    python -m team_shaped.recordings TRANSCRIPTS BUILDS.json OUT [WORDS THAT NO AGENT MAY HAVE SEEN]

writes the programs into the folder OUT and packs them into OUT.jsonl.
"""

import json
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

from .store import pack

KEEP = {"Read", "Write", "Edit", "Bash"}  # of other tools only the name is kept
ANSWER = "SubagentHandback"  # the tool that carries the last answer
EMPTY = "# This file was empty.\n"  # some ways to upload a folder lose empty files
OUTSIDE = re.compile(
    r"<path>|<user>|scratchpad|AppData|~\w*/|\$\{?(HOME|OLDPWD|TMP|TEMP|TMPDIR)\b"
    r"|\b(mktemp|curl|wget|pip|npm|git|pushd)\b|\bcd\s*-?\s*(&&|[;|\n]|$)"
    r"|(?<![\w.<>:/\\-])/(etc|usr|bin|opt|mnt|proc|sys|var|home|root|tmp|[a-z]/\w|Users|Windows)\b"
    r"|\b(ls|cd|find|cat|du|tree)\s+(-\S+\s+)*/(\s|$)"
)
PROGRAM = re.compile(  # also inside program text
    r"(?<![A-Za-z<])[A-Za-z]:[\\/]{1,2}\w|\b(urllib\.request|http\.client|requests|socket)\b"
)
MOVE = re.compile(r"""\bcd\s+("[^"]*"|'[^']*'|[^\s;&|)]+)|(?<![\w.])((?:\.\./)*\.\.(?![\w.])/?)|([()])""")
HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n.*?\n\s*\1\b", re.S)


def anyhow(path):
    """A pattern for one folder in every spelling: C:/a/b, C:\\a\\b, /c/a/b, doubled backslashes, and mixtures."""
    drive, *parts = Path(path).as_posix().split("/")
    start = f"(?:{re.escape(drive)}|/{re.escape(drive[0])})" if drive.endswith(":") else re.escape(drive)
    return start + "".join(r"[\\/]+" + re.escape(part) for part in parts)


class Cleaner:
    def __init__(self, folder, home=None):
        home = Path(home or Path.home())
        relative = r"(?:[\w.-]+[\\/]+)+" + re.escape(Path(folder).name)  # notes of Claude Code: ..\a\folder, a\folder
        self.folder = re.compile(f"(?:{anyhow(folder)}|{relative})" + r"(?![\w-])", re.I)
        self.home = re.compile(anyhow(home) + r"[^\s'\"`,;:)\]]*", re.I)
        self.user = re.compile(rf"(?<![A-Za-z]){re.escape(home.name)}(?![a-z])", re.I)
        self.email = re.compile(r"[\w.+-]+@(?!(?:[\w-]+\.)*example\.)[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}", re.I)

    def __call__(self, value):
        if isinstance(value, dict):
            return {k: self(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self(v) for v in value]
        if not isinstance(value, str):
            return value
        value = self.home.sub("<path>", self.folder.sub("<folder>", value))
        return self.user.sub("<user>", self.email.sub("<email>", value))


def plain(content):
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", f"({b.get('type')})") for b in content or [])


def read_transcript(path, task, folder):
    """One raw transcript -> (head, events), cleaned."""
    clean, events, tokens, model, start = Cleaner(folder), [], {}, None, None
    names = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        message = record.get("message") or {}
        if "timestamp" not in record or record["type"] not in ("user", "assistant"):
            continue
        now = datetime.fromisoformat(record["timestamp"].replace("Z", "+00:00"))
        start = start or now
        at = round((now - start).total_seconds(), 1)
        if record["type"] == "assistant":
            model = message.get("model", model)
            tokens[message.get("id")] = (message.get("usage") or {}).get("output_tokens", 0)
        if isinstance(message.get("content"), str):
            continue  # the task and notes of the harness
        for block in message.get("content") or []:
            kind = block.get("type")
            if kind == "text" and record["type"] == "assistant":
                events.append({"at": at, "say": clean(block["text"])})
            elif kind == "tool_use" and block["name"] == ANSWER:
                events.append({"at": at, "answer": clean(block["input"].get("message", ""))})
                names[block["id"]] = None
            elif kind == "tool_use":
                keep = block["name"] in KEEP
                names[block["id"]] = keep
                events.append({"at": at, "do": block["name"], "with": clean(block["input"]) if keep else "(not kept)"})
            elif kind == "tool_result" and names.get(block["tool_use_id"]) is not None:
                kept = names[block["tool_use_id"]]
                events.append({"at": at, "got": clean(plain(block.get("content"))) if kept else "(not kept)"})
    seconds = events[-1]["at"] if events else 0
    return {
        "model": model,
        "started": start.isoformat(timespec="seconds"),
        "seconds": seconds,
        "output_tokens": sum(tokens.values()),
        "task": clean(task),
    }, events


def escapes(command):
    """The first part of a shell command that points outside the agent's folder, or None.

    The shell's place is followed through all `cd`, so `cd <folder>/pkg; cat ../SPEC.md` is fine and
    `cd <folder>; cat ../x` is not. In program text only paths with a drive and the internet are looked for.
    """
    text = HEREDOC.sub("<<...", command)
    found = OUTSIDE.search(text) or PROGRAM.search(command)
    if found:
        return found.group()
    depth, outer = None, []  # folders below the agent's own one; None: not there yet
    for move in MOVE.finditer(text):
        if move[3]:  # ( ... ) is a shell of its own: afterwards the old place is back
            if move[3] == "(":
                outer.append(depth)
            elif outer:
                depth = outer.pop()
            continue
        target = (move[1] or move[2]).strip("'\"")
        if move[1] and target.startswith("<folder>"):
            depth = len([p for p in target.split("/")[1:] if p])
            continue
        if depth is None or re.match(r"/|[A-Za-z]:|~|\$", target):
            return target
        here = depth
        for part in target.split("/"):
            here += -1 if part == ".." else part not in ("", ".")
            if here < 0:
                return target
        if move[1]:
            depth = here
    for part in re.split(r"&&|\|\||[;\n]", text):
        if re.match(r"[\s(]*cd\s+[\"']?<folder>", part):
            return None
        if "<folder>" not in part and not re.match(r"\s*(echo [^>]*)?$", part):
            return "a command that does not start in the folder"
    return None


def left_folder(events):
    """Tool calls that point outside the agent's own folder."""
    out = []
    for e in events:
        if "do" not in e:
            continue
        if e["do"] == "Bash":
            where = escapes(e["with"].get("command", ""))
            if where:
                out.append(f"Bash, {where}: {e['with']['command'][:160]!r}")
        elif e["do"] in KEEP:
            where = str(e["with"].get("file_path"))
            if not re.match(r"<folder>[\\/]", where) or ".." in where:
                out.append(f"{e['do']} {where}")
        elif e["do"] not in ("ToolSearch", "TaskStop", "TodoWrite"):
            out.append(f"another tool: {e['do']}")
    return out


def collect(transcripts, builds, out, never=None):
    """Copy every package that counts and its cleaned recordings into `out`. Returns the others with the reasons.

    `never`: words from the talk about this experiment. An agent that saw them knew too much."""
    runs, problems, before = {}, [], set()
    for meta in Path(transcripts).glob("agent-*.meta.json"):
        runs.setdefault(json.loads(meta.read_text(encoding="utf-8")).get("description"), []).append(
            meta.with_name(meta.name.replace(".meta.json", ".jsonl"))
        )
    for b in builds:
        folder, target = Path(b["folder"]), Path(out) / b["id"]
        saved, bad = [], []
        for i, task in enumerate(b["tasks"]):
            files = runs.get(f"{b['id']}#{i}", [])
            if len(files) != 1:
                bad.append(f"agent {i}: {len(files)} transcripts")
                continue
            raw = files[0].read_text(encoding="utf-8")
            got = " ".join(json.loads(raw.split("\n", 1)[0])["message"]["content"].split())
            frame, found, after = got.partition(" ".join(task.split()))
            before.add(frame)
            if not found or after or never and never in raw:
                bad.append(f"agent {i}: did not get exactly its task")
            head, events = read_transcript(files[0], task, folder)
            if not any("answer" in e for e in events):
                bad.append(f"agent {i}: no answer")
            bad += [f"agent {i} left its folder: {x}" for x in left_folder(events)]
            saved.append((head, events))
        missing = [m for hand in b["chart"] for m in hand if not (folder / b["family"] / f"{m}.py").exists()]
        bad += [f"missing {m}.py" for m in missing]
        if bad:
            problems.append((b["id"], bad))
            continue
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(
            folder / b["family"], target / b["family"], ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
        )
        for file in (target / b["family"]).rglob("*.py"):
            if not file.read_bytes().strip():
                file.write_text(EMPTY, encoding="utf-8", newline="\n")
        if b["mode"] == "notes":
            shutil.copy(folder / "NOTES.md", target)
        about = {k: b[k] for k in ("family", "draw", "mode", "model", "chart")}
        (target / "package.json").write_text(
            json.dumps({**about, "agents": [h for h, _ in saved]}, indent=1, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        for i, (_, events) in enumerate(saved):
            lines = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events)
            (target / f"agent-{i + (b['mode'] != 'base')}.jsonl").write_text(lines, encoding="utf-8", newline="\n")
    if len(before) > 1:
        problems.append(("all", ["the words before the task are not the same for every agent"]))
    return problems


if __name__ == "__main__":
    todo = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    trouble = collect(sys.argv[1], todo, *sys.argv[3:])
    pack(sys.argv[3], f"{sys.argv[3]}.jsonl")
    for name, reasons in trouble:
        print(name, *reasons, sep="\n    ")
    print(f"{len(todo) - len(trouble)} of {len(todo)} packages saved")
