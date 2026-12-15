"""Tests for lean-context."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from indexer import build_index, estimate_tokens
from ranker import rank, pack, tokenize

SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      "examples", "sample-app")


def test_index_finds_python_and_js_symbols():
    index = build_index(SAMPLE)
    names = {s["name"] for s in index["symbols"]}
    assert "validate_session" in names
    assert "charge_card" in names
    assert "buildSalesReport" in names
    assert index["files"] == 3
    assert index["repo_tokens"] > 0


def test_python_symbol_has_exact_lines_and_doc():
    index = build_index(SAMPLE)
    symbol = next(s for s in index["symbols"]
                  if s["name"] == "validate_session")
    assert symbol["file"] == "auth.py"
    assert "login session" in symbol["doc"]
    assert symbol["end"] > symbol["start"]


def test_rank_puts_relevant_first():
    index = build_index(SAMPLE)
    ranked = rank(index["symbols"], "login session expiry")
    assert ranked[0][1]["name"] in ("validate_session",
                                    "create_session")


def test_exact_name_boost():
    index = build_index(SAMPLE)
    ranked = rank(index["symbols"], "charge_card")
    assert ranked[0][1]["name"] == "charge_card"


def test_pack_respects_budget():
    index = build_index(SAMPLE)
    ranked = rank(index["symbols"], "session password charge refund")
    chosen, used = pack(ranked, 60)
    assert used <= 60
    assert chosen


def test_pack_skips_overlapping_ranges():
    symbols = [
        {"name": "Outer", "kind": "class", "file": "a.py",
         "start": 1, "end": 50, "signature": "class Outer",
         "doc": "", "tokens": 40},
        {"name": "Outer.inner", "kind": "method", "file": "a.py",
         "start": 5, "end": 10, "signature": "def inner",
         "doc": "", "tokens": 10},
    ]
    ranked = [(2.0, symbols[0]), (1.0, symbols[1])]
    chosen, used = pack(ranked, 1000)
    assert len(chosen) == 1


def test_tokenize_splits_names():
    assert tokenize("validateSession_token") == [
        "validate", "session", "token"]


def test_estimate_tokens():
    assert estimate_tokens("x" * 400) == 100
    assert estimate_tokens("") == 1
