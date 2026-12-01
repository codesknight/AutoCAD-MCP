# 2026-12-02 — Optional ID-only deletion observation

Cooperative work for Cader Issue20/BUG221 and the existing execution-evidence integration (draft MCP PR50). Actual large-source Cader attempt83 still uses adf8f45; each delete reads about four thousand geometric summaries and takes about30 seconds. This candidate avoids per-entity geometry properties while preserving complete native ID enumeration. The active old backend/worktree was not changed.

Files: `cad/entity_presence.py`, QueryMixin, backend readonly operation registration, execution support matrix, pure and execution-boundary tests. No mutator, recovery grant, journal write classification or public-tool count changes.

Actual offline results in the isolated `codex/com-entity-presence` worktree: targeted68 passed; full `python -m pytest -q`420 passed,34 skipped (52.75s). Twenty helper cases cover4001 IDs, empty ModelSpace, strict inputs, malformed/duplicate Native IDs, count changes, incomplete enumeration, getter/iterator failures and changed documents. Four COMBackend-boundary cases cover successful readonly evidence and strict bool/float/string rejection with no native mutation. These are fixtures, not real CAD timings.

The first full invocation was run from the Cader directory and failed collection of repository `scripts`/`benchmarks`; the retained failure was corrected by using the MCP worktree as cwd, then the full suite passed. No product logic was relaxed to fix collection. Cader adapter/typecheck,1388 Node tests and smoke also passed.

Real CAD latency, end-to-end capability negotiation and original35-window/global/final-DWG acceptance remain pending safe cold deployment from a strictly verified Saved checkpoint. Do not report speedup, whole-task acceptance or merge readiness from these offline results. Raw private source images, full Native snapshots and logs stay in Cader's private `.cader/runs/whole-sheet-20261127/bug221-*` evidence.
