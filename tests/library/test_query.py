# tests.library.test_query
import sqlite3

import pytest

from src.common.database import initialize_database
from src.features.library.repository import SongsRepository
from src.features.library.schemas import AppData, FileProperties, Song
from src.features.library.services.query import (
    MAX_CONDITIONS,
    MAX_NESTING,
    QueryError,
    compile_query,
)


def make_song(
    name: str, rating: float | None = None, length: float = 200, **tags
) -> Song:
    return Song(
        path=f"/music/{name}.mp3",
        tags=tags,
        fileprops=FileProperties(
            size=1, bitrate=320, sample_rate=44100, channels=2, length=length, mtime=1
        ),
        app_data=AppData(added_date=1, rating=rating),
    )


SONGS = [
    make_song("bjork", ARTIST=["Björk"], TITLE=["Jóga"], RELEASE_TIME=["1997-09-15"]),
    make_song(
        "knife",
        ARTIST=["The Knife"],
        TITLE=["Heartbeats"],
        GENRE=["Synthpop", "Electronic"],
        RELEASE_TIME=["2003"],
        rating=3.5,
    ),
    make_song("knives", ARTIST=["The Knife Fighters"], TITLE=["Duel (Live)"]),
    make_song("acdc", ARTIST=["AC/DC"], TITLE=["T.N.T."], TRACK_NUM=["5/9"], rating=5),
    make_song("dctalk", ARTIST=["DC Talk"], TITLE=["Back in AC"]),
    make_song("pink", ARTIST=["P!nk"], TITLE=['The "So What" Song']),
    make_song("m4a", ARTIST=["Mitski"], YEAR=["2021"], TRACK_NUMBER=[[5, 12]]),
    make_song("cool", TITLE=["100% Pure"], COMMENT=["ripped in 1999"], BPM=[120]),
    make_song("split", COMPOSER=["Ann\0Bob \\ Co", "Cy"], LABEL=[r"a\u0000b"]),
    make_song("coolio", TITLE=["100 Miles And Runnin"], GENRE=["Jazz"], length=3.7),
]


@pytest.fixture(scope="module")
def search():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    initialize_database(connection)
    repository = SongsRepository(connection)
    for song in SONGS:
        repository.insert(song)

    def run(query: str) -> str:
        songs = repository.search_songs(query)
        return " ".join(song.path.split("/")[-1].split(".")[0] for song in songs)

    yield run
    connection.close()


ALL = "bjork knife knives acdc dctalk pink m4a cool split coolio"


@pytest.mark.parametrize(
    "query, expected",
    [
        # Unquoted text is contained, quoted text is the whole value
        ("artist:knife", "knife knives"),
        ('artist:"the knife"', "knife"),
        ("artist:'The Knife'", "knife"),
        ('artist:"knife"', ""),
        ('"The Knife"', "knife"),
        ('"electronic"', "knife"),
        ('title:"Duel (Live)"', "knives"),
        (r'title:"The \"So What\" Song"', "pink"),
        # Not closed yet: still contained
        ('artist:"The Kni', "knife knives"),
        # Values are compared, not their JSON form
        ("artist:Björk", "bjork"),
        ("jóga", "bjork"),
        ("u00f6", ""),
        ("title:[", ""),
        ("artist:<M", "bjork acdc dctalk"),
        # LIKE wildcards are plain characters
        ("title:100%", "cool"),
        ("title:_", ""),
        # Punctuation
        ("artist:AC/DC", "acdc"),
        ("AC/DC", "acdc"),
        ("artist:P!nk", "pink"),
        ("P!nk", "pink"),
        ("t.n.t.", "acdc"),
        ("knife - heartbeats", "knife"),
        # Numbers
        ("length:<3.8", "coolio"),
        ("rating:3.5", "knife"),
        ("rating: > 4", "acdc"),
        ("rating>4", "acdc"),
        ("rating:99999999999999999999", ""),
        ("channels:2", ALL),
        # Fields stored under several names or forms
        ("date:>2000", "knife m4a"),
        ("release_time:1997", "bjork"),
        ("track:5", "acdc m4a"),
        ("track_number:<6", "acdc m4a"),
        ("bpm:120", "cool"),
        ("path:kni", "knife knives"),
        # Several values in one ID3 frame
        ("composer:bob", "split"),
        ('composer:"ann"', "split"),
        ('composer:"Bob \\ Co"', "split"),
        ("composer:cy", "split"),
        ('composer:"ann bob"', ""),
        ("composer:>bo", "split"),
        # The same characters, but written in the tag
        (r"label:a\u0000b", "split"),
        ('label:"b"', ""),
        # Tags that are not declared are text, or numbers when ordered
        ("comment:1999", "cool"),
        ("Comment:RIPPED", "cool"),
        # Keywords
        ("title:and", "coolio"),
        ("genre:jazz or genre:synthpop", "knife coolio"),
        ("artist:cool and title:pure", ""),
        ("knife not heartbeats", ""),
        # Precedence
        ("genre:jazz or artist:knife title:heartbeats", "knife coolio"),
        ("(genre:jazz or artist:knife) title:heartbeats", "knife"),
        # Negation includes songs without the field
        ("!genre:jazz", ALL.removesuffix(" coolio")),
        ("genre:!=jazz", ALL.removesuffix(" coolio")),
        ("NOT genre:jazz", ALL.removesuffix(" coolio")),
        ("!!genre:jazz", "coolio"),
        ("rating:!=5", ALL.replace(" acdc", "")),
        ('artist:knife and !artist="The Knife"', "knives"),
        # Any value
        ("rating:", "knife acdc"),
        ("genre:", "knife coolio"),
        # Blank
        ("  ", ALL),
    ],
)
def test_search(search, query, expected):
    assert search(query) == expected


@pytest.mark.parametrize(
    "name",
    ["it's", "a b", "x[", "a.b", "zz') is null or json_extract(tags,'$.zz"],
)
def test_field_names_are_not_part_of_the_sql(search, name):
    query = f'"{name}":x'
    assert search(query) == ""
    assert name.upper() not in compile_query(query).where


@pytest.mark.parametrize(
    "query, position",
    [
        ("(artist:knife", 0),
        ("artist:knife)", 12),
        ("a and", 5),
        ("a or", 4),
        ("or", 0),
        ("!", 1),
        ("rating:>", 8),
        ("rating:abc", 7),
        ("rating:nan", 7),
        ("artist:(a or b)", 7),
        (":x", 0),
        ("(" * (MAX_NESTING + 1) + "a", MAX_NESTING),
    ],
)
def test_invalid_query(query, position):
    with pytest.raises(QueryError) as error:
        compile_query(query)
    assert error.value.position == position


def test_size_limits_are_accepted_by_sqlite(search):
    longest = " ".join(["a"] * MAX_CONDITIONS)
    assert search(longest) == search("a")
    assert search("(" * MAX_NESTING + longest + ")" * MAX_NESTING) == search("a")
    with pytest.raises(QueryError):
        compile_query(longest + " a")
