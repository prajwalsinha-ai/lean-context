"""Rank symbols against a question and pack the best into a budget.

Ranking is BM25 over symbol name, signature, docstring and file
path, with a boost for exact name matches. No embeddings, no API
calls: code search is mostly vocabulary, and BM25 is honest about
that. The packer then walks the ranking and takes symbols until
the token budget is full, skipping near-duplicates from the same
file region.
"""

import math
import re
from collections import Counter

WORD = re.compile(r"[a-z0-9]+")


def tokenize(text):
    # Split camelCase and snake_case so names match questions.
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    return WORD.findall(text.lower())


def _document(symbol):
    return tokenize(" ".join([
        symbol["name"], symbol["signature"], symbol["doc"],
        symbol["file"]]))


def rank(symbols, query, limit=50):
    query_terms = tokenize(query)
    if not query_terms or not symbols:
        return []
    documents = [_document(s) for s in symbols]
    lengths = [len(d) for d in documents]
    average = sum(lengths) / len(lengths) if lengths else 1
    frequencies = Counter()
    for doc in documents:
        frequencies.update(set(doc))
    total = len(documents)
    k1, b = 1.5, 0.75
    scored = []
    for symbol, doc, length in zip(symbols, documents, lengths):
        counts = Counter(doc)
        score = 0.0
        for term in query_terms:
            if term not in counts:
                continue
            idf = math.log(1 + (total - frequencies[term] + 0.5)
                           / (frequencies[term] + 0.5))
            tf = counts[term]
            score += idf * tf * (k1 + 1) / (
                tf + k1 * (1 - b + b * length / average))
        # Exact symbol-name match beats fuzzy relevance.
        if query.strip().lower() in symbol["name"].lower():
            score += 5.0
        if score > 0:
            scored.append((score, symbol))
    scored.sort(key=lambda pair: -pair[0])
    return scored[:limit]


def pack(ranked, budget_tokens):
    """Greedily take top symbols until the budget is full."""
    chosen = []
    used = 0
    taken_ranges = []
    for score, symbol in ranked:
        cost = symbol["tokens"] + 12  # header overhead
        if used + cost > budget_tokens:
            continue
        overlap = any(
            symbol["file"] == f and not (symbol["end"] < start
                                         or symbol["start"] > end)
            for f, start, end in taken_ranges)
        if overlap:
            continue
        chosen.append((score, symbol))
        taken_ranges.append((symbol["file"], symbol["start"],
                             symbol["end"]))
        used += cost
    return chosen, used
