"""The measuring part: does it see every way in which two modules can share code?"""

import ast
import contextlib
import tempfile
import textwrap
import unittest
from pathlib import Path

from team_shaped import code

HELPER = '''
def quote(text):
    """Put quotes around a text."""
    out = []
    for letter in text:
        if letter in '"\\\\':
            out.append("\\\\")
        out.append(letter)
    return '"' + "".join(out) + '"'
'''
RENAMED = """
def wrap_in_quotes(value: str) -> str:
    result: list = []
    for ch in value:
        if ch in '"\\\\':
            result.append("\\\\")
        result.append(ch)
    return '"' + "".join(result) + '"'
"""
OTHER_WAY = """
def quote(text):
    return '"' + text.replace("\\\\", "\\\\\\\\").replace('"', '\\\\"') + '"'
"""


class Files(unittest.TestCase):
    def package(self, **files):
        """`a` is the text of pkg/a.py, `sub__in__b` the one of pkg/sub/b.py."""
        return code.Package(
            "pkg",
            {
                f"{name.replace('__in__', '/')}.py": text if isinstance(text, bytes) else textwrap.dedent(text).encode()
                for name, text in {"__init__": "", **files}.items()
            },
        )

    def share(self, a, b, **files):
        return code.in_common(self.package(a=a, b=b, **files), ["a", "b"])["a", "b"]


