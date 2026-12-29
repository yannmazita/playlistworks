# tests.app.test_window
"""Use the real main window, without a display: scan a folder, search, use playlists."""

import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QPointF, Qt  # noqa: E402
from PySide6.QtQuick import QQuickItem  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from src.common.database import get_db_connection, initialize_database  # noqa: E402
from src.common.utils.path import SRC_PATH  # noqa: E402
from src.common.utils.settings import settings  # noqa: E402
from tests.audio import make_library, make_mp3  # noqa: E402

try:
    from src.common.services.backend import BackendServices
    from src.common.services.gui import GuiServices
except (ImportError, ValueError) as error:
    pytest.skip(f"GStreamer is not available: {error}", allow_module_level=True)


class Window:
    """The main window, used the way a person does."""

    def __init__(self, gui: GuiServices):
        self.gui = gui
        self.backend = gui.backend
        self.library = gui.backend.get_library()
        self.warnings: list[str] = []
        gui.engine.warnings.connect(
            lambda errors: self.warnings.extend(error.toString() for error in errors)
        )
        gui.engine.load(os.path.join(SRC_PATH, "Main.qml"))
        self.window = gui.engine.rootObjects()[0]
        self.search_field = self.find("Search library or playlist", "placeholderText")

    def process_events(self):
        self.gui.app.processEvents()
        # Left to the main event loop otherwise, which the tests do not run
        self.gui.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def wait_until(self, condition, timeout: float = 10):
        end = time.monotonic() + timeout
        while not condition():
            assert time.monotonic() < end, "Timed out"
            self.process_events()
            time.sleep(0.001)

    def _items(self, item: QQuickItem | None = None):
        item = item or self.window.contentItem()
        if item.isVisible():
            yield item
            for child in item.childItems():
                yield from self._items(child)

    def _find_all(self, text: str, name: str = "text") -> list[QQuickItem]:
        # Drawing a frame puts the rows of the tables in place
        self.window.grabWindow()
        return [item for item in self._items() if item.property(name) == text]

    def find(self, text: str, name: str = "text") -> QQuickItem:
        self.wait_until(lambda: self._find_all(text, name))
        return self._find_all(text, name)[0]

    def is_shown(self, text: str) -> bool:
        return bool(self._find_all(text))

    @staticmethod
    def _center(item: QQuickItem) -> QPointF:
        return item.mapToScene(QPointF(item.width() / 2, item.height() / 2))

    def click(self, item: QQuickItem):
        QTest.mouseClick(
            self.window,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            self._center(item).toPoint(),
        )
        self.process_events()

    def search(self, text: str):
        self.search_field.setProperty("text", text)
        self.process_events()

    @property
    def search_text(self) -> str:
        return self.search_field.property("text")

    def titles(self) -> list[str]:
        """Titles in the song table."""
        songs = self.library.get_current_song_model()._songs
        return sorted(song.get_tag_display("TITLE") for song in songs)

    def scan(self) -> list[str]:
        """Scan the library and return the names of the files that failed."""
        results: list[list] = []
        self.backend.scanFinished.connect(results.append)
        self.backend.scan_library()
        self.wait_until(lambda: results)
        self.backend.scanFinished.disconnect(results.append)
        return sorted(path.name for path, _ in results[0])

    def open_playlist(self, name: str):
        self.click(self.find(name))

    def delete_playlist(self, name: str):
        y = self._center(self.find(name)).y()
        buttons = self._find_all("Delete")
        self.click(min(buttons, key=lambda item: abs(self._center(item).y() - y)))
        self.find(f"Are you sure you want to delete the playlist '{name}'?")
        yes = self._find_all("&Yes") or self._find_all("Yes")
        self.click(yes[0])
        self.wait_until(lambda: not self.is_shown(name))


@pytest.fixture(scope="module")
def music(tmp_path_factory):
    return make_library(tmp_path_factory.mktemp("app") / "music")


