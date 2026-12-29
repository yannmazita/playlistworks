# tests.library.test_music_library
import sqlite3
import time

import pytest
from PySide6.QtCore import QItemSelectionModel

from src.common.database import initialize_database
from src.features.library.models import MusicLibrary
from src.features.library.repository import SongsRepository
from src.features.library.schemas import AppData, FileProperties, Playlist, Song
from src.features.playlists.repository import (
    PlaylistSongRepository,
    PlaylistsRepository,
)


@pytest.fixture
def playlists():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    initialize_database(connection)
    yield PlaylistsRepository(connection)
    connection.close()


@pytest.fixture
def library(playlists):
    songs = SongsRepository(playlists.conn)
    for title in ("one", "two"):
        songs.insert(
            Song(
                path=f"/music/{title}",
                tags={"TITLE": [title]},
                fileprops=FileProperties(
                    size=1, bitrate=1, sample_rate=1, channels=2, length=1, mtime=1
                ),
                app_data=AppData(added_date=1),
            )
        )
    return MusicLibrary(
        songs, playlists, PlaylistSongRepository(playlists.conn, playlists, songs)
    )


def titles(model) -> list[str]:
    return [song.get_tag_display("TITLE") for song in model._songs]


def test_invalid_search_keeps_the_results(library):
    library.searchSongs("title:one", -1)
    library.searchSongs("title:one and", -1)
    assert titles(library.get_song_model()) == ["one"]
    assert library.get_search_error()

    library.searchSongs("", -1)
    assert titles(library.get_song_model()) == ["one", "two"]
    assert library.get_search_error() == ""


def test_dynamic_playlist_with_an_invalid_query_is_empty(library, playlists):
    good = playlists.insert(Playlist(name="", query="title:one", is_dynamic=True))
    bad = playlists.insert(Playlist(name="", query="(title:one", is_dynamic=True))
    shown = library.get_current_playlist_songs()

    library.setCurrentPlaylist(good)
    assert titles(shown) == ["one"]
    library.setCurrentPlaylist(bad)
    assert titles(shown) == []
    assert library.get_search_error()

    # Clearing the search shows the playlist again, which is still not valid
    library.searchSongs("", bad)
    assert library.get_search_error()
    library.setCurrentPlaylist(good)
    assert library.get_search_error() == ""


def test_search_inside_a_playlist(library, playlists):
    playlist = playlists.insert(Playlist(name="", query="title:o", is_dynamic=True))
    shown = library.get_current_playlist_songs()

    library.setCurrentPlaylist(playlist)
    library.searchSongs("title:two", playlist)
    assert titles(shown) == ["two"]
    library.searchSongs("title:two (", playlist)
    assert titles(shown) == ["two"]
    assert library.get_search_error()


def test_invalid_playlist_queries_are_not_saved(library, playlists):
    library.createPlaylist("bad", "title:one or", True)
    assert playlists.count() == 0

    library.createPlaylist("good", "title:one", True)
    playlist = playlists.find_many()[0]
    library.updatePlaylist(playlist.id, "bad", "(", True)
    assert playlists.find_by_id(playlist.id) == playlist


def select(library, playlist_id):
    library.set_playlist_mode(True)
    library.get_playlist_selection_model().setCurrentIndex(
        library.get_playlist_model().index_of(playlist_id),
        QItemSelectionModel.ClearAndSelect,
    )
    library.setCurrentPlaylist(playlist_id)


def selected(library) -> str | None:
    index = library.get_playlist_selection_model().currentIndex()
    model = library.get_playlist_model()
    return model.data(index, model.NameRole)


def test_changing_playlists_keeps_the_selected_one(library, playlists):
    library.createPlaylist("first", "title:one", True)
    library.createPlaylist("second", "title:two", True)
    first, second = (playlist.id for playlist in playlists.find_many())

    select(library, second)
    library.createPlaylist("third", "title:o", True)
    assert selected(library) == "second"
    library.updatePlaylist(second, "renamed", "title:two", True)
    assert selected(library) == "renamed"
    library.deletePlaylist(first)
    assert selected(library) == "renamed"
    assert library.get_playlist_mode()


def test_deleting_the_selected_playlist_shows_the_library(library, playlists):
    library.createPlaylist("first", "title:one", True)
    library.createPlaylist("second", "title:two", True)
    first = playlists.find_many()[0].id

    select(library, first)
    library.deletePlaylist(first)
    assert selected(library) is None
    assert not library.get_playlist_mode()
    assert library.get_current_song_model() is library.get_song_model()


def test_playing_a_song_updates_play_count_and_last_played(library):
    repository = library._song_repository
    song = repository.find_one({"path": "/music/one"})

    library.incrementPlayCountForPath("/music/one")
    updated = repository.find_by_id(song.id)
    assert updated.app_data.play_count == 1
    assert updated.app_data.last_played is not None
    assert abs(updated.app_data.last_played - time.time()) < 60

    library.incrementPlayCountForPath("/music/one")
    updated = repository.find_by_id(song.id)
    assert updated.app_data.play_count == 2

    found = repository.search_songs("play_count:>0")
    assert [item.get_tag_display("TITLE") for item in found] == ["one"]
