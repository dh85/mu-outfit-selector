---
paths:
  - "src/**"
  - "tests/**"
---

# State and worn history

The default state file holds the user's real worn history. Marking an outfit worn and both reset options write to it immediately, and `--reset` and `--reset-all` don't ask first.

- When running the app yourself, always use a throwaway file: `OUTFIT_STATE_FILE="$(mktemp -d)/state.json" uv run outfit-rotation`.
- Keep every existing state file loadable with its history intact when you change the format. `WornHistory` in `src/outfit_rotation/history.py` treats a file it can't decode as corrupt and starts afresh, so a decoding mistake wipes history without crashing.
- History is keyed by name:
  - **Outfit renamed or removed**: its history is dropped, and the new name counts as unworn. Warn the user and get a yes first.
  - **Venue renamed**: carry its history over in `_read` in the same file, as it does for "Christmas" → "Christmas Party".
- Each venue keeps separate history, even for outfits it shares with others. This is deliberate.
