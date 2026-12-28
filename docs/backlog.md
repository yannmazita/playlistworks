# Backlog

Open tasks and known issues. Each entry states the evidence it is based on, so
it can be re-checked before work starts. Move entries to **Done** (with the
commit) when they are resolved.

## Open

### 1. The seek bar does not move during playback on macOS

- **Area:** player — `_update_playback_state` in
  `src/features/player/services/playback.py`
- **Found:** 2026-12-28, while testing the upgrade to Python 3.15 and PySide6
  6.12. It also happens on Python 3.13 with PySide6 6.8.
- **Problem:** GStreamer's messages are handled in the GLib main loop thread,
  which starts the position timer. Qt refuses with "QObject::startTimer: Timers
  cannot be started from another thread", so `positionChanged` is never emitted.
  Playback and seeking work. Linux was not tested.
- **Suggested fix:** pass state changes to the Qt main thread, for example with a
  queued signal, and start and stop the timer there.
- **Done when:** `positionChanged` is emitted during playback and the warning is
  gone.

## Done
