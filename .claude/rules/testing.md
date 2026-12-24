---
paths:
  - "src/**"
  - "tests/**"
---

# Testing

- Make every behaviour change test-first with the `mattpocock-skills:tdd` skill. If test-first isn't feasible, say why and add the test afterwards. Edits to the outfit lists need no test.
- `uv run pytest --cov` must reach 100% of lines and branches. Give each `# pragma: no cover` a reason on the same line.
- Test through public interfaces, so tests survive any change that keeps behaviour the same (`docs/adr/0001-test-through-public-interfaces.md`). Today that means the command line and the state file. A module with a clear boundary gets unit tests at its own public interface.
- Match the test to the behaviour:
  - **Unit**: one rule of a module, through that module's public interface.
  - **Property** (`hypothesis`): anything that must hold for all inputs, such as no repeats within a cycle, or saving then loading state.
  - **Integration**: the command line end to end, from arguments and typed answers to output and state file.
- Drive the app with the `app` fixture and `tests/support.py`.
- Check the exact wording of screens in `tests/test_screens.py` only. Elsewhere, check names, counts and results.
- Read each venue's outfits from the app's output or state file, so edits to the outfit lists don't break tests.
- Before opening a PR that changes logic, run `uv run mutmut run`, then `uv run mutmut results`. For each surviving mutant in code you changed, add a test that catches it or explain in the PR why it doesn't matter.

## Isolation

Tests run in parallel and in random order, so each one sets up everything it needs.

- The autouse `isolated_state` fixture in `tests/conftest.py` gives each test its own state file. Child processes inherit it, provided you pass the current environment on.
- Hypothesis reuses that one file for every example in a test, so create a fresh path inside the test body when a property writes state.
- Set the date explicitly, because seasonal outfits make results differ in December. Leave the draw random and read the suggested outfit from the output.

## Known bugs

`tests/test_known_bugs.py` holds a strict expected failure for each open bug, with its issue number. A fix makes the test pass, which fails the suite until you remove the mark and move the test to the file it belongs in.
