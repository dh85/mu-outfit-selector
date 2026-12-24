---
paths:
  - "src/**"
  - "tests/**"
---

# Testing

- Make every behaviour change test-first with the `mattpocock-skills:tdd` skill. If test-first isn't feasible, say why and add the test afterwards. Edits to the outfit lists need no test.
- Cover every line and branch you add or change: `uv run pytest --cov --cov-report=term-missing`.
- Match the test to the behaviour:
  - **Unit**: one rule, such as what starts a new cycle.
  - **Property** (`hypothesis`): anything that must hold for all inputs, such as no repeats within a cycle, or saving then loading state.
  - **Integration**: the command line end to end, from arguments and typed answers to output and state file.
- Before opening a PR that changes logic, run `uv run mutmut run`, then `uv run mutmut results`. For each surviving mutant in code you changed, add a test that catches it or explain in the PR why it doesn't matter.

## Isolation

Tests run in parallel and in random order, so each one sets up everything it needs.

- The autouse `isolated_state` fixture in `tests/conftest.py` gives each test its own state file. Child processes inherit it, provided you pass the current environment on.
- Hypothesis reuses that one file for every example in a test, so create a fresh path inside the test body when a property writes state.
- Control the date and the random draw explicitly. Seasonal outfits make results differ in December.
