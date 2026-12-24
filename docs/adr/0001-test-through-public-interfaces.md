# Test through public interfaces

Tests exercise a module only through its public interface, so that code can be restructured without rewriting the tests that protect it. Today the package has one public interface: the command line, together with the state file it reads and writes. The whole existing app is therefore tested there, including its edge cases, before any refactoring starts.

## Considered Options

- **Unit tests for the current functions**: they would point more precisely at a failure, but would break as soon as those functions were split, renamed or moved, which is what the tests need to make safe.

## Consequences

- A failing test shows what the user would see go wrong, not which function caused it.
- When a refactor creates a module with a clear boundary, that module gets unit tests at its own public interface. The command-line tests stay.
