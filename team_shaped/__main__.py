"""The commands: `python -m team_shaped demo`, `numbers`, `scan`, `lottery` and `unpack`."""

import argparse
import re
import sys
import webbrowser
from pathlib import Path

from . import charts, draw, lots, numbers, page, store
from .code import Package, in_common, shared_helpers


def measure():
    """All programs of all stages. It says what it does, because it takes a while."""
    for stage in numbers.STAGES:
        print(f"measuring {len(store.programs(stage))} programs in data/{stage}.jsonl ...", file=sys.stderr, flush=True)
        numbers.rows(stage)
    return numbers.everything()


def demo(args):
    stages = measure()
    print("drawing the maps ...", file=sys.stderr, flush=True)
    out, every = page.build(stages, args.out), sum(stages.values(), [])
    if args.picture:
        Path(args.picture).write_text(page.moving_picture(stages), encoding="utf-8", newline="\n")
    print(f"{len(every)} programs, {sum(r['runs'] for r in every)} agents. {numbers.in_short(stages)}")
    print(f"The page is {out.resolve()}")
    if not args.no_browser:
        webbrowser.open(out.resolve().as_uri())


def read_text(path):
    """Text in UTF-8, in the UTF-16 that `>` of Windows PowerShell writes, or in the old code page of Windows."""
    raw = Path(path).read_bytes()
    try:
        return raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def read_owners(path, package):
    """Lines like `agent-1: parser lexer` -> {"agent-1": ["parser", "lexer"]}, or a clear sentence about a mistake."""
    owners, seen = {}, set()
    for line in read_text(path).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, colon, modules = line.partition(":")
        if not colon:
            sys.exit(f"{path}: this line has no colon after the owner: {line.strip()!r}")
        for module in modules.replace(",", " ").split():
            module = re.sub(r"[\\/]", ".", module.removesuffix(".py"))
            if module not in package.trees:
                known = ", ".join(sorted(filter(None, package.trees))) or "none"
                sys.exit(f"{package.name} has no readable Python module {module!r}. Modules found: {known}")
            if module in seen:
                sys.exit(f"{module} stands in {path} twice")
            seen.add(module)
            owners.setdefault(name.strip(), []).append(module)
    if len(owners) < 2 or max(map(len, owners.values())) < 2:
        sys.exit(f"{path} needs at least two owners, and one of them with two modules: there is nothing to compare")
    return owners


def every_number(args):
    stages = measure()
    text = numbers.details(stages)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    print("\n\n".join([*numbers.readme_parts(stages), text]))


def scan(args):
    """The same measure and map for your own package."""
    if not Path(args.folder).is_dir():
        sys.exit(f"{args.folder} is not a folder")
    package = Package.read(args.folder)
    for file, error in package.broken.items():
        print(f"Not counted, because Python cannot read it: {file} ({error})")
    owners = read_owners(args.owners, package)
    if "__init__.py" not in package.files and any(m.startswith("src.") for m in sum(owners.values(), [])):
        print(f"Note: `import name` finds src/name only when you scan the folder {Path(args.folder, 'src').as_posix()}")
    names, chart = list(owners), list(owners.values())
    owner = {m: i for i, hand in enumerate(chart) for m in hand}
    common = in_common(package, owner)
    same, other = charts.same_and_other(common, chart)
    print(
        f"Code in common: {numbers.percent(same)} for modules of the same owner, "
        f"{numbers.percent(other)} for different owners."
    )
    luck = charts.chance_for_any_team(common, chart)
    words = "so the owners can be seen in the code" if luck < 0.05 else "so this can easily be luck"
    print(f"If chance had dealt the modules, such a gap would come with a chance of {numbers.one_in(luck)}, {words}.")
    copies = {}
    for a, b, d, e, how in shared_helpers(package, owner):
        if how == "copied" and owner[a] != owner[b]:
            copies.setdefault(tuple(sorted((d, e))), set()).update((names[owner[a]], names[owner[b]]))
    for ((file, name), (file2, name2)), who in sorted(copies.items())[:20]:
        where = f"{name} in {package.path[file]} and {name2} in {package.path[file2]}"
        print(f"  the same code twice: {where}. Used by {', '.join(sorted(who))}")
    if len(copies) > 20:
        print(f"  and {len(copies) - 20} more")
    picture = draw.with_key(draw.political_map(common, chart, 900, 700), names, 900, 700)
    Path(args.out).write_text(picture, encoding="utf-8", newline="\n")
    print(f"The map is in {args.out}")