@pytest.fixture(scope="module")
def scanned_window(music):
    """The window after a first scan, using a temporary database."""
    with pytest.MonkeyPatch.context() as patch:
        # The scan opens its own connection from the settings
        patch.setattr(settings, "database_filename", str(music.parent / "test.db"))
        connection = get_db_connection()
        initialize_database(connection)
        backend = BackendServices(connection)
        window = Window(GuiServices(backend))
        window.gui.directory_handler.handleDirectorySelected(f"file://{music}")
        window.failed_files = window.scan()  # type: ignore
        yield window

        window.window.close()
        del window.search_field, window.window, window.gui.engine
        backend._worker_thread.quit()
        backend._worker_thread.wait()
        connection.close()


@pytest.fixture
def window(scanned_window):
    """The window showing the library, with two playlists."""
    library = scanned_window.library
    library.createPlaylist("My rock", "genre:rock", True)
    library.createPlaylist("My nineties", "date:<2000 date:>1989", True)
    scanned_window.click(scanned_window.find("All Songs"))
    scanned_window.search("")
    scanned_window.warnings.clear()
    yield scanned_window

    for playlist in library._playlists_repository.find_many():
        library.deletePlaylist(playlist.id)
    errors = [text for text in scanned_window.warnings if "Error" in text]
    assert errors == []


ALL = ["", "Jóga", "Nobody", "T.N.T.", 'The "So What" Song']


def test_scan(window):
    assert window.failed_files == ["broken.m4a", "empty.mp3"]
    assert window.titles() == ALL


def test_scan_again_adds_new_songs(window, music):
    new = make_mp3(music / "new.mp3", title="New")
    try:
        assert window.scan() == ["broken.m4a", "empty.mp3"]
        assert window.titles() == sorted([*ALL, "New"])
    finally:
        new.unlink()
        repository = window.library._song_repository
        repository.delete_many({"path": str(new)})


@pytest.mark.parametrize(
    "query, titles",
    [
        ("björk", ["Jóga"]),
        ('artist:"Björk"', ["Jóga"]),
        ("artist:AC/DC", ["T.N.T."]),
        ("P!nk", ['The "So What" Song']),
        ("genre:hop", ["Jóga"]),
        ("date:>2020", ["Nobody"]),
        ("track:5", ["Jóga", "Nobody"]),
        ("compilation:1", ["Nobody"]),
        ("!genre:rock title:", ["Jóga", 'The "So What" Song']),
        ("nothing", []),
    ],
)
def test_search(window, query, titles):
    window.search(query)
    assert window.titles() == titles


def test_invalid_search_shows_the_error(window):
    window.search("title:nobody")
    window.search("title:nobody and")
    assert window.titles() == ["Nobody"]
    assert window.is_shown("Search term expected (character 17)")
    window.search("title:nobody")
    assert not window.is_shown("Search term expected (character 17)")


def test_search_inside_a_playlist(window):
    window.open_playlist("My rock")
    assert window.titles() == ["Nobody", "T.N.T."]
    window.search("track:5")
    assert window.titles() == ["Nobody"]
    window.search("")
    assert window.titles() == ["Nobody", "T.N.T."]


def test_changing_playlists_clears_the_search(window):
    window.open_playlist("My rock")
    window.search("nobody")
    window.open_playlist("My nineties")
    assert window.search_text == ""
    assert window.titles() == ["Jóga"]

    window.search("nothing")
    window.click(window.find("All Songs"))
    assert window.search_text == ""
    assert window.titles() == ALL
    window.search("nobody")
    assert window.titles() == ["Nobody"]


def test_delete_another_playlist(window):
    window.open_playlist("My rock")
    window.search("nobody")
    window.delete_playlist("My nineties")
    assert window.titles() == ["Nobody"]
    window.search("t.n.t.")
    assert window.titles() == ["T.N.T."]
    window.search("jóga")
    assert window.titles() == []


def test_delete_the_open_playlist(window):
    window.open_playlist("My rock")
    window.delete_playlist("My rock")
    assert window.titles() == ALL
    window.search("jóga")
    assert window.titles() == ["Jóga"]
