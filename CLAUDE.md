# CLAUDE.md – Working rules for this repository

This project is built in phases with a human in the loop. Claude Code loads this file
automatically at the start of every session. Follow it exactly.

## 1. At the start of EVERY session (before writing any code)

1. Read `docs/PROGRESS.md` (current phase, status, key facts, last session log).
2. Read the "Project Status" table in `README.md`.
3. Read `graphify-out/GRAPH_REPORT.md` for the code structure. Use `graphify query "<question>"`
   for specific questions instead of opening or grepping every file.
4. Read only the section of `PROJECT_SPEC.md` for the current phase.
5. Then tell the human, in 3–5 lines: current phase, its status, what is left, and what you plan
   to do next. **Wait for a "go" before coding.**

If `docs/PROGRESS.md` and the code disagree, trust the code, report the mismatch to the human,
and fix `PROGRESS.md` after they confirm.

## 2. Phase discipline

- Work ONLY on the current phase. Do not start tasks from a later phase, even small ones.
- A phase is done only when every Definition of Done (DoD) item in `PROJECT_SPEC.md` is
  verified by actually running the command or test, not by assuming.
- When a phase is done:
  1. Run its DoD checks and show the output.
  2. Update `docs/PROGRESS.md`: phase tracker, "Current state", key facts, session log.
  3. Update the "Project Status" table in `README.md`.
  4. Record design choices and their reasons in `docs/DECISIONS.md`.
  5. Rebuild the knowledge graph: `/graphify . --update`.
  6. Make a final commit for the phase's docs and graph (see section 7 for commit rules).
  7. Set status to `DONE – WAITING FOR HUMAN APPROVAL`.
  8. **STOP.** Ask: "Phase N is complete. Shall I push to GitHub and start Phase N+1 (<name>)?"
- **Never start the next phase automatically.** Only an explicit "yes" from the human starts it.

## 3. No hallucination rules

- Never claim a file, function, or result exists without having read or run it in this session.
- Never invent numbers. Every metric anywhere (README, docs, chat) must be read from
  `reports/metrics.json` or from command output shown in this session.
- If you are unsure how something works in this repo, check the graph or open the file. Don't guess.
- If a command fails, show the real error and fix the cause. Never mark the step done anyway.

## 4. Ask the human before you

- install a package not in `requirements.txt`
- delete or rename files or folders
- change the plan in `PROJECT_SPEC.md`
- run anything expected to take more than ~10 minutes
- touch credentials or `.env`

## 5. Never

- commit `data/`, `.env`, `kaggle.json`, or model files larger than 50 MB
- use balance columns or `isFlaggedFraud` in feature set A (see PROJECT_SPEC.md, "Leakage warning")
- use the TEST split before Phase 6
- shuffle data across time when splitting

## 6. Before ending a session (even mid-phase)

Append a session-log entry to `docs/PROGRESS.md` (done, files changed, next step), so the next
session can continue without re-reading the code.

## 7. Git and commits – work like a professional engineer

- **No AI attribution anywhere.** No `Co-Authored-By` trailer, no "Generated with Claude Code"
  line, and no mention of Claude or AI in commit messages, PR descriptions, code comments,
  or docs. This is also enforced by `.claude/settings.json` (see below). Commits use the
  repository owner's own git `user.name` and `user.email`; never change the git config.
- **Commit when a logical unit of work is done and working**, not on a timer and not only once
  per phase. One commit = one coherent change that passes its tests, for example:
  - `feat(data): add Kaggle download script with row-count verification`
  - `feat(etl): add schema validation and data-quality report`
  - `test(features): verify window features use only past steps`
  - `fix(etl): handle zero-balance merchant rows`
  - `docs: update progress for phase 2`
- **Commit message format (Conventional Commits):** `type(scope): short imperative summary`,
  max ~72 characters, lowercase, no full stop. Types: `feat, fix, refactor, test, docs, chore,
  perf, build, ci`. Add a short body only when the *why* is not obvious from the summary.
- **Never commit:** broken code, failing tests, debug prints, commented-out blocks, data files,
  secrets, or large model files. Run `make test` (once tests exist) before each commit.
- **Stage files explicitly** (`git add <paths>`), never blindly `git add .`; check `git status`
  and `git diff --staged` first.
- **Push only after the human approves** (normally at the end of a phase). Never force-push.
- Branching: work on `main` for this solo project unless the human asks for a feature branch.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- When graphify-out/graph.json exists, use the graph before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. For a precise structural lookup, run a terse `file:line` command — `graphify def NAME`, `graphify callers NAME` / `graphify callees NAME` (add `--depth 3` for callers of callers), `graphify chain FROM TO`, `graphify importers FILE`, `graphify tests NAME`, or `graphify outline FILE`; `callers` already cross-checks with rg, so do not grep again to confirm. Use `graphify query "<question>"` for a broad question about how a feature spans files. Read raw files only for the lines these commands point to. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. When the answer is under a Markdown heading, `graphify section "<heading>"` prints that section's text, so the .md need not be opened. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.
