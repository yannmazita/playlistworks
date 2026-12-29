# playlistworks

Work in progress! Early stage.

`playlistworks` is a playlist-driven music player built with Python and [QT/QML](https://doc.qt.io/qt-6/qmlreference.html).

![playlistworks_capture](https://github.com/user-attachments/assets/fd2aa53f-1f07-41a4-9a73-fa7a5acaed6f)

## Getting Started

### Prerequisites

1.  **Python 3.15**
2.  **uv:** Install [uv](https://docs.astral.sh/uv/getting-started/installation/).
3.  **GStreamer:**
    *   **Arch Linux**
        ```bash
        sudo pacman -S gstreamer gst-plugins-base gst-plugins-good gst-plugins-bad gst-plugins-ugly gst-libav python-gobject
        ```
    *   **Fedora**
        ```bash
        sudo dnf install gstreamer1-devel gstreamer1-plugins-base gstreamer1-plugins-good gstreamer1-plugins-bad-free gstreamer1-plugins-ugly python3-gobject
        ```
    *   **macOS** ([Homebrew](https://brew.sh))
        ```bash
        brew install pkgconf cairo glib gobject-introspection gstreamer
        ```

### Setup

1.  Clone repository and run the setup script:
    
    ```bash
    git clone https://github.com/yannmazita/playlistworks.git
    cd playlistworks
    ./scripts/setup.sh
    ```
2.  Start the application
    ```bash
    uv run python -m src.main
    ```
    On macOS, uv's Python does not search Homebrew's library folder, so add it when starting the application:
    ```bash
    DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix)/lib:/usr/local/lib:/usr/lib" uv run python -m src.main
    ```

## Tests

```bash
uv run pytest
```

The tests use generated audio files and a temporary database. Those of the main window need GStreamer, and are skipped without it.

To check that your own music can be scanned and searched, give its folder. It is only read, and your library is not changed:

```bash
PLAYLISTWORKS_TEST_LIBRARY=~/Music uv run pytest tests/library/test_music_folder.py
```

## Roadmap (MVP)
- **Metadata extraction and database**: ✅
- **Audio playback**: ✅
    *   Play, skip forward/backward, seek: ✅
    *   Play all songs currently displayed: ✅
    *   Volume: ✅
- **Playlists**: 🕙
    *   Tokenizer, lexer, parser, SQL generator: ✅
    *   Handling of any metadata field in JSON: ✅
    *   Search field, immediate response: ✅
    *   Per-playlist queries: ✅
    *   Playlist creation, update, deletion: ✅
    *   Dynamic playlists: ✅
    *   Static playlists: ❌
- **GUI**: 🕙
    *   Main window:  ✅
    *   Sorting: ✅

## Goals
- Fast dynamic playlist creation
- Desktop and iOS/Android versions

## Known bugs
- Column width is fixed
- No tracking of file changes after library scan

## Contributing

Contributions are welcome! `AGENTS.md` describes the layout, the checks and the
constraints. If you use AI tools, read
[AI-assisted contributions](AGENTS.md#ai-assisted-contributions) first.
