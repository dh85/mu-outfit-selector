# Outfit Rotation

A command-line app that picks a random outfit for a venue, without repeating one until you've worn every outfit for that venue.

## Setup

You need [uv](https://docs.astral.sh/uv/). If you use [mise](https://mise.jdx.dev/), this installs the right versions of uv and Python, along with Claude Code and the GitHub CLI:

```sh
mise install
```

Then run the app from the project folder:

```sh
uv run outfit-rotation
```

To run `outfit-rotation` from any folder, install it as a tool:

```sh
uv tool install .
```

After changing the code or outfits, update the installed copy with `uv tool install --reinstall .`.

## Usage

With no options, the app shows a menu of venues. Choose one by number or name and it suggests an outfit:

```text
Beach
-----
Cycle 1: 0/12 worn, 12 available.

Wear: Neon Static
[Y] Mark worn / [S] Skip / [B] Back:
```

- **Y** or Enter marks it worn and exits.
- **S** leaves it unworn and suggests another.
- **B** leaves it unworn and goes back to the menu.

The menu can also show your progress, or reset one venue or all of them.

Ctrl-C or Ctrl-D closes the app at any point, leaving the current outfit unworn.

You can skip the menu with these options:

| Command | What it does |
| --- | --- |
| `outfit-rotation --venue Beach` | Suggest an outfit for one venue |
| `outfit-rotation --status` | Show progress for every venue |
| `outfit-rotation --reset Beach` | Clear one venue's worn history |
| `outfit-rotation --reset-all` | Clear all worn history |
| `outfit-rotation --state-file PATH` | Use a different history file |

Use only one of `--venue`, `--status`, `--reset` and `--reset-all` at a time. Put quotes around venue names that contain spaces. The two reset options act straight away, without asking you to confirm.

## How the rotation works

- Each venue has its own cycle. An outfit you mark worn won't be suggested there again until you've worn the rest.
- When a new cycle starts, the outfit you wore last is suggested only after all the others.
- Venues don't share history. If an outfit belongs to two venues, wearing it for one leaves it unworn for the other.
- **All** contains every outfit and works like any other venue, with its own cycle.
- Seasonal outfits are only suggested in December, except at Christmas Party, where they're always available.

[`GLOSSARY.md`](GLOSSARY.md) defines the terms used here.

## Where history is saved

| System | File |
| --- | --- |
| Linux and macOS | `~/.local/state/outfit-rotation/state.json` |
| Windows | `%LOCALAPPDATA%\outfit-rotation\state.json` |

On Linux and macOS, `XDG_STATE_HOME` replaces `~/.local/state` if you've set it. To use a different file, set `OUTFIT_STATE_FILE` or pass `--state-file`.

If the file is damaged, the app saves a copy beside it and starts with an empty history. The app stops and leaves the file unchanged if it can't open the file, can't save that copy, or finds that a newer version of the app saved the file.

You can use the app in more than one window. Outfits you mark worn in one are kept when you mark one worn in another.

## Changing the outfits

Outfits are listed by venue in `VENUE_POOLS`, in `src/outfit_rotation/outfit_rotation.py`.

- **Add:** put the name under each venue it suits. It joins the current cycle as unworn, and is added to All automatically.
- **Rename:** the new name counts as a new, unworn outfit.
- **Make seasonal:** also add the name to `SEASONAL_OUTFITS`.

## Development

Run these checks before committing. GitHub runs them on every pull request too:

```sh
uv run ruff check
uv run ruff format --check
uv run ty check
uv run pytest --cov
```

`uv run ruff check --fix` and `uv run ruff format` fix most style problems.

Tests run in parallel and in random order, each with its own temporary history file. They fail if any line or branch isn't covered. Leave out `--cov` when running only some of them, such as `uv run pytest -k seasonal`.

Tests marked as expected failures in `tests/test_known_bugs.py` describe known bugs, each with its GitHub issue number.

Mutation tests make small deliberate mistakes in the code and fail if the tests don't notice one. They take about a minute, and GitHub runs them on pull requests that change code or tests:

```sh
mise run mutants    # or: uv run python scripts/mutants.py
```

Mistakes that make no difference are listed, with reasons, in `tests/harmless_mutants.toml`. The run also fails if an entry there is no longer needed.

To try the app without touching your own history:

```sh
OUTFIT_STATE_FILE="$(mktemp -d)/state.json" uv run outfit-rotation
```