class ImportedHelpers(Files):
    def test_every_way_to_import_a_helper_counts(self):
        ways = [
            "from ._h import quote\ndef parse(t): return quote(t)",
            "from ._h import quote as q\ndef parse(t): return q(t)",
            "from ._h import *\ndef parse(t): return quote(t)",
            "from . import _h\ndef parse(t): return _h.quote(t)",
            "from . import _h as h\ndef parse(t): return h.quote(t)",
            "import pkg._h\ndef parse(t): return pkg._h.quote(t)",
            "import pkg._h as h\ndef parse(t): return h.quote(t)",
            "from pkg._h import quote\ndef parse(t): return quote(t)",
            "from pkg import _h\ndef parse(t): return _h.quote(t)",
            "def parse(t):\n    from ._h import quote\n    return quote(t)",
            "from .hub import quote\ndef parse(t): return quote(t)",
            "from ._h import quote\nclass P:\n    def parse(self, t): return quote(t)",
        ]
        for way in ways:
            with self.subTest(way):
                self.assertGreater(self.share(way, ways[0], _h=HELPER, hub="from ._h import quote\n"), 0.9)

    def test_a_helper_behind_other_files_counts(self):
        plain, use = "from ._h import quote\ndef parse(t): return quote(t)", "def parse(t): return {}(t)"
        wrap = "from ._h import quote\n{}\n    def wrap(t): return quote(t)\n"
        deep = {"in___in____init__": "", "in___in__deep": "from .._h import quote\ndef wrap(t): return quote(t)"}
        for files in (
            {"a": "from .hub import *\n" + use.format("quote"), "hub": "from ._h import quote"},
            {"a": "from .hub import *\n" + use.format("quote"), "hub": "from ._h import *"},
            {"a": "from . import quote\n" + use.format("quote"), "__init__": "from ._h import quote"},
            {"a": "import pkg\n" + use.format("pkg._h.quote"), "__init__": "from . import _h"},
            {"a": "from .w import wrap\n" + use.format("wrap"), "w": wrap.format("if True:")},
            {"a": "from .w import wrap\n" + use.format("wrap"), "w": wrap.format("try: pass\nexcept ValueError:")},
            {"a": "from .in_.deep import wrap\n" + use.format("wrap"), **deep},
            {"a": "import pkg.in_\n" + use.format("pkg.in_.deep.wrap"), **deep},
            {"a": "from _h import quote\n" + use.format("quote")},  # a folder of scripts
            {"a": "import _h\n" + use.format("_h.quote")},
        ):
            with self.subTest(files["a"]):
                self.assertGreater(self.share(b=plain, _h=HELPER, **files), 0.9)

    def test_the_own_json_of_python_is_not_the_json_of_the_package(self):
        use = "import json\ndef parse(t): return json.quote(t)"
        pkg = self.package(a=use, b=use, json=HELPER)
        self.assertEqual(code.in_common(pkg, "ab")["a", "b"], 0)
        del pkg.files["__init__.py"]  # a folder of scripts: here Python takes the file in the folder
        self.assertGreater(code.in_common(code.Package("pkg", pkg.files), "ab")["a", "b"], 0.9)

    def test_a_project_folder_with_the_name_of_its_package(self):
        use = "import pkg._h\ndef parse(t): return pkg._h.quote(t)"
        pkg = self.package(pkg__in____init__="", pkg__in__a=use, pkg__in__b=use, pkg__in___h=HELPER)
        self.assertGreater(code.in_common(pkg, ["pkg.a", "pkg.b"])["pkg.a", "pkg.b"], 0.9)

    def test_folders_without_an_init_file(self):
        for start, call in (
            ("from utils import rows", "rows.quote"),
            ("from shop.utils import rows", "rows.quote"),
            ("from shop import utils", "utils.rows.quote"),
            ("import utils.rows as r", "r.quote"),
        ):
            use = f"{start}\ndef parse(t): return {call}(t)".encode()
            pkg = code.Package("shop", {"a.py": use, "b.py": use, "utils/rows.py": HELPER.encode()})
            self.assertGreater(code.in_common(pkg, "ab")["a", "b"], 0.9, start)
            self.assertEqual(pkg.missing(), {})
        use = b"from .utils import gone\nfrom logging import getLogger"
        pkg = code.Package("shop", {"a.py": use, "utils/rows.py": b"", "logging/b.py": b""})
        self.assertEqual(pkg.missing(), {"a": ["utils.gone"]})

    def test_an_import_with_none_as_a_way_out(self):
        way = "try:\n    from .{} import quote\nexcept ImportError:\n    quote = None\ndef parse(t): return quote(t)"
        self.assertGreater(self.share(way.format("_h"), way.format("_h"), _h=HELPER), 0.9)
        self.assertEqual(self.share(way.format("_gone"), way.format("_gone"), _h=HELPER), 0)
        self.assertEqual(self.share(way.format("b"), way.format("a")), 0)  # a circle

    def test_a_helper_with_the_name_of_its_file(self):
        use, hub = "from .utils import quote\ndef parse(t): return quote(t)", "from .quote import quote\n"
        files = {"utils__in____init__": hub, "utils__in__quote": HELPER}
        self.assertGreater(self.share(use, use, **files), 0.9)
        self.assertEqual(self.package(a=use, **files).missing(), {})

    def test_imports_in_a_circle_come_to_an_end(self):
        self.assertEqual(self.share("from .b import f\ng = f", "from .a import f\nfrom .a import *\ng = f"), 0)

    def test_the_own_file_alone(self):
        user, copy = "from ._h import quote\ndef parse(t): return quote(t)", HELPER
        package = self.package(a=user, b=user, c=copy, d=copy, _h=HELPER)
        common = code.in_common(package, "abcd", imports=False)
        self.assertEqual((common["a", "b"], common["a", "c"], common["c", "d"]), (0, 0, 1))

    def test_an_import_that_nobody_uses_does_not_count(self):
        self.assertEqual(
            self.share(
                "from ._h import quote\ndef parse(t): return 1",
                "from ._h import quote\ndef parse(t): return 2",
                _h=HELPER,
            ),
            0,
        )

    def test_code_in_the_main_block_does_not_count(self):
        block = "def parse(t): return t\nif __name__ == '__main__':\n    from ._h import quote\n    print(quote('x'))\n"
        self.assertEqual(self.share(block, "from ._h import quote\ndef parse(t): return quote(t)", _h=HELPER), 0)

    def test_a_helper_of_a_helper_counts(self):
        a = "from ._x import f\ndef parse(t): return f(t)"
        b = "from ._h import quote\ndef parse(t): return quote(t)"
        self.assertGreater(self.share(a, b, _h=HELPER, _x="from ._h import quote\ndef f(t): return quote(t)"), 0.9)

    def test_a_name_from_outside_the_package_is_no_connection(self):
        self.assertEqual(
            self.share(
                "from json import dumps\ndef parse(t): return dumps(t)",
                "from json import dumps\ndef build(t): return dumps(t)",
            ),
            0,
        )

    def test_one_module_can_use_the_other_one(self):
        self.assertGreater(self.share(HELPER, "from .a import quote\ndef build(t): return quote(t)"), 0.9)

    def test_subfolders(self):
        pkg = self.package(
            a="from .in_.h import quote\ndef p(t): return quote(t)",
            b="from pkg.in_ import h\ndef p(t): return h.quote(t)",
            in___in____init__="",
            in___in__h=HELPER,
        )
        self.assertGreater(code.in_common(pkg, ["a", "b"])["a", "b"], 0.9)

    def test_a_broken_file_is_reported_and_not_hidden(self):
        pkg = self.package(a="def f(:\n", b=HELPER)
        self.assertEqual(list(pkg.broken), ["a.py"])

    def test_files_that_only_python_understands(self):
        latin = "# -*- coding: latin-1 -*-\n# Gr\xf6\xdfe\n".encode("latin-1") + HELPER.encode()
        self.assertEqual(self.share(latin, HELPER), 1)
        self.assertEqual(self.share("def f():\n    return " + " + ".join(["1"] * 900), HELPER), 0)
        self.assertEqual(self.share(b"\xef\xbb\xbf" + HELPER.encode(), HELPER), 1)

    def test_reading_a_folder(self):
        with tempfile.TemporaryDirectory() as top:
            for name in ("__init__.py", "a.py", "notes.txt", "sub/b.py"):
                Path(top, "pkg", name).parent.mkdir(parents=True, exist_ok=True)
                Path(top, "pkg", name).write_text("x = 1\n", encoding="utf-8")
            with contextlib.chdir(Path(top, "pkg")):
                pkg = code.Package.read(".")
        self.assertEqual((pkg.name, sorted(pkg.trees)), ("pkg", ["", "a", "sub.b"]))


