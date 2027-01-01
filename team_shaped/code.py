"""How much code do two modules of a Python package have in common?

Two agents can share a helper function in two ways: both import it, or one copies it.
Both must count, and a copy with new variable names must count too. So this file

1. follows every name through the imports of the package, without running anything,
   to find all code that a module reaches (`Package.reach`),
2. turns each definition into a flat list of words that forgets names, docstrings and
   type hints, and cuts it into overlapping pieces (`pieces`, after Schleimer,
   Wilkerson and Aiken, "Winnowing", 2003),
3. compares the pieces of two modules (`in_common`).

Everything works on Python's own syntax tree, so the numbers do not depend on
formatting. What it does not see: a table that a loop fills at the top level of a file
(only the statement that makes the empty table counts), and a copy with other names for
attributes, methods, keyword arguments or the fields of a class, or in a `nonlocal` or `global` line, because
these names are not forgotten.
"""

import ast
import itertools
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

LENGTH = 12  # words in one piece; chosen on the open packages, see PLAN.md
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
FORGET = {"ctx", "id", "arg", "name", "annotation", "returns", "type_params", "type_comment", "kind", "simple"}


def _is_main_block(node):
    return isinstance(node, ast.If) and any(isinstance(n, ast.Name) and n.id == "__name__" for n in ast.walk(node.test))


def is_text(node):
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)


def _names(node):
    """The names that a top-level statement defines."""
    if isinstance(node, FUNCTIONS):
        return [node.name]
    if isinstance(node, ast.Assign):
        return [n.id for t in node.targets for n in ast.walk(t) if isinstance(n, ast.Name)]
    if isinstance(node, (ast.AnnAssign, ast.AugAssign)) and isinstance(node.target, ast.Name):
        return [node.target.id]
    return []


