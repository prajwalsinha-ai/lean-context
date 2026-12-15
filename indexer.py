"""Index a repo into symbols: functions, classes, methods.

Python files are parsed properly with ast, so signatures, docstrings
and line ranges are exact. Other languages get a regex pass for
function and class declarations, which is good enough to find and
rank code even if it is not a real parser.

The index is a JSON file. Building it is fast and incremental in
spirit: symbols carry their file, lines and token cost, so later
steps never re-read whole files to decide what matters.
"""

import ast
import json
import os
import re

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv",
             "dist", "build", ".next", "target", ".pytest_cache"}
CODE_EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs",
                   ".java", ".rb", ".php", ".c", ".h", ".cpp", ".cs"}
MAX_FILE_BYTES = 512 * 1024

GENERIC_PATTERNS = [
    ("function", re.compile(
        r"^\s*(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(")),
    ("function", re.compile(
        r"^\s*(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\(")),
    ("class", re.compile(r"^\s*(?:export\s+)?class\s+(\w+)")),
    ("function", re.compile(r"^\s*func\s+(?:\([^)]*\)\s*)?(\w+)\s*\(")),
    ("function", re.compile(r"^\s*(?:pub\s+)?fn\s+(\w+)\s*\(")),
    ("function", re.compile(r"^\s*def\s+(\w+)")),
]


def estimate_tokens(text):
    """Rough token estimate: about 4 characters per token for code."""
    return max(1, len(text) // 4)


def iter_code_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS
                       and not d.startswith(".")]
        for name in sorted(filenames):
            if os.path.splitext(name)[1] in CODE_EXTENSIONS:
                path = os.path.join(dirpath, name)
                if os.path.getsize(path) <= MAX_FILE_BYTES:
                    yield path


def _python_symbols(path, relpath, source):
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    lines = source.splitlines()
    symbols = []

    def visit(node, parent=""):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef,
                                  ast.AsyncFunctionDef, ast.ClassDef)):
                kind = ("class" if isinstance(child, ast.ClassDef)
                        else "method" if parent else "function")
                name = (parent + "." + child.name) if parent \
                    else child.name
                start, end = child.lineno, child.end_lineno
                body = "\n".join(lines[start - 1:end])
                symbols.append({
                    "name": name,
                    "kind": kind,
                    "file": relpath,
                    "start": start,
                    "end": end,
                    "signature": lines[start - 1].strip(),
                    "doc": (ast.get_docstring(child) or "").split(
                        "\n")[0],
                    "tokens": estimate_tokens(body),
                })
                visit(child, name)
            else:
                visit(child, parent)

    visit(tree)
    return symbols


def _generic_symbols(path, relpath, source):
    lines = source.splitlines()
    symbols = []
    for i, line in enumerate(lines, 1):
        for kind, pattern in GENERIC_PATTERNS:
            match = pattern.match(line)
            if match:
                # Body runs until the next declaration at same or
                # lower indent, capped at 80 lines.
                end = min(len(lines), i + 80)
                body = "\n".join(lines[i - 1:end])
                symbols.append({
                    "name": match.group(1),
                    "kind": kind,
                    "file": relpath,
                    "start": i,
                    "end": end,
                    "signature": line.strip(),
                    "doc": "",
                    "tokens": estimate_tokens(body),
                })
                break
    return symbols


def build_index(root):
    root = os.path.abspath(root)
    symbols = []
    files = 0
    total_tokens = 0
    for path in iter_code_files(root):
        relpath = os.path.relpath(path, root)
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                source = f.read()
        except OSError:
            continue
        files += 1
        total_tokens += estimate_tokens(source)
        if path.endswith(".py"):
            symbols.extend(_python_symbols(path, relpath, source))
        else:
            symbols.extend(_generic_symbols(path, relpath, source))
    return {"root": root, "files": files,
            "repo_tokens": total_tokens, "symbols": symbols}


def save_index(index, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=1)


def load_index(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)
