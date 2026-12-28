# tests.library.test_song_sorting
import pytest
from PySide6.QtCore import QItemSelectionModel, Qt

from src.features.library.models import SongModel
from src.features.library.schemas import AppData, FileProperties, Song


def make_song(id: int, length: float = 1.0, **tags) -> Song:
    return Song(
        id=id,
        path=f"/music/{id}",
        tags=tags,
        fileprops=FileProperties(
            size=1, bitrate=1, sample_rate=1, channels=2, length=length, mtime=1
        ),
        app_data=AppData(added_date=1),
    )


def ids(model: SongModel) -> list[int | None]:
    return [song.id for song in model._songs]


def view_column(model: SongModel, column_id: int) -> int:
    return model.get_visible_columns().index(column_id)


@pytest.fixture
def model():
    return SongModel(None)  # type: ignore


def test_default_order_is_album_disc_track(model):
    model.setSongs(
        [
            make_song(1, ALBUM=["b"], TRACK_NUM=["10/12"]),
            make_song(2, ALBUM=["B"], TRACK_NUM=["9"]),
            make_song(3, ALBUM=["B"], DISC_NUM=["2"], TRACK_NUM=["1"]),
            make_song(4, ALBUM=["a"], TRACK_NUM=["1"]),
        ]
    )
    # A missing disc number sorts after disc 2
    assert ids(model) == [4, 3, 2, 1]


def test_mp4_numbers_and_year(model):
    """MP4 uses other tag names and stores numbers as [number, total]."""
    model.setSongs(
        [
            make_song(1, ALBUM=["A"], TRACK_NUMBER=[[10, 12]], YEAR=["1999"]),
            make_song(2, ALBUM=["A"], TRACK_NUMBER=[[2, 12]], YEAR=["2001"]),
        ]
    )
    assert ids(model) == [2, 1]
    track = view_column(model, SongModel.NUMTRACK_COLUMN)
    date = view_column(model, SongModel.RELEASE_TIME_COLUMN)
    assert model.data(model.index(0, track)) == "2"
    assert model.data(model.index(0, date)) == "2001"
    model.toggleSort(date)
    assert ids(model) == [1, 2]


def test_toggle_reverses_and_keeps_missing_values_last(model):
    model.setSongs([make_song(1, TITLE=["b"]), make_song(2), make_song(3, TITLE=["A"])])
    title = view_column(model, SongModel.TITLE_COLUMN)
    model.toggleSort(title)
    assert ids(model) == [3, 1, 2]
    model.toggleSort(title)
    assert ids(model) == [1, 3, 2]
    model.toggleSort(title)
    assert ids(model) == [3, 1, 2]


def test_numeric_columns_sort_by_value(model):
    model.setSongs(
        [make_song(1, length=600), make_song(2, length=61), make_song(3, length=125)]
    )
    model.toggleSort(view_column(model, SongModel.LENGTH_COLUMN))
    assert ids(model) == [2, 3, 1]


def test_sort_survives_reload_and_column_change(model):
    songs = [make_song(1, TITLE=["a"]), make_song(2, TITLE=["b"])]
    model.setSongs(songs)
    model.sort(view_column(model, SongModel.TITLE_COLUMN), Qt.DescendingOrder)
    model.set_visible_columns([SongModel.ARTIST_COLUMN, SongModel.TITLE_COLUMN])
    model.setSongs(songs)
    assert ids(model) == [2, 1]
    assert model.get_sort_column() == SongModel.TITLE_COLUMN


def test_current_song_follows_sort(model):
    model.setSongs([make_song(1, TITLE=["b"]), make_song(2, TITLE=["a"])])
    selection = QItemSelectionModel(model)
    selection.setCurrentIndex(model.index(0, 0), QItemSelectionModel.ClearAndSelect)
    path = model.data(selection.currentIndex(), SongModel.PathRole)
    model.toggleSort(view_column(model, SongModel.TITLE_COLUMN))
    assert selection.currentIndex().row() == 1
    assert model.data(selection.currentIndex(), SongModel.PathRole) == path


def test_out_of_range_column_is_ignored(model):
    model.setSongs([make_song(1), make_song(2)])
    model.toggleSort(99)
    assert ids(model) == [1, 2]
    assert model.get_sort_column() == SongModel.NO_SORT_COLUMN
