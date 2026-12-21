# Design decisions

Each entry: what was decided, and why. Newest at the bottom of each phase.

## Phase 0 – Setup

### D0.1 Java 17 from Homebrew `openjdk@17`, pinned via `JAVA_HOME` in the Makefile
- PySpark 3.5 supports Java 8/11/17 only; the machine's default JDK is Java 26.
- The Temurin 17 cask needs `sudo` (interactive password), so the keg-only `openjdk@17`
  formula is used instead. It is not registered with macOS, and `/usr/libexec/java_home -v 17`
  falls back to Java 26 on this machine, so the Makefile sets
  `JAVA_HOME ?= $(brew --prefix openjdk@17)`. `?=` lets CI or another machine override it.
- The system default Java is left unchanged; only project commands use 17.

### D0.2 `uv` manages the virtual environment
- `.venv` was created with `uv` and has no `pip`. `make setup` uses `uv venv` and
  `uv pip install -r requirements.txt`, then installs the package in editable mode.
  Dependencies are still declared only in `requirements.txt`.

### D0.3 Makefile targets for later phases fail loudly
- `data, etl, eda, features, train, evaluate, app` exist (spec section 3) but print
  "Not implemented yet (Phase N)" and exit 1, so nobody mistakes a no-op for success.
  Each is wired up in its own phase.

### D0.4 graphify graph built with the AST-only CLI
- `graphify update .` builds the code graph without an LLM or API key. The `/graphify` skill
  can later add semantic (doc) extraction.
- Committed: `graphify-out/GRAPH_REPORT.md` and `graph.json` (spec section 6).
  Ignored: `graph.html`, `cache/`, `manifest.json` (regenerated locally).

### D0.5 Machine-specific Claude Code hooks stay out of git
- `graphify claude install` writes hooks with an absolute path to `.venv/bin/graphify`.
  They go in the gitignored `.claude/settings.local.json`; the committed
  `.claude/settings.json` holds only the attribution settings, so it works on any clone.

## Phase 1 – Data acquisition

### D1.1 Skip check counts newlines instead of parsing the CSV
- Counting `\n` bytes in 16 MB chunks checks the row count in about a second without loading
  the file, so re-running `make data` is cheap. Full verification (columns, fraud count,
  SHA-256) runs only after a fresh download.

### D1.2 Exact row count, taken from config
- `dataset.expected_rows` in `config/config.yaml` must match exactly. A partial or different
  file fails verification instead of flowing silently into the ETL.

### D1.3 Auth failures exit with code 2 and a help message
- kagglehub `UnauthenticatedError`/`CredentialError` or HTTP 401/403 are turned into a
  short how-to (kaggle.json or `.env`) instead of a stack trace. Other errors still raise, so
  real network problems stay visible.

