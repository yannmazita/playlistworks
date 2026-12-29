# src.features.library.models
import logging
import math
from typing import Any
from PySide6.QtCore import (
    QAbstractTableModel,
    QItemSelectionModel,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    Qt,
    Signal,
    Property,
    Slot,
)

from src.features.library.fields import DATE_TAGS, DISC_TAGS, TRACK_TAGS
from src.features.library.repository import Song, SongsRepository
from src.features.library.schemas import Playlist, PlaylistSong
from src.features.library.services.query import QueryError, compile_query
from src.features.playlists.repository import (
    PlaylistSongRepository,
    PlaylistsRepository,
)

logger = logging.getLogger(__name__)


class SongModel(QAbstractTableModel):
    TitleRole = Qt.UserRole + 1  # type: ignore
    ArtistRole = Qt.UserRole + 2  # type: ignore
    AlbumRole = Qt.UserRole + 3  # type: ignore
    PathRole = Qt.UserRole + 4  # type: ignore
    SongIdRole = Qt.UserRole + 5  # type: ignore
    TrackNumRole = Qt.UserRole + 6  # type: ignore
    DiscNumRole = Qt.UserRole + 7  # type: ignore
    GenreRole = Qt.UserRole + 8  # type: ignore
    DescriptionRole = Qt.UserRole + 9  # type: ignore
    AlbumArtistRole = Qt.UserRole + 10  # type: ignore
    ComposerRole = Qt.UserRole + 11  # type: ignore
    ReleaseTimeRole = Qt.UserRole + 12  # type: ignore
    BpmRole = Qt.UserRole + 13  # type: ignore
    CommentRole = Qt.UserRole + 14  # type: ignore
    CompilationRole = Qt.UserRole + 15  # type: ignore
    LengthRole = Qt.UserRole + 16  # type: ignore
    BitrateRole = Qt.UserRole + 17  # type: ignore
    SortRole = Qt.UserRole + 100  # type: ignore

    NUMTRACK_COLUMN = 0
    TITLE_COLUMN = 1
    ARTIST_COLUMN = 2
    ALBUM_COLUMN = 3
    GENRE_COLUMN = 4
    DESCRIPTION_COLUMN = 5
    ALBUM_ARTIST_COLUMN = 6
    COMPOSER_COLUMN = 7
    RELEASE_TIME_COLUMN = 8
    DISC_NUM_COLUMN = 9
    BPM_COLUMN = 10
    COMMENT_COLUMN = 11
    COMPILATION_COLUMN = 12
    LENGTH_COLUMN = 13
    BITRATE_COLUMN = 14
    PATH_COLUMN = 15

    NO_SORT_COLUMN = -1

    visibleColumnsChanged = Signal()
    sortChanged = Signal()

    def __init__(self, repository: SongsRepository):
        super().__init__()
        self._repository = repository
        self._songs: list[Song] = []
        self._sort_column = self.NO_SORT_COLUMN  # Album order until a header is clicked
        self._sort_descending = False
        # Default visible columns
        self._visible_columns = [
            self.NUMTRACK_COLUMN,
            self.LENGTH_COLUMN,
            self.TITLE_COLUMN,
            self.ARTIST_COLUMN,
            self.ALBUM_COLUMN,
            self.GENRE_COLUMN,
            self.RELEASE_TIME_COLUMN,
            self.DESCRIPTION_COLUMN,
            self.BITRATE_COLUMN,
        ]
        self._column_headers = {
            self.NUMTRACK_COLUMN: "#",
            self.TITLE_COLUMN: "Title",
            self.ARTIST_COLUMN: "Artist",
            self.ALBUM_COLUMN: "Album",
            self.GENRE_COLUMN: "Genre",
            self.DESCRIPTION_COLUMN: "Description",
            self.ALBUM_ARTIST_COLUMN: "Album Artist",
            self.COMPOSER_COLUMN: "Composer",
            self.RELEASE_TIME_COLUMN: "Date",
            self.DISC_NUM_COLUMN: "Disc",
            self.BPM_COLUMN: "BPM",
            self.COMMENT_COLUMN: "Comment",
            self.COMPILATION_COLUMN: "Compilation",
            self.LENGTH_COLUMN: "Length",
            self.BITRATE_COLUMN: "Bitrate",
            self.PATH_COLUMN: "Path",
        }
        # Tag names to look up for each column
        self._column_tags = {
            self.NUMTRACK_COLUMN: TRACK_TAGS,
            self.TITLE_COLUMN: ("TITLE",),
            self.ARTIST_COLUMN: ("ARTIST",),
            self.ALBUM_COLUMN: ("ALBUM",),
            self.GENRE_COLUMN: ("GENRE",),
            self.DESCRIPTION_COLUMN: ("DESCRIPTION",),
            self.ALBUM_ARTIST_COLUMN: ("ALBUM_ARTIST",),
            self.COMPOSER_COLUMN: ("COMPOSER",),
            self.RELEASE_TIME_COLUMN: DATE_TAGS,
            self.DISC_NUM_COLUMN: DISC_TAGS,
            self.BPM_COLUMN: ("BPM",),
            self.COMMENT_COLUMN: ("COMMENT",),
            self.COMPILATION_COLUMN: ("COMPILATION",),
        }
        self._column_widths = {
            self.NUMTRACK_COLUMN: 35,
            self.TITLE_COLUMN: 450,
            self.ARTIST_COLUMN: 380,
            self.ALBUM_COLUMN: 380,
            self.GENRE_COLUMN: 650,
            self.DESCRIPTION_COLUMN: 400,
            self.ALBUM_ARTIST_COLUMN: 380,
            self.COMPOSER_COLUMN: 150,
            self.RELEASE_TIME_COLUMN: 50,
            self.DISC_NUM_COLUMN: 50,
            self.BPM_COLUMN: 60,
            self.COMMENT_COLUMN: 400,
            self.COMPILATION_COLUMN: 60,
            self.LENGTH_COLUMN: 45,
            self.BITRATE_COLUMN: 80,
            self.PATH_COLUMN: 400,
        }

    def get_path_role(self):
        return SongModel.PathRole

    pathRole = Property(int, fget=get_path_role)  # type: ignore

    def get_song_id_role(self):
        return SongModel.SongIdRole

    songIdRole = Property(int, fget=get_song_id_role)  # type: ignore

    def get_title_role(self):
        return SongModel.TitleRole

    titleRole = Property(int, fget=get_title_role)  # type: ignore

    def get_artist_role(self):
        return SongModel.ArtistRole

    artistRole = Property(int, fget=get_artist_role)  # type: ignore

    def get_album_role(self):
        return SongModel.AlbumRole

    albumRole = Property(int, fget=get_album_role)  # type: ignore

    # --- Role Properties (New) ---
    def get_track_num_role(self):
        return SongModel.TrackNumRole

    trackNumRole = Property(int, fget=get_track_num_role)  # type: ignore

    def get_disc_num_role(self):
        return SongModel.DiscNumRole

    discNumRole = Property(int, fget=get_disc_num_role)  # type: ignore

    def get_genre_role(self):
        return SongModel.GenreRole

    genreRole = Property(int, fget=get_genre_role)  # type: ignore

    def get_description_role(self):
        return SongModel.DescriptionRole

    descriptionRole = Property(int, fget=get_description_role)  # type: ignore

    def get_album_artist_role(self):
        return SongModel.AlbumArtistRole

    albumArtistRole = Property(int, fget=get_album_artist_role)  # type: ignore

    def get_composer_role(self):
        return SongModel.ComposerRole

    composerRole = Property(int, fget=get_composer_role)  # type: ignore

    def get_release_time_role(self):
        return SongModel.ReleaseTimeRole

    releaseTimeRole = Property(int, fget=get_release_time_role)  # type: ignore

    def get_bpm_role(self):
        return SongModel.BpmRole

    bpmRole = Property(int, fget=get_bpm_role)  # type: ignore

    def get_comment_role(self):
        return SongModel.CommentRole

    commentRole = Property(int, fget=get_comment_role)  # type: ignore

    def get_compilation_role(self):
        return SongModel.CompilationRole

    compilationRole = Property(int, fget=get_compilation_role)  # type: ignore

    def get_length_role(self):
        return SongModel.LengthRole

    lengthRole = Property(int, fget=get_length_role)  # type: ignore

    def get_bitrate_role(self):
        return SongModel.BitrateRole

    bitrateRole = Property(int, fget=get_bitrate_role)  # type: ignore

    def get_sort_role(self):
        return SongModel.SortRole

    sortRole = Property(int, fget=get_sort_role)  # type: ignore

    def get_visible_columns(self) -> list[int]:
        return self._visible_columns

    def set_visible_columns(self, columns: list[int]):
        """
        Sets the list of visible columns based on their absolute IDs.
        The order in the input list determines the display order.
        """
        logger.info(
            f"set_visible_columns received raw input: {columns} (type: {type(columns)})"
        )

        try:
            int_columns = [int(c) for c in columns]
            logger.info(f"Successfully converted input to int list: {int_columns}")
        except (ValueError, TypeError) as e:
            logger.warning(
                f"Invalid data type or value received for visible columns. Input: {columns}. Error: {e}"
            )
            return  # Abort if conversion fails

        # Filter out any invalid column IDs that might have been sent
        valid_columns = [col for col in int_columns if col in self._column_headers]
        if len(valid_columns) != len(int_columns):
            logger.warning(
                f"Filtered out invalid column IDs. Original: {int_columns}, Valid: {valid_columns}"
            )

        # Only reset the model if the final list of valid columns has actually changed
        if valid_columns != self._visible_columns:
            logger.info(
                f"Visible columns changing from {self._visible_columns} to {valid_columns}"
            )
            self.beginResetModel()
            self._visible_columns = valid_columns
            self.endResetModel()
            self.visibleColumnsChanged.emit()
            logger.info("Model reset and visibleColumnsChanged emitted.")
        else:
            logger.info(
                f"No change detected in visible columns. Current: {self._visible_columns}, Received valid: {valid_columns}"
            )

    visibleColumns = Property(
        "QVariantList",
        fget=get_visible_columns,  # type: ignore
        fset=set_visible_columns,
        notify=visibleColumnsChanged,
    )

    def get_available_columns_with_ids(self):
        columns = []
        sorted_ids = sorted(self._column_headers.keys())
        for column_id in sorted_ids:
            column_name = self._column_headers[column_id]
            columns.append({"id": column_id, "name": column_name})
        return columns

    availableColumns = Property(
        "QVariantList",
        fget=get_available_columns_with_ids,  # type: ignore
        fset=None,
        constant=True,
    )

    def get_column_widths(self) -> dict[str, int]:
        return {str(k): v for k, v in self._column_widths.items()}

    columnWidths = Property(
        "QVariantMap",
        fget=get_column_widths,  # type: ignore
        constant=True,  # Todo: ability to change defaults, loading settings
    )

    @Slot(str, result=bool)  # type: ignore
    def isColumnVisible(self, column_name: str) -> bool:
        column_id = next(
            (
                key
                for key, value in self._column_headers.items()
                if value == column_name
            ),
            None,
        )
        return column_id is not None and column_id in self._visible_columns

    def rowCount(
        self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()
    ) -> int:
        return len(self._songs)

    def columnCount(
        self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()
    ) -> int:
        return len(self._visible_columns)

    def _format_length(self, seconds: float) -> str:
        """Helper to format seconds to MM:SS"""
        if seconds is None or not isinstance(seconds, (int, float)) or seconds < 0:
            return ""
        try:
            secs = int(seconds)
            mins, secs = divmod(secs, 60)
            return f"{mins:01d}:{secs:02d}"
        except Exception:
            logger.warning(f"Could not format length: {seconds}", exc_info=True)
            return ""

    def _get_tag_text(self, song: Song, column_id: int) -> str:
        """Return a column's tag as text, whichever name the file format stores it under."""
        for name in self._column_tags[column_id]:
            values = song.get_tag(name)
            if values:
                # MP4 stores track and disc numbers as (number, total)
                return ", ".join(
                    "/".join(map(str, v)) if isinstance(v, (list, tuple)) else str(v)
                    for v in values
                )
        return ""

    def _parse_track_disc_num(self, value_str: str) -> str:
        """Helper to parse 'X/Y' and return 'X'"""
        return value_str.split("/")[0].strip()

    def _parse_num_from_tag(self, value_str: str) -> int | None:
        """Helper to parse 'X' or 'X/Y' and return integer X, or None."""
        try:
            return int(self._parse_track_disc_num(value_str))
        except ValueError:
            return None

    def _get_sort_key_album(self, song: Song) -> str:
        return self._get_tag_text(song, self.ALBUM_COLUMN)

    def _get_sort_key_discnum(self, song: Song) -> int:
        # Return large number for None/invalid to sort them last
        number = self._parse_num_from_tag(
            self._get_tag_text(song, self.DISC_NUM_COLUMN)
        )
        return 9999 if number is None else number

    def _get_sort_key_tracknum(self, song: Song) -> int:
        # Return large number for None/invalid to sort them last
        number = self._parse_num_from_tag(
            self._get_tag_text(song, self.NUMTRACK_COLUMN)
        )
        return 9999 if number is None else number

    def _get_column_sort_key(self, song: Song, column_id: int) -> Any | None:
        """Return a value comparable within the column, or None if the song has none."""
        if column_id == self.LENGTH_COLUMN:
            return song.fileprops.length or None
        if column_id == self.BITRATE_COLUMN:
            return song.fileprops.bitrate or None
        if column_id == self.PATH_COLUMN:
            return song.path.casefold()

        text = self._get_tag_text(song, column_id)
        if column_id in (self.NUMTRACK_COLUMN, self.DISC_NUM_COLUMN):
            return self._parse_num_from_tag(text)
        if column_id == self.BPM_COLUMN:
            try:
                bpm = float(text)
            except ValueError:
                return None
            return bpm if math.isfinite(bpm) else None
        # Todo: more sophisticated date sorting handling multiple formats
        return text.casefold() or None

    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role=Qt.DisplayRole,  # type: ignore
    ) -> Any | None:
        if not index.isValid() or index.row() >= len(self._songs):
            return None

        try:
            column_id = self._visible_columns[index.column()]
            song = self._songs[index.row()]
            tag_val: str | None = None  # To store intermediate tag lookups

            if role == Qt.DisplayRole:  # type: ignore
                if not (0 <= index.column() < len(self._visible_columns)):
                    logger.warning(
                        f"Invalid column index {index.column()} for visible columns"
                    )
                    return None

                if column_id == self.NUMTRACK_COLUMN:
                    tag_val = self._get_tag_text(song, self.NUMTRACK_COLUMN)
                    return self._parse_track_disc_num(tag_val)
                elif column_id == self.TITLE_COLUMN:
                    return song.get_tag_display("TITLE")
                elif column_id == self.ARTIST_COLUMN:
                    return song.get_tag_display("ARTIST")
                elif column_id == self.ALBUM_COLUMN:
                    return song.get_tag_display("ALBUM")
                elif column_id == self.GENRE_COLUMN:
                    return song.get_tag_display("GENRE")
                elif column_id == self.DESCRIPTION_COLUMN:
                    return song.get_tag_display("DESCRIPTION")
                elif column_id == self.ALBUM_ARTIST_COLUMN:
                    return song.get_tag_display("ALBUM_ARTIST")
                elif column_id == self.COMPOSER_COLUMN:
                    return song.get_tag_display("COMPOSER")
                elif column_id == self.RELEASE_TIME_COLUMN:
                    return self._get_tag_text(song, self.RELEASE_TIME_COLUMN)
                elif column_id == self.DISC_NUM_COLUMN:
                    tag_val = self._get_tag_text(song, self.DISC_NUM_COLUMN)
                    return self._parse_track_disc_num(tag_val)
                elif column_id == self.BPM_COLUMN:
                    return song.get_tag_display("BPM")
                elif column_id == self.COMMENT_COLUMN:
                    return song.get_tag_display("COMMENT")
                elif column_id == self.COMPILATION_COLUMN:
                    return song.get_tag_display("COMPILATION")
                elif column_id == self.LENGTH_COLUMN:
                    return self._format_length(song.fileprops.length)
                elif column_id == self.BITRATE_COLUMN:
                    br = song.fileprops.bitrate
                    return f"{br} kbps" if br else ""
                elif column_id == self.PATH_COLUMN:
                    return song.path
                else:
                    # Should not happen
                    logger.warning(f"Unhandled visible column ID: {column_id}")
                    return None

            elif role == self.SortRole:
                return self._get_column_sort_key(song, column_id)

            elif role == self.TitleRole:
                return song.get_tag_display("TITLE")
            elif role == self.ArtistRole:
                return song.get_tag_display("ARTIST")
            elif role == self.AlbumRole:
                return song.get_tag_display("ALBUM")
            elif role == self.PathRole:
                return song.path
            elif role == self.SongIdRole:
                return str(song.id)
            elif role == self.TrackNumRole:
                tag_val = self._get_tag_text(song, self.NUMTRACK_COLUMN)
                return self._parse_track_disc_num(tag_val)
            elif role == self.DiscNumRole:
                tag_val = self._get_tag_text(song, self.DISC_NUM_COLUMN)
                return self._parse_track_disc_num(tag_val)
            elif role == self.GenreRole:
                return song.get_tag_display("GENRE")
            elif role == self.DescriptionRole:
                return song.get_tag_display("DESCRIPTION")
            elif role == self.AlbumArtistRole:
                return song.get_tag_display("ALBUM_ARTIST")
            elif role == self.ComposerRole:
                return song.get_tag_display("COMPOSER")
            elif role == self.ReleaseTimeRole:
                return self._get_tag_text(song, self.RELEASE_TIME_COLUMN)
            elif role == self.BpmRole:
                tag_val = song.get_tag_display("BPM")
                try:
                    return (
                        str(round(float(tag_val))) if tag_val else ""
                    )  # Return rounded string
                except ValueError:
                    return tag_val  # Return original string if not a number
            elif role == self.CommentRole:
                return song.get_tag_display("COMMENT")
            elif role == self.CompilationRole:
                tag_val = song.get_tag_display("COMPILATION")
                return "Yes" if tag_val == "1" else "No"
            elif role == self.LengthRole:
                return self._format_length(song.fileprops.length)
            elif role == self.BitrateRole:
                br = song.fileprops.bitrate
                return f"{br} kbps" if br else ""
            else:
                # Unknown role
                return None

        except IndexError:
            logger.error(f"Index out of range in data method: row {index.row()}")
            return None
        except Exception as e:
            logger.error(f"Error retrieving data for index {index}: {e}", exc_info=True)
            return None

    def headerData(self, section, orientation, role):
        # Making sure section index is valid for the *visible* columns
        if role == Qt.DisplayRole:  # type: ignore
            if orientation == Qt.Horizontal:  # type: ignore
                if 0 <= section < len(self._visible_columns):
                    column_id = self._visible_columns[section]
                    return self._column_headers.get(column_id, "")
        return None

    def roleNames(self):
        # QT expects bytes
        roles = {
            Qt.DisplayRole: b"display",  # type: ignore
            self.TitleRole: b"title",
            self.ArtistRole: b"artist",
            self.AlbumRole: b"album",
            self.PathRole: b"path",
            self.SongIdRole: b"songId",
            self.TrackNumRole: b"trackNum",
            self.DiscNumRole: b"discNum",
            self.GenreRole: b"genre",
            self.DescriptionRole: b"description",
            self.AlbumArtistRole: b"albumArtist",
            self.ComposerRole: b"composer",
            self.ReleaseTimeRole: b"releaseTime",
            self.BpmRole: b"bpm",
            self.CommentRole: b"comment",
            self.CompilationRole: b"compilation",
            self.LengthRole: b"length",
            self.BitrateRole: b"bitrate",
            self.SortRole: b"sort",
        }
        # Filter out None values if any role constants were somehow None
        return {k: v for k, v in roles.items() if k is not None}

    def get_sort_column(self) -> int:
        return self._sort_column

    sortColumn = Property(int, fget=get_sort_column, notify=sortChanged)  # type: ignore

    def get_sort_descending(self) -> bool:
        return self._sort_descending

    sortDescending = Property(bool, fget=get_sort_descending, notify=sortChanged)  # type: ignore

    def _sorted_songs(self, songs: list[Song]) -> list[Song]:
        """Return songs in the active order, album order breaking ties.

        Songs without a value for the sorted column come last in both directions.
        """
        ordered = sorted(
            songs,
            key=lambda s: (
                self._get_sort_key_album(s).casefold(),
                self._get_sort_key_discnum(s),
                self._get_sort_key_tracknum(s),
            ),
        )
        if self._sort_column == self.NO_SORT_COLUMN:
            return ordered

        keyed = [(self._get_column_sort_key(s, self._sort_column), s) for s in ordered]
        present = [pair for pair in keyed if pair[0] is not None]
        missing = [song for key, song in keyed if key is None]
        present.sort(key=lambda pair: pair[0], reverse=self._sort_descending)  # type: ignore
        return [song for _, song in present] + missing

    def sort(self, column: int, order=Qt.AscendingOrder):  # type: ignore
        """Sort by a visible column, keeping the current song selected."""
        if not 0 <= column < len(self._visible_columns):
            return

        self.layoutAboutToBeChanged.emit()
        old_indexes = self.persistentIndexList()
        old_songs = [self._songs[index.row()] for index in old_indexes]

        self._sort_column = self._visible_columns[column]
        self._sort_descending = order == Qt.DescendingOrder  # type: ignore
        self._songs = self._sorted_songs(self._songs)

        rows = {id(song): row for row, song in enumerate(self._songs)}
        self.changePersistentIndexList(
            old_indexes,
            [
                self.index(rows[id(song)], index.column())
                for index, song in zip(old_indexes, old_songs)
            ],
        )
        self.layoutChanged.emit()
        self.sortChanged.emit()

    @Slot(int)  # type: ignore
    def toggleSort(self, column: int):
        """Sort by a visible column, reversing the order if it is already sorted."""
        if not 0 <= column < len(self._visible_columns):
            return
        reverse = (
            self._visible_columns[column] == self._sort_column
            and not self._sort_descending
        )
        self.sort(column, Qt.DescendingOrder if reverse else Qt.AscendingOrder)  # type: ignore

    def setSongs(self, songs: list[Song]):
        self.beginResetModel()
        self._songs = self._sorted_songs(songs)
        self.endResetModel()


