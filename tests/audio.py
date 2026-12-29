# tests.audio
"""Small silent audio files with tags, to test scanning real files."""

import shutil
from pathlib import Path

from mutagen.id3 import ID3
from mutagen.id3._frames import TALB, TCON, TDRC, TIT2, TPE1, TRCK
from mutagen.mp4 import MP4

SILENCE_M4A = Path(__file__).parent / "data" / "silence.m4a"
# MPEG-1 layer 3, 128 kbps, 44.1 kHz
MP3_FRAME = b"\xff\xfb\x90\x00" + bytes(413)

MP3_FRAMES = {
    "title": TIT2,
    "artist": TPE1,
    "album": TALB,
    "genre": TCON,
    "date": TDRC,
    "track": TRCK,
}
MP4_ATOMS = {
    "title": "\xa9nam",
    "artist": "\xa9ART",
    "album": "\xa9alb",
    "genre": "\xa9gen",
    "date": "\xa9day",
    "track": "trkn",
    "compilation": "cpil",
    "gapless": "pgap",
    "podcast": "pcst",
}


def make_mp3(path: Path, **tags: str | list[str]) -> Path:
    path.write_bytes(MP3_FRAME * 40)
    id3 = ID3()
    for name, text in tags.items():
        id3.add(MP3_FRAMES[name](encoding=3, text=text))
    id3.save(path)
    return path


def make_m4a(path: Path, **tags) -> Path:
    shutil.copyfile(SILENCE_M4A, path)
    file = MP4(path)
    for name, value in tags.items():
        file[MP4_ATOMS[name]] = value
    file.save()
    return path


def make_library(folder: Path) -> Path:
    """Fill a folder with songs, and files that are not songs."""
    (folder / "albums").mkdir(parents=True)
    make_mp3(
        folder / "joga.mp3",
        title="Jóga",
        artist="Björk",
        genre=["Electronic", "Trip Hop"],
        date="1997-09-15",
        track="5/11",
    )
    make_mp3(folder / "tnt.mp3", title="T.N.T.", artist="AC/DC", genre="Rock")
    make_mp3(folder / "untagged.mp3")
    make_mp3(folder / "albums" / "quote.mp3", title='The "So What" Song', artist="P!nk")
    make_m4a(
        folder / "albums" / "nobody.m4a",
        title=["Nobody"],
        artist=["Mitski"],
        genre=["Rock"],
        date=["2021"],
        track=[(5, 14)],
        compilation=True,
        gapless=True,
        podcast=True,
    )
    (folder / "broken.m4a").write_bytes(b"\0\0\0\x08ftypnot audio")
    (folder / "empty.mp3").write_bytes(b"")
    (folder / "cover.jpg").write_bytes(b"not audio")
    return folder
