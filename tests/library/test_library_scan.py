# tests.library.test_library_scan
import sqlite3
import wave
from pathlib import Path
from types import SimpleNamespace

import pytest
from mutagen.mp4 import MP4Tags

from src.common.database import initialize_database
from src.features.library.repository import SongsRepository
from src.features.library.services import library as library_module
from src.features.library.services.library import LibraryServices
from src.features.library.utils.metadata import get_tags


@pytest.fixture
def repository():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    initialize_database(connection)
    yield SongsRepository(connection)
    connection.close()


def make_wav(path: Path) -> Path:
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(8000)
        file.writeframes(bytes(1600))
    return path


def scan(repository, folder, paths) -> list[str]:
    """Scan files in the given order and return the names of those that failed."""
    services = LibraryServices(folder, repository)
    services._paths = iter(paths)
    return [path.name for path, _ in services.populate_database()]


def song_names(repository) -> list[str]:
    return [Path(song.path).name for song in repository.find_many()]


def test_mp4_flags_are_stored_as_lists(repository, tmp_path, monkeypatch):
    tags = MP4Tags()
    tags["\xa9nam"] = ["Title"]
    tags["cpil"] = tags["pgap"] = tags["pcst"] = True
    expected = {
        "TITLE": ["Title"],
        "COMPILATION": [True],
        "GAPLESS_ALBUM": [True],
        "PODCAST": [True],
    }
    assert get_tags(SimpleNamespace(tags=tags)) == expected  # type: ignore

    # They are accepted by Song, saved and found
    monkeypatch.setattr(library_module, "get_tags", lambda _: expected)
    assert scan(repository, tmp_path, [make_wav(tmp_path / "a.wav")]) == []
    assert len(repository.search_songs("compilation:1")) == 1


def test_unreadable_file_is_skipped(repository, tmp_path):
    first, last = make_wav(tmp_path / "a.wav"), make_wav(tmp_path / "c.wav")
    broken = tmp_path / "b.m4a"
    broken.write_bytes(b"\0\0\0\x08ftypnot audio")
    cover = tmp_path / "cover.jpg"
    cover.write_bytes(b"not audio")

    assert scan(repository, tmp_path, [first, broken, cover, last]) == ["b.m4a"]
    assert song_names(repository) == ["a.wav", "c.wav"]


def test_file_with_invalid_metadata_is_skipped(repository, tmp_path, monkeypatch):
    paths = [make_wav(tmp_path / name) for name in ("a.wav", "b.wav", "c.wav")]
    results = iter([{}, {"TITLE": "not a list"}, {}])
    monkeypatch.setattr(library_module, "get_tags", lambda _: next(results))

    assert scan(repository, tmp_path, paths) == ["b.wav"]
    assert song_names(repository) == ["a.wav", "c.wav"]


def test_scanning_again_only_adds_new_songs(repository, tmp_path, monkeypatch):
    # The library folder may be given as a relative path
    monkeypatch.chdir(tmp_path)
    folder = Path("music")
    folder.mkdir()
    make_wav(folder / "a.wav")
    assert LibraryServices(folder, repository).populate_database() == []

    song = repository.find_many()[0]
    song.app_data.rating = 4
    repository.update(song.id, song)
    make_wav(folder / "b.wav")

    assert LibraryServices(folder, repository).populate_database() == []
    assert sorted(song_names(repository)) == ["a.wav", "b.wav"]
    assert repository.find_by_id(song.id) == song


def test_database_errors_stop_the_scan(repository, tmp_path):
    path = make_wav(tmp_path / "a.wav")
    repository.conn.execute("DROP TABLE songs")
    with pytest.raises(sqlite3.Error):
        scan(repository, tmp_path, [path])