class PlaylistModel(QAbstractTableModel):
    NameRole = Qt.UserRole + 1  # type: ignore
    IdRole = Qt.UserRole + 2  # type: ignore
    IsDynamicRole = Qt.UserRole + 3  # type: ignore
    QueryRole = Qt.UserRole + 4  # type: ignore

    def __init__(self, playlists_repository: PlaylistsRepository):
        super().__init__()
        self._playlists_repository = playlists_repository
        self._playlists: list[Playlist] = []

    def get_name_role(self):
        return PlaylistModel.NameRole

    nameRole = Property(
        int,
        fget=get_name_role,  # type: ignore
    )

    def get_id_role(self):
        return PlaylistModel.IdRole

    idRole = Property(
        int,
        fget=get_id_role,  # type: ignore
        constant=True,
    )

    def get_is_dynamic_role(self):
        return PlaylistModel.IsDynamicRole

    isDynamicRole = Property(
        int,
        fget=get_is_dynamic_role,  # type: ignore
    )

    def get_query_role(self):
        return PlaylistModel.QueryRole

    queryRole = Property(
        int,
        fget=get_query_role,  # type: ignore
    )

    def rowCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()):
        return len(self._playlists)

    def columnCount(
        self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()
    ) -> int:
        return 1

    def data(
        self,
        index: QModelIndex | QPersistentModelIndex,
        role=Qt.DisplayRole,  # type: ignore
    ) -> Any:
        if not index.isValid() or index.row() >= len(self._playlists):
            return None

        playlist = self._playlists[index.row()]

        if role == self.NameRole:
            return playlist.name
        elif role == self.IdRole:
            return playlist.id
        elif role == self.IsDynamicRole:
            return playlist.is_dynamic
        elif role == self.QueryRole:
            return playlist.query

        return None

    def roleNames(self):
        return {
            self.NameRole: b"name",
            self.IdRole: b"playlistId",
            self.IsDynamicRole: b"isDynamic",
            self.QueryRole: b"query",
        }

    def setPlaylists(self, playlists):
        self.beginResetModel()
        self._playlists = playlists
        self.endResetModel()

    def index_of(self, playlist_id: int) -> QModelIndex:
        """Index of a playlist, not valid if it is not in the model."""
        for row, playlist in enumerate(self._playlists):
            if playlist.id == playlist_id:
                return self.index(row, 0)
        return QModelIndex()