class MissingNames(Files):
    def test_a_helper_that_was_overwritten_is_found_without_running_anything(self):
        pkg = self.package(
            a="from ._h import quote, wrap\nfrom . import _h",
            b="from ._gone import x",
            c="import json\nfrom ._h import quote",
            _h=HELPER,
        )
        self.assertEqual(pkg.missing(), {"a": ["_h.wrap"], "b": ["_gone.x"]})

    def test_names_that_pass_through_another_file_are_there(self):
        pkg = self.package(
            a="from .hub import quote, LIMIT",
            hub="from ._h import quote\ntry:\n    LIMIT = 1\nexcept ValueError:\n    pass\n",
            _h=HELPER,
        )
        self.assertEqual(pkg.missing(), {})


class CopiedHelpers(Files):
    def test_a_copy_with_new_names_and_type_hints_is_the_same_code(self):
        self.assertEqual(self.share(HELPER, RENAMED), 1)

    def test_the_same_job_done_in_another_way_is_other_code(self):
        self.assertEqual(self.share(HELPER, OTHER_WAY), 0)

    def test_other_constants_are_other_code(self):
        one = "def f(x):\n    return [x * 1, x * 2, x * 3, x * 4]\n"
        self.assertEqual(
            self.share(one, one.replace("1", "5").replace("2", "6").replace("3", "7").replace("4", "8")), 0
        )

    def test_shared_helpers_says_who_and_how(self):
        pkg = self.package(
            a="from ._h import quote\ndef f(t): return quote(t)",
            b="from ._h import quote\ndef g(t): return quote(t)",
            c=RENAMED,
            _h=HELPER,
        )
        found = {(a, b, how) for a, b, _, _, how in code.shared_helpers(pkg, ["a", "b", "c"])}
        self.assertEqual(found, {("a", "b", "imported"), ("a", "c", "copied"), ("b", "c", "copied")})

    def test_small_or_half_equal_functions_are_not_called_copies(self):
        small = "def f(x):\n    return -x\n"
        more = (
            "    for i in text:\n        out += [i * 3, len(out), text[:2] or i > 7]\n    print(out, text)\n    return"
        )
        longer = HELPER.replace("    return", more)
        pkg = self.package(a=HELPER + small, b=longer + small)
        self.assertGreater(code.in_common(pkg, "ab")["a", "b"], 0.5)
        self.assertEqual(code.shared_helpers(pkg, "ab"), [])


class Words(Files):
    def test_names_in_a_call_count(self):
        text = "def f(x):\n    return x.split(sep=',', maxsplit=3) + [i.strip() for i in x if i not in (1, 2, 3)]\n"
        for old, new in (("maxsplit", "limit"), (".strip", ".upper"), ("not in", "in"), ("3)]", "4)]")):
            self.assertLess(self.share(text, text.replace(old, new)), 1, new)

    def test_the_fields_of_a_data_class_count(self):
        one = "class Point:\n" + "".join(f"    {n}: int\n" for n in "abcdef")
        other = "class User:\n" + "".join(f"    {n}: str\n" for n in ("name", "mail", "street", "town", "land", "age"))
        self.assertEqual((self.share(one, one), self.share(one, other)), (1, 0))

    def test_the_names_in_a_list_of_choices_count(self):
        for form in ("    {} = {}\n", "    {}: int = {}\n"):
            one, other = (
                "class Choice(Enum):\n" + "".join(form.format(name, i) for i, name in enumerate(names.split()))
                for names in ("MON TUE WED THU FRI SAT SUN", "NEW OPEN PAID SENT BACK DONE LOST")
            )
            self.assertEqual((self.share(one, one), self.share(one, other)), (1, 0))

    def test_a_type_hint_alone_inside_a_function_is_forgotten(self):
        hint = "    out = []\n"
        one, other = (HELPER.replace(hint, f"    {n}: {t}\n{hint}") for n, t in (("i", "int"), ("x", "str")))
        self.assertEqual(self.share(one, other), 1)

    def test_formatting_and_docstrings_do_not_matter(self):
        one = ast.parse("def f(a, b=1):\n    '''doc'''\n    return (a\n            + b)\n").body[0]
        two = ast.parse("def g(x, y=1):\n    return x + y\n").body[0]
        self.assertEqual(code.words(one), code.words(two))


if __name__ == "__main__":
    unittest.main()