class Package:
    """The files of one package, what they define, and what each definition uses."""

    def __init__(self, name, files):
        """`files`: path inside the package -> content, as bytes, so that a coding line counts."""
        self.name, self.files = name, files
        self.trees, self.path, self.broken, self._pieces = {}, {}, {}, {}
        self.folders = {""}
        self.scripts = "__init__.py" not in files  # then Python finds the files here before its own
        for path in sorted(files, key=lambda p: p.split("/")):
            parts = path.removesuffix(".py").split("/")
            self.folders |= {".".join(parts[:i]) for i in range(1, len(parts))}
            module = ".".join(p for p in parts if p != "__init__")
            self.path[module] = path
            try:
                self.trees[module] = ast.parse(files[path])
            except (SyntaxError, ValueError, RecursionError) as error:
                self.broken[path] = str(error)
        self.defs = {m: self._definitions(t) for m, t in self.trees.items()}
        parts = {m: [(node, list(ast.walk(node))) for node in t.body] for m, t in self.trees.items()}
        self.imports = {m: self._imports(m, [n for _, inner in p for n in inner]) for m, p in parts.items()}
        self.uses = defaultdict(set)
        for module, statements in parts.items():
            for node, inner in statements:
                if _is_main_block(node) or isinstance(node, (ast.Import, ast.ImportFrom)):
                    continue
                found = self._used_by(module, inner)
                for name in self._definitions(ast.Module([node])) or ["<top level>"]:
                    self.uses[module, name] |= found - {(module, name)}

    @classmethod
    def read(cls, folder):
        """All Python files below a folder. The name of the folder is the name of the package, also for `.`."""
        root = Path(folder).resolve()
        return cls(root.name, {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*.py")})

    @classmethod
    def _definitions(cls, tree):
        """name -> node. A definition inside `if` or `try` counts too."""
        out = {}
        for node in tree.body:
            if isinstance(node, (ast.If, ast.Try)) and not _is_main_block(node):
                blocks = [node.body, node.orelse, getattr(node, "finalbody", [])]
                blocks += [handler.body for handler in getattr(node, "handlers", [])]
                out.update(cls._definitions(ast.Module(sum(blocks, []))))
            else:
                out.update(dict.fromkeys(_names(node), node))
        return out

    def _imports(self, module, nodes):
        """local name -> (module, name), or (module, None) for a whole module. Only this package.

        `from x import *` is kept under the name "* x", because x itself may not be read yet."""
        out, package, places = {}, self.name, self.trees.keys() | self.folders
        here = [package] + [p for p in module.split(".") if p]
        base = here if module in self.folders else here[:-1]
        for node in nodes:
            if isinstance(node, ast.Import):
                for a in node.names:
                    path = a.name.split(".")
                    if self._is_here(a.name) or path[0] == package:
                        out[a.asname or a.name] = (".".join(path[not self._is_here(a.name) :]), None)
            elif isinstance(node, ast.ImportFrom):
                path = (node.module or "").split(".") if node.module else []
                if node.level:
                    path = base[: len(base) - node.level + 1] + path
                elif self._is_here(".".join(path)):
                    path = [package] + path
                if not path or path[0] != package:
                    continue
                source = ".".join(path[1:])
                for a in node.names:
                    child = f"{source}.{a.name}" if source else a.name
                    if a.name == "*":
                        out[f"* {source}"] = (source, None)
                    else:
                        out[a.asname or a.name] = (child, None) if child in places else (source, a.name)
        return out

    def _is_here(self, name):
        """`import helpers` in a folder of scripts, or `import pkg.helpers` in a project folder around the package."""
        own = name.split(".")[0] not in sys.stdlib_module_names
        if name not in self.trees:  # a folder without __init__.py: Python takes its own modules first
            return own and name in self.folders
        return own or self.scripts

    def missing(self):
        """Imports inside the package that must fail: {module: names that their source does not have (any more)}."""
        out = {}
        for module, names in self.imports.items():
            gone = [
                f"{source}.{name}" if name else source
                for source, name in names.values()
                if source not in self.trees.keys() | self.folders
                or name
                and not self._resolve(source, name)
                and name not in self.imports.get(source, ())
            ]
            if gone:
                out[module] = sorted(gone)
        return out

    def _resolve(self, module, name, depth=0):
        """The place where a name was really defined, also behind several imports."""
        node = self.defs.get(module, {}).get(name)
        if node is not None and depth <= 9 and name in self.imports[module]:  # `except ImportError: quote = None`
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and node.value.value is None:
                source, original = self.imports[module][name]
                return original and self._resolve(source, original, depth + 1) or (module, name)
        if node is not None:
            return module, name
        if depth > 9:
            return None
        imports = self.imports.get(module, {})
        source, original = imports.get(name, (None, None))
        if original is not None:
            return self._resolve(source, original, depth + 1)
        if source:  # `from .utils import slug` takes what utils/__init__.py calls slug, before the file utils/slug.py
            parent, _, last = source.rpartition(".")
            return self._resolve(parent, last, depth + 1)
        hubs = (self._resolve(source, name, depth + 1) for star, (source, _) in imports.items() if star[0] == "*")
        return next(filter(None, hubs), None) if source is None else None

    def _used_by(self, module, nodes):
        found = set()
        for part in nodes:
            if isinstance(part, ast.Name):
                found.add(self._resolve(module, part.id))
            elif isinstance(part, ast.Attribute):  # helpers.quote, or package.helpers.quote
                path, inner = [part.attr], part.value
                while isinstance(inner, ast.Attribute):
                    path.append(inner.attr)
                    inner = inner.value
                if isinstance(inner, ast.Name):
                    path = [inner.id] + path[::-1]
                    for cut in range(len(path) - 1, 0, -1):
                        source, name = self.imports[module].get(".".join(path[:cut]), (None, None))
                        if source is not None and name is None:
                            while len(path) > cut + 1 and f"{source}.{path[cut]}".strip(".") in self.trees:
                                source, cut = f"{source}.{path[cut]}".strip("."), cut + 1
                            found.add(self._resolve(source, path[cut]))
                            break
        return found - {None}

    def reach(self, module):
        """All definitions that the code of a module needs, its own ones too."""
        todo = [d for d in self.uses if d[0] == module] + [(module, n) for n in self.defs.get(module, ())]
        seen = set(todo)
        while todo:
            new = self.uses.get(todo.pop(), set()) - seen
            seen |= new
            todo += new
        return seen

    def pieces_of(self, definition):
        if definition not in self._pieces:
            module, name = definition
            node = self.defs.get(module, {}).get(name)
            self._pieces[definition] = pieces(node) if node is not None else frozenset()
        return self._pieces[definition]


def words(node):
    """One definition as a flat list of words, without names, docstrings and type hints."""
    out, todo, fields = [], [node], set()
    while todo:  # a list and no recursion, because a sum with 1,000 parts is a tree 1,000 levels deep
        node = todo.pop()
        if isinstance(node, tuple):  # a finished word
            out += node
        elif isinstance(node, list):
            todo += [item for item in reversed(node) if not is_text(item)]
        elif not isinstance(node, ast.AST):
            out.append(repr(node))
        elif isinstance(node, ast.Attribute):
            out.append("." + node.attr)
            todo.append(node.value)
        elif id(node) in fields:  # `name: str` in a data class, or `RED = 1`: without its name little would be left
            out += ["Field", *map(ast.unparse, getattr(node, "targets", None) or [node.target])]
            if node.value is None:
                out.append(ast.unparse(node.annotation))
            todo.append(node.value or ())
        else:
            if isinstance(node, ast.ClassDef):
                fields |= {id(n) for n in node.body if isinstance(n, (ast.Assign, ast.AnnAssign))}
            out.append("Assign" if isinstance(node, ast.AnnAssign) else type(node).__name__)
            for name in reversed(node._fields):
                value = getattr(node, name, None)
                if name == "arg" and isinstance(node, ast.keyword):
                    todo.append((f"{value}=",))
                elif name not in FORGET and value is not None:
                    todo.append(value)
    return out


def pieces(node, length=LENGTH):
    w = [word.encode() for word in words(node)]
    return frozenset(zlib.crc32(b"\0".join(w[i : i + length])) for i in range(len(w) - length + 1))


def in_common(package, modules, imports=True, only=None):
    """For each pair: the share of the smaller module's code that is also in the other one, 0 to 1.

    Without `imports` only the code in the module's own file counts, and with `only` just these definitions of it."""

    def counts(module, d):
        return d[0] == module and d[1] in only if only else imports or d[0] == module

    code = {m: frozenset().union(*(package.pieces_of(d) for d in package.reach(m) if counts(m, d))) for m in modules}
    return {
        (a, b): len(code[a] & code[b]) / max(1, min(len(code[a]), len(code[b])))
        for a, b in itertools.combinations(sorted(modules), 2)
    }


def shared_helpers(package, modules, smallest=8, same=0.8):
    """Which definitions connect two modules: (module, module, definition, definition, how)."""
    users, places, both, out = defaultdict(set), defaultdict(list), Counter(), []
    for module in modules:
        for d in package.reach(module):
            users[d].add(module)
    code = {d: package.pieces_of(d) for d in sorted(users)}
    for d, its in code.items():
        if package.defs[d[0]].get(d[1]) is not None:
            out += [(a, b, d, d, "imported") for a, b in itertools.combinations(sorted(users[d]), 2)]
        for piece in its:
            places[piece].append(d)
    for ds in places.values():
        both.update(itertools.combinations(ds, 2))
    for (d, e), count in both.items():
        small, large = sorted((len(code[d]), len(code[e])))
        if small >= smallest and count >= same * large:
            for a, b in itertools.product(users[d], users[e]):
                if a != b:
                    out.append((a, b, d, e, "copied") if a < b else (b, a, e, d, "copied"))
    return sorted(out)
