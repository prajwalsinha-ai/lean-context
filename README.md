# lean-context

Find the code that matters. Pack it into a token budget. Stop reading whole repos.

An agent dropped into an unfamiliar codebase usually starts by reading files, whole ones, until the context window fills with code that mostly does not matter for the question. That is slow, expensive, and it buries the three functions that actually answer the question under ten thousand tokens of noise.

lean-context indexes a repo into symbols, functions, classes and methods, each with its file, line range, signature, docstring and token cost. Then you ask a question and a budget, and it returns the most relevant symbols that fit.

```bash
python lean.py index ./my-repo
# Indexed 2 files, 207 symbols, about 51393 tokens of code

python lean.py find "how is the cost of a routed task calculated" --budget 1500
# Budget: 1500 tokens, used about 1494, repo is about 51393 (2.9% of it)
# --- escalate_for_context (function) router.py:420-455 ---
# ...
```

That example is real: it is this tool run against another of my repos. The answer to the question lives in about 3 percent of the code, and now the agent reads that 3 percent, with citations, instead of everything.

## How it works

Indexing parses Python properly with the ast module, so signatures, docstrings and line ranges are exact. JavaScript, TypeScript, Go, Rust, Java, Ruby, PHP, C, C++ and C# get a regex pass for declarations, good enough to find and rank code. Vendored and generated directories are skipped.

Ranking is BM25 over symbol name, signature, docstring and file path, with camelCase and snake_case split so names match questions, and a boost for exact symbol-name matches. No embeddings, no API calls, no model. Code search is mostly vocabulary, and BM25 is honest about that.

Packing walks the ranking and takes symbols until the budget is full, skipping overlapping ranges so a class and its own method do not both eat budget. Output is a plain context block, or JSON with `--json` for other tools.

## Use it as an agent skill

The skill in skills/lean-context teaches an agent the workflow: index once, ask with a small budget, read only what comes back, widen only if the answer is missing.

## Honest limits

BM25 finds vocabulary matches, not meaning. Ask about "session expiry" and it finds validate_session; ask about "why do users get logged out" and it may not, because those words are not in the code. Embeddings would fix that at the cost of a model dependency, and for a first pass over a repo, vocabulary is usually enough.

The non-Python index is regex, not parsing. It will miss some declarations and misjudge some body lengths. Python is exact.

Token counts are estimates, about four characters per token. Close enough for budgeting, not exact for billing.

There is no incremental index yet. Re-indexing is fast, a 50k-token repo takes well under a second, so this has not hurt yet.

## Files

- indexer.py: symbol extraction, Python ast plus regex for other languages
- ranker.py: BM25 ranking and budget packing
- lean.py: the CLI
- examples/sample-app: a small app to try it on
- skills/lean-context: the agent skill

## Tests

```bash
python -m pytest test_lean.py -v
```

Eight tests: indexing across languages, exact Python line ranges, ranking order, exact-name boost, budget respected, overlap skipped.