class MusicLibrary(QObject):
    songsChanged = Signal()
    playlistsChanged = Signal()
    currentPlaylistSongsChanged = Signal()
    songModelChanged = Signal()
    playlistModeChanged = Signal()
    searchErrorChanged = Signal()

    songSelectionModelChanged = Signal()
    playlistSelectionModelChanged = Signal()

    def __init__(
        self,
        songs_repository: SongsRepository,
        playlists_repository: PlaylistsRepository,
        playlist_song_repository: PlaylistSongRepository,
    ):
        super().__init__()
        self._song_repository = songs_repository
        self._playlists_repository = playlists_repository
        self._playlist_song_repository = playlist_song_repository

        # Initialize models
        self._playlist_model = PlaylistModel(playlists_repository)
        self._song_model = SongModel(songs_repository)
        self._current_playlist_songs = SongModel(songs_repository)
        self._current_song_model = self._song_model

        self._song_selection_model = QItemSelectionModel(self._song_model)
        self._playlist_selection_model = QItemSelectionModel(self._playlist_model)
        self._current_playlist_songs_selection_model = QItemSelectionModel(
            self._current_playlist_songs
        )
        self._current_selection_model = self._song_selection_model

        self._playlist_mode = False
        self._search_error = ""

        self.loadAllSongs()
        self.loadAllPlaylists()

    def get_playlist_model(self):
        return self._playlist_model

    playlistModel = Property(
        QObject,
        fget=get_playlist_model,  # type: ignore
        fset=None,
        notify=playlistsChanged,
    )

    def get_song_model(self):
        return self._song_model

    songModel = Property(
        QObject,
        fget=get_song_model,  # type: ignore
        fset=None,
        notify=songsChanged,
    )

    def get_current_playlist_songs(self):
        return self._current_playlist_songs

    currentPlaylistSongs = Property(
        QObject,
        fget=get_current_playlist_songs,  # type: ignore
        fset=None,
        notify=currentPlaylistSongsChanged,
    )

    def get_current_song_model(self):
        return self._current_song_model

    currentSongModel = Property(
        QObject,
        fget=get_current_song_model,  # type: ignore
        fset=None,
        notify=songModelChanged,
    )

    def get_song_selection_model(self):
        return self._song_selection_model

    songSelectionModel = Property(
        QObject,
        fget=get_song_selection_model,  # type: ignore
        notify=songSelectionModelChanged,
    )

    def get_playlist_selection_model(self):
        return self._playlist_selection_model

    playlistSelectionModel = Property(
        QObject,  # type: ignore
        fget=get_playlist_selection_model,  # type: ignore
        notify=playlistSelectionModelChanged,
    )

    def get_current_playlist_songs_selection_model(self):
        return self._current_playlist_songs_selection_model

    currentPlaylistSongsSelectionModel = Property(
        QObject,  # type: ignore
        fget=get_current_playlist_songs_selection_model,  # type: ignore
        notify=songSelectionModelChanged,
    )

    def get_current_selection_model(self):
        return self._current_selection_model

    currentSelectionModel = Property(
        QObject,  # type: ignore
        fget=get_current_selection_model,  # type: ignore
        notify=songSelectionModelChanged,
    )

    def get_playlist_mode(self):
        return self._playlist_mode

    def set_playlist_mode(self, boolean: bool):
        self._playlist_mode = boolean
        if boolean:
            self._current_song_model = self._current_playlist_songs
            self._current_selection_model = self._current_playlist_songs_selection_model
            self.songModelChanged.emit()
            self.songSelectionModelChanged.emit()
        else:
            self._current_song_model = self._song_model
            self._current_selection_model = self._song_selection_model
            self.songModelChanged.emit()
            self.songSelectionModelChanged.emit()

    playlistMode = Property(
        bool,
        fget=get_playlist_mode,  # type: ignore
        fset=set_playlist_mode,
        notify=playlistModeChanged,
    )

    def get_search_error(self):
        return self._search_error

    def _set_search_error(self, message: str):
        if message != self._search_error:
            self._search_error = message
            self.searchErrorChanged.emit()

    # Why the last search or dynamic playlist query failed, empty if it did not
    searchError = Property(
        str,
        fget=get_search_error,  # type: ignore
        fset=None,
        notify=searchErrorChanged,
    )

    def loadAllSongs(self):
        songs = self._song_repository.find_many()
        self._song_model.setSongs(songs)
        self.songsChanged.emit()

    def loadAllPlaylists(self):
        # Resetting the model drops the selection
        selected_id = self._selected_playlist_id()
        playlists = self._playlists_repository.find_many()
        self._playlist_model.setPlaylists(playlists)
        if selected_id is not None:
            self._playlist_selection_model.setCurrentIndex(
                self._playlist_model.index_of(selected_id),
                QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Current,  # type: ignore
            )
        self.playlistsChanged.emit()

    def _selected_playlist_id(self) -> int | None:
        index = self._playlist_selection_model.currentIndex()
        return self._playlist_model.data(index, PlaylistModel.IdRole)

    def loadPlaylistSongs(self, playlist_id: int):
        try:
            songs = self._playlist_song_repository.get_playlist_songs(playlist_id)
            self._set_search_error("")
        except QueryError as e:
            # Do not leave the songs of another playlist on screen
            songs = []
            self._set_search_error(f"Playlist query: {e}")
        self._current_playlist_songs.setSongs(songs)
        self.currentPlaylistSongsChanged.emit()

    @Slot(str, int)  # type: ignore
    def searchSongs(self, query: str, playlist_id: int):
        """Show the songs matching a query, or keep the current ones if it is not valid."""
        # QT doesn't allow union types so we'll be using -1 for library-wide searches
        if not query and playlist_id != -1:
            self.loadPlaylistSongs(playlist_id)
            return

        try:
            if not query:
                self.loadAllSongs()
            elif playlist_id == -1:
                songs = self._song_repository.search_songs(query)
                self._song_model.setSongs(songs)
                self.songsChanged.emit()
            else:
                songs = self._playlist_song_repository.search_songs(query, playlist_id)
                self._current_playlist_songs.setSongs(songs)
                self.currentPlaylistSongsChanged.emit()
            self._set_search_error("")
        except QueryError as e:
            self._set_search_error(str(e))

    @Slot(str, result=str)  # type: ignore
    def validateQuery(self, query: str) -> str:
        """Return what is wrong with a query, or an empty string if it is valid."""
        if query.strip():
            try:
                compile_query(query)
            except QueryError as e:
                return str(e)
        return ""

    @Slot(str, str, bool)  # type: ignore
    def createPlaylist(self, name: str, query: str = "", is_dynamic: bool = False):
        if is_dynamic and (error := self.validateQuery(query)):
            logger.warning(f"Playlist not created, invalid query: {error}")
            return None
        model = Playlist(name=name, query=query, is_dynamic=is_dynamic)
        playlist_id = self._playlists_repository.insert(model)
        self.loadAllPlaylists()
        return playlist_id

    @Slot(int, str, str, bool)  # type: ignore
    def updatePlaylist(self, playlist_id: int, name: str, query: str, is_dynamic: bool):
        if is_dynamic and (error := self.validateQuery(query)):
            logger.warning(f"Playlist not updated, invalid query: {error}")
            return
        model = Playlist(name=name, query=query, is_dynamic=is_dynamic)
        self._playlists_repository.update(playlist_id, model)
        self.loadAllPlaylists()

    @Slot(int)  # type: ignore
    def deletePlaylist(self, playlist_id: int):
        if playlist_id == self._selected_playlist_id():
            # Go back to the library
            self.set_playlist_mode(False)
            self._playlist_selection_model.clear()
        self._playlists_repository.delete(playlist_id)
        self.loadAllPlaylists()

    @Slot(int, int)  # type: ignore
    def addSongToPlaylist(
        self, playlist_id: int, song_id: int, position: int | None = None
    ):
        model = PlaylistSong(
            playlist_id=playlist_id, song_id=song_id, position=position
        )
        self._playlist_song_repository.insert(model)
        self.loadPlaylistSongs(playlist_id)

    @Slot(int, int)  # type: ignore
    def removeSongFromPlaylist(self, playlist_id: int, song_id: int):
        self._playlist_song_repository.remove_song_from_playlist(playlist_id, song_id)
        self.loadPlaylistSongs(playlist_id)

    @Slot(int)  # type: ignore
    def setCurrentPlaylist(self, playlist_id: int):
        self.loadPlaylistSongs(playlist_id)

    @Slot(int)  # type: ignore
    def incrementPlayCount(self, song_id: int):
        self._song_repository.update_song_playcount(song_id)

    def incrementPlayCountForPath(self, path: str):
        song = self._song_repository.find_one({"path": path})
        if song is not None:
            self.incrementPlayCount(song.id)

    @Slot(QModelIndex)  # type: ignore
    def clearSelection(self, index: QModelIndex):
        self._current_selection_model.clearSelection()

    @Slot(QModelIndex)  # type: ignore
    def select(self, index: QModelIndex):
        self._current_selection_model.select(index, QItemSelectionModel.Select)  # type: ignore

    @Slot(QModelIndex)  # type: ignore
    def setCurrentIndex(self, index: QModelIndex):
        self._current_selection_model.setCurrentIndex(
            index,
            # QItemSelectionModel.NoUpdate,  # type: ignore
            QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Current,  # type: ignore
        )

    def getCurrentSongPath(self):
        index = self._current_selection_model.currentIndex()
        if index.isValid():
            return self._current_song_model.data(index, Qt.UserRole + 4)  # type: ignore
        return None
