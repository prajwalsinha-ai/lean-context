---
name: lean-context
description: Find the relevant code in a repo and pack it into a token budget instead of reading whole files. Use before exploring an unfamiliar codebase, when context is tight, or when you need the few functions that matter for a question.
---

# Lean context

Reading whole files into context is the expensive default. Index
the repo once, then ask for the symbols that match the question,
sized to a budget.

## Workflow

1. Index once: `python lean.py index <repo>`
2. Ask: `python lean.py find "how does session expiry work" --budget 4000`
3. Read only what comes back. It carries file and line citations,
   so follow-ups can open exact ranges instead of whole files.
4. Use `--json` when another tool consumes the result.

## Rules

- Start with a small budget, 2000 to 4000 tokens. Widen only if
  the answer is not in what came back.
- Query with the words the code would use, plus the words the
  question uses. Symbol names match exactly and rank first.
- Ranking is BM25 over names, signatures, docstrings and paths.
  It finds vocabulary matches, not meaning. If nothing matches,
  change the words before widening the budget.
- The percentage line tells you what share of the repo you read.
  If it is not small, the budget is too big or the repo is tiny.
