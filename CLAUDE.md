## Working on this repo

- Work on a branch and open a PR against `main`. Commit, push and merge only when the user asks.
- The app has no runtime dependencies. Ask the user before adding one.
- A change is done when the checks under "Development" in `README.md` pass. A Stop hook runs them on uncommitted Python changes; run them yourself before committing.
- Rules for code and tests are in `.claude/rules/`. They load when you open a file in `src/` or `tests/`, so read them first if you edit those files through the shell.
- Update `README.md` in the same PR when a command, option or setup step changes.

## Agent skills

### Issue tracker

Issues and specs live in GitHub Issues for `dh85/outfit-rotation`, via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
