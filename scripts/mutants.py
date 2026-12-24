"""Run every mutation test from a clean start, and fail on any mutant that isn't caught or known to be harmless.

mutmut can reuse out-of-date results, for example after a change to tests/support.py, so this always deletes them.
"""

import shutil
import subprocess
import sys
import tomllib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HARMLESS = ROOT / "tests" / "harmless_mutants.toml"
CAUGHT = {"killed", "timeout"}

# The lines a mutant removes and the lines it puts in their place.
type Change = tuple[str, str]


def mutmut(*arguments: str) -> str:
    command = [sys.executable, "-m", "mutmut", *arguments]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    if result.returncode:
        raise SystemExit(f"mutmut {arguments[0]} failed:\n{(result.stdout + result.stderr)[-4000:]}")
    return result.stdout


def change_made_by(mutant: str) -> Change:
    # The first two lines of a diff name the files.
    body = mutmut("show", mutant).split("\n+++ ", 1)[1].splitlines()[1:]
    before, after = ("\n".join(line[1:].strip() for line in body if line.startswith(sign)) for sign in "-+")
    return before, after


def harmless_changes() -> set[Change]:
    groups = tomllib.loads(HARMLESS.read_text(encoding="utf-8"))["harmless"]
    return {(before, after) for group in groups for before, after in group["changes"]}


def main() -> int:
    shutil.rmtree(ROOT / "mutants", ignore_errors=True)
    mutmut("run")

    lines = [line.strip() for line in mutmut("results", "--all", "true").splitlines() if ": " in line]
    results = dict(line.rsplit(": ", 1) for line in lines)
    print(", ".join(f"{count} {status}" for status, count in Counter(results.values()).most_common()))
    if "killed" not in results.values():
        print("No mutant was caught, so the run itself must have gone wrong.")
        return 1

    missed = [mutant for mutant, status in results.items() if status not in CAUGHT]
    with ThreadPoolExecutor(4) as pool:
        changes = dict(zip(missed, pool.map(change_made_by, missed), strict=True))
    harmless = harmless_changes()

    failed = False
    for mutant, (before, after) in changes.items():
        if results[mutant] != "survived" or (before, after) not in harmless:
            failed = True
            print(f"\nNot caught ({results[mutant]}): {mutant}\n- {before}\n+ {after}")
    for before, after in sorted(harmless - set(changes.values())):
        failed = True
        print(f"\nNo longer needed in {HARMLESS.relative_to(ROOT)}:\n- {before}\n+ {after}")
    if not failed:
        print(f"Every mutant was caught, apart from {len(missed)} known to be harmless.")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
