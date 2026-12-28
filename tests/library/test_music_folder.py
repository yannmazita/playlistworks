# tests.library.test_music_folder
"""
Scan a folder and check that its songs can be found again.

This runs on generated files. To check your own music as well, which is only read
and goes to a temporary database:

    PLAYLISTWORKS_TEST_LIBRARY=~/Music uv run pytest tests/library/test_music_folder.py
"""

import os
import sqlite3
import warnings
from pathlib import Path

import pytest

from src.common.database import initialize_database
from src.features.library.repository import SongsRepository
from src.features.library.schemas import Song
from src.features.library.services.library import LibraryServices
from tests.audio import make_library

REAL_LIBRARY = os.environ.get("PLAYLISTWORKS_TEST_LIBRARY")
# Each one takes a few searches through the whole library
MAX_SEARCHED_SONGS = 100


@pytest.fixture(
    scope="module",
    params=[
        "generated",
        pytest.param(
            "real",
            marks=pytest.mark.skipif(
                not REAL_LIBRARY, reason="PLAYLISTWORKS_TEST_LIBRARY is not set"
            ),
        ),
    ],
)
def folder(request, tmp_path_factory) -> Path:
    """The folder to scan."""
    if request.param == "generated":
        return make_library(tmp_path_factory.mktemp("library") / "music")
    path = Path(REAL_LIBRARY).expanduser()  # type: ignore
    assert path.is_dir(), f"{path} is not a folder"
    return path


@pytest.fixture(scope="module")
def scanned(folder, tmp_path_factory):
    """The repository after a scan, and the names of the files that failed."""
    connection = sqlite3.connect(tmp_path_factory.mktemp("database") / "test.db")
    connection.row_factory = sqlite3.Row
    initialize_database(connection)
    repository = SongsRepository(connection)
    errors = LibraryServices(folder, repository).populate_database()
    yield repository, errors
    connection.close()


def sample(songs: list[Song]) -> list[Song]:
    """Songs spread over the whole library."""
    return songs[:: max(1, len(songs) // MAX_SEARCHED_SONGS)][:MAX_SEARCHED_SONGS]


def test_songs_are_added(scanned, request):
    repository, errors = scanned
    assert repository.count() > 0
    if "generated" in request.node.name:
        assert {path.name for path, _ in errors} == {"broken.m4a", "empty.mp3"}
        assert repository.count() == 5
    else:
        # Files can really be broken: list them, it is not a failure
        for path, error in errors:
            warnings.warn(f"Not added: {path}: {error!r}")


def test_scanning_again_changes_nothing(scanned, folder):
    repository, errors = scanned
    before = repository.find_many()
    again = LibraryServices(folder, repository).populate_database()
    assert [path for path, _ in again] == [path for path, _ in errors]
    assert repository.find_many() == before


@pytest.mark.parametrize("field", ["title", "artist", "genre"])
def test_songs_are_found_by_their_tags(scanned, field):
    repository, _ = scanned
    missed = []
    for song in sample(repository.find_many()):
        for text in song.get_tag(field.upper()) or []:
            for value in str(text).split("\0"):
                quoted = '"' + value.replace('"', '\\"') + '"'
                found = repository.search_songs(f"{field}:{quoted}")
                if song not in found:
                    missed.append((song.path, value))
    assert missed == []


def test_songs_are_found_by_their_path(scanned):
    repository, _ = scanned
    for song in sample(repository.find_many()):
        quoted = '"' + song.path.replace('"', '\\"') + '"'
        assert repository.search_songs(f"path:{quoted}") == [song]
