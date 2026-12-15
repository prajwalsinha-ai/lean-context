"""lean-context: find the code that matters, pack it lean.

  python lean.py index ./my-repo
  python lean.py find "how does login token expiry work" --budget 4000
  python lean.py find "validate_session" --budget 2000 --json

The output is a context block an agent can read directly: the most
relevant functions and classes, with file and line citations, sized
to a token budget you choose. Reading a whole repo into context is
the expensive default; this is the cheap one.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from indexer import build_index, save_index, load_index
from ranker import rank, pack

DEFAULT_INDEX = ".lean-context.json"


def cmd_index(args):
    index = build_index(args.path)
    save_index(index, args.index)
    print("Indexed %d files, %d symbols, about %d tokens of code"
          % (index["files"], len(index["symbols"]),
             index["repo_tokens"]))
    print("Saved to %s" % args.index)
    return 0


def _read_lines(root, symbol):
    path = os.path.join(root, symbol["file"])
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    return "\n".join(lines[symbol["start"] - 1:symbol["end"]])


def cmd_find(args):
    if not os.path.exists(args.index):
        print("No index at %s. Run: python lean.py index <repo>"
              % args.index)
        return 2
    index = load_index(args.index)
    ranked = rank(index["symbols"], args.query)
    chosen, used = pack(ranked, args.budget)
    if args.json:
        print(json.dumps({
            "query": args.query,
            "budget_tokens": args.budget,
            "used_tokens": used,
            "repo_tokens": index["repo_tokens"],
            "symbols": [
                {"name": s["name"], "kind": s["kind"],
                 "file": s["file"], "start": s["start"],
                 "end": s["end"], "score": round(score, 2),
                 "code": _read_lines(index["root"], s)}
                for score, s in chosen],
        }, indent=2))
        return 0
    print("Query: %s" % args.query)
    print("Budget: %d tokens, used about %d, repo is about %d "
          "(%.1f%% of it)"
          % (args.budget, used, index["repo_tokens"],
             100.0 * used / max(1, index["repo_tokens"])))
    for score, symbol in chosen:
        print("\n--- %s (%s) %s:%d-%d ---"
              % (symbol["name"], symbol["kind"], symbol["file"],
                 symbol["start"], symbol["end"]))
        print(_read_lines(index["root"], symbol))
    if not chosen:
        print("\nNothing matched. Try different words, or a "
              "symbol name.")
    return 0


def main():
    parser = argparse.ArgumentParser(prog="lean")
    parser.add_argument("--index", default=DEFAULT_INDEX)
    sub = parser.add_subparsers(dest="command", required=True)
    p_index = sub.add_parser("index")
    p_index.add_argument("path")
    p_index.set_defaults(func=cmd_index)
    p_find = sub.add_parser("find")
    p_find.add_argument("query")
    p_find.add_argument("--budget", type=int, default=4000)
    p_find.add_argument("--json", action="store_true")
    p_find.set_defaults(func=cmd_find)
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
