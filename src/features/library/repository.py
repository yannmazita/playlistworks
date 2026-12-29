# src.features.library.repository
import logging
import sqlite3
import time

from src.common.repository import DatabaseRepository
from src.features.library.schemas import Song
from src.features.library.services.query import compile_query

logger = logging.getLogger(__name__)


class SongsRepository(DatabaseRepository):
    """
    Repository for performing database queries on songs.
    """

    def __init__(self, connection: sqlite3.Connection):
        super().__init__(connection, Song, "songs")

    def get_paths(self) -> set[str]:
        """Paths of all the songs."""
        rows = self._execute_select_query("SELECT path FROM songs")
        return {row[0] for row in rows}  # type: ignore

    def search_songs(self, query: str) -> list[Song]:
        """
        Find the songs matching a search query. A blank query matches all songs.

        Raises:
            QueryError: If the query is not valid.
        """
        if not query.strip():
            return self.find_many()

        compiled = compile_query(query)
        sql = f"SELECT * FROM songs WHERE {compiled.where}"
        rows = self._execute_select_query(sql, tuple(compiled.params))
        return [self._row_to_model(row) for row in rows] if rows else []  # type: ignore

    def update_song_playcount(self, song_id: int):
        """Update a song's play count and last played timestamp."""
        self.conn.execute(
            """
            UPDATE songs
            SET app_data = json_set(
                app_data,
                '$.play_count', coalesce(json_extract(app_data, '$.play_count'), 0) + 1,
                '$.last_played', ?
            )
            WHERE id = ?
        """,
            (time.time(), song_id),
        )
        self.conn.commit()