START = {
    "queue": "one after the other",
    "base": "first agent 0 alone, then the other three at the same moment",
    "solo": "one agent",
}


def lottery(args):
    """Show one lottery, or make the folder for it, so that everybody can repeat the test with new agents."""
    family = lots.read_family(args.family)
    chart, texts = lots.draw(family, args.number), None
    if args.folder:
        made = lots.make_folder(args.folder, family, args.number, args.mode, "new", Path(sys.executable).as_posix())
        folder, texts = made["folder"], made["tasks"]
        owners = "".join(f"agent-{i + 1}: {' '.join(hand)}\n" for i, hand in enumerate(chart))
        Path(f"{folder}-owners.txt").write_text(owners, encoding="utf-8", newline="\n")
        print(f"The folder {folder} is ready. Give each text below to a fresh agent that knows nothing about this test")
        print(f"({START.get(args.mode, 'all three at the same moment')}). When they are finished:\n")
        print(f'python -m team_shaped scan "{folder}/{family.name}" --owners "{folder}-owners.txt"\n')
    else:
        print(f"{'=' * 20} the file SPEC.md in the folder of the agents\n{lots.spec(family, chart)}")
    for i, text in enumerate(texts or lots.tasks(family, chart, args.mode, "<folder>")):
        print(f"{'=' * 20} text for agent {i + (args.mode != 'base')}\n{text}\n")


def unpack(args):
    """All recorded programs as plain files, to read or run them."""
    count = 0
    for stage in numbers.STAGES:
        for program, files in store.programs(stage).items():
            store.write(files, Path(args.folder, stage, program))
            count += 1
    print(f"{count} programs, each with the recordings of its agents, are in {Path(args.folder).resolve()}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="team_shaped", description="Does the code of a team of AI agents have the shape of the team?"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("demo", help="build the page with all maps and open it")
    p.add_argument("--out", default="demo/index.html", metavar="FILE", help="the page (default: %(default)s)")
    p.add_argument("--no-browser", action="store_true", help="only write the page")
    p.add_argument("--picture", metavar="FILE", help="also write the moving picture of the README")
    p = commands.add_parser("numbers", help="compute every number of the README again")
    p.add_argument("--out", metavar="FILE", help="also write the long tables to this file")
    p = commands.add_parser("scan", help="measure and draw your own Python package")
    p.add_argument("folder", help="the folder of the package, with its .py files")
    p.add_argument(
        "--owners",
        required=True,
        metavar="FILE",
        help="a text file with one line for each owner: `agent-1: parser lexer`",
    )
    p.add_argument("--out", default="map.svg", metavar="FILE", help="the map (default: %(default)s)")
    p = commands.add_parser("lottery", help="show one lottery: who writes what, and the exact texts for the agents")
    p.add_argument("family", choices=sorted(f.stem for f in (lots.ROOT / "families").glob("*.md")))
    p.add_argument("number", type=int)
    p.add_argument("--mode", choices=lots.MODES, default="parallel")
    p.add_argument("--folder", metavar="FOLDER", help="also make a folder in there, ready for new agents")
    p = commands.add_parser("unpack", help="write all recorded programs as plain files, to look into them")
    p.add_argument("folder", nargs="?", default="programs", help="where to (default: %(default)s)")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")  # a console that cannot show a letter must not stop us
    if args.command in ("demo", "numbers", "unpack") and not store.DATA.exists():
        sys.exit(f"{args.command} needs the recorded programs: start it in a clone of the repository")
    try:
        {"demo": demo, "numbers": every_number, "scan": scan, "lottery": lottery, "unpack": unpack}[args.command](args)
    except FileExistsError as error:
        sys.exit(f"team_shaped: {error.filename} is there already")
    except OSError as error:  # a file that is not there, or that may not be written
        sys.exit(f"team_shaped: {error}")


if __name__ == "__main__":
    main()
