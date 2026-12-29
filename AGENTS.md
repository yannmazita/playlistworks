# playlistworks

Playlist-driven desktop music player: Python, Qt/QML (PySide6), GStreamer and
SQLite.

These instructions are for AI coding agents and the people using them. Human
contributors may find them useful too.

## AI-assisted contributions

AI tools are welcome, but a person is responsible for every contribution.

- Read and understand the whole change before you open a pull request, and answer
  review questions yourself.
- Disclose AI help. End each commit with a `Co-Authored-By:` trailer that names the
  tool and model, and name the tool in the pull request. Agents: do this without
  being asked, and never remove an existing attribution.
- Review the diff before you ask for a review, and remove what the change does not
  need. For a visible change, also run the application and check it.
- Agents must not open issues or pull requests, comment, or reply to reviewers,
  unless the person they work for asked for it. They also ask before pushing.
- Keep descriptions short: what changed and why.

Pull requests that ignore this may be closed without a detailed review.

## Layout

Python 3.15, managed with `uv`. Setup is in `README.md`.

- `src/main.py`, `src/Main.qml`: entry point and main window.
- `src/common/`: database connection and tables (`database.py`), generic
  repository, settings, shared QML components, and the services that connect
  Python to QML (`services/backend.py`, `services/gui.py`).
- `src/features/library/`: songs, scanning, table models and the search language
  (`services/query.py`, with the searchable fields in `fields.py`).
- `src/features/player/`: playback with GStreamer.
- `src/features/playlists/`: playlists and the songs in them.
- `tests/`: `tests/audio.py` generates the audio files the tests use.

## Working rules

- Make the smallest change that does the job, and leave unrelated code alone.
- Find the cause of a problem before fixing it.
- Add a test that fails without the fix when you fix a bug. Do not loosen existing
  tests to make them pass.
- Run the commands under Verification before calling a change done, and say which
  ones you did not run.
- Update the documentation that a change makes wrong.
- Work on a branch, with small commits that each do one thing.

## Verification

```bash
uv sync --locked
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Both Ruff commands pass on `main`: keep it that way.

`tests/app` uses the real main window without a display. It is skipped without
GStreamer: a run that skipped it does not verify a change to QML, the models or
the services. The tests in `test_music_folder.py` that need
`PLAYLISTWORKS_TEST_LIBRARY` are normally skipped.

The suite takes a few seconds. `tests/app` has hung once in a deadlock between
Qt's QML garbage collector and Python: stop a run that takes over a minute, run it
again, and report it.

To start the application on macOS:

```bash
DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix)/lib:/usr/local/lib:/usr/lib" uv run python -m src.main
```

## Constraints

- `pworks.db` in the repository root is the music library of the person running
  the application, and git ignores it. Never delete, replace or modify it. To try the application, set
  `DATABASE_FILENAME` to a temporary file.
- Tables are created with `CREATE TABLE IF NOT EXISTS` and there are no
  migrations: a changed column does not reach existing libraries. Plan for them
  before changing the tables.
- Scanning runs in a worker thread with its own SQLite connection
  (`src/common/services/backend_worker.py`). Use signals to reach the window from
  it.
- Scanning only reads music files. Never write to them.
