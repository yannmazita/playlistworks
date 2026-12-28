# src.features.library.fields
"""Song fields that can be searched, and the tag names they are stored under."""

from dataclasses import dataclass
from enum import Enum, auto

# Tags whose name depends on the file format; ID3 names first, then MP4 ones
TRACK_TAGS = ("TRACK_NUM", "TRACK_NUMBER")
DISC_TAGS = ("DISC_NUM", "DISC_NUMBER")
DATE_TAGS = ("RELEASE_TIME", "YEAR")


class FieldKind(Enum):
    TEXT = auto()
    NUMBER = auto()
    UNKNOWN = auto()  # Tag without a declared kind


@dataclass(frozen=True)
class SearchField:
    """Where a field is stored: under one or more tags, or in a SQL expression."""

    kind: FieldKind
    tags: tuple[str, ...] = ()
    expression: str = ""


def _text(*tags: str) -> SearchField:
    return SearchField(FieldKind.TEXT, tags=tags)


def _number(*tags: str) -> SearchField:
    return SearchField(FieldKind.NUMBER, tags=tags)


def _json_number(column: str, key: str) -> SearchField:
    return SearchField(
        FieldKind.NUMBER, expression=f"json_extract(songs.{column}, '$.{key}')"
    )


_date = _number(*DATE_TAGS)
_track = _number(*TRACK_TAGS)
_disc = _number(*DISC_TAGS)
_album_artist = _text("ALBUM_ARTIST")

SEARCH_FIELDS: dict[str, SearchField] = {
    "title": _text("TITLE"),
    "artist": _text("ARTIST"),
    "album": _text("ALBUM"),
    "genre": _text("GENRE"),
    "albumartist": _album_artist,
    "album_artist": _album_artist,
    "date": _date,
    "year": _date,
    "release_time": _date,
    "track": _track,
    "track_num": _track,
    "track_number": _track,
    "disc": _disc,
    "disc_num": _disc,
    "disc_number": _disc,
    "bpm": _number("BPM"),
    "path": SearchField(FieldKind.TEXT, expression="songs.path"),
    "play_count": _json_number("app_data", "play_count"),
    "skip_count": _json_number("app_data", "skip_count"),
    "last_played": _json_number("app_data", "last_played"),
    "added_date": _json_number("app_data", "added_date"),
    "rating": _json_number("app_data", "rating"),
    "length": _json_number("fileprops", "length"),
    "bitrate": _json_number("fileprops", "bitrate"),
    "sample_rate": _json_number("fileprops", "sample_rate"),
    "channels": _json_number("fileprops", "channels"),
    "size": _json_number("fileprops", "size"),
}

# Fields searched by a word without a field name
PLAIN_SEARCH = _text("TITLE", "ARTIST", "ALBUM", "GENRE", "ALBUM_ARTIST")


def get_search_field(name: str) -> SearchField:
    """Find a field by name, ignoring case. Any other name is taken as a tag name."""
    field = SEARCH_FIELDS.get(name.lower())
    return field or SearchField(FieldKind.UNKNOWN, tags=(name.upper(),))
