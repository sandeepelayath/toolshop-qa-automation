"""Small PyMySQL wrapper used by database-layer tests."""

from __future__ import annotations

from types import TracebackType
from typing import Any

import pymysql
from pymysql.cursors import DictCursor

from config import settings


class DbClient:
    def __init__(self) -> None:
        self.connection: pymysql.connections.Connection | None = None

    def connect(self) -> "DbClient":
        self.connection = pymysql.connect(
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            user=settings.DB_USER,
            password=settings.DB_PASSWORD,
            database=settings.DB_NAME,
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=True,
            connect_timeout=settings.HTTP_TIMEOUT_SECONDS,
        )
        return self

    def fetch_one(self, sql: str, params: tuple[Any, ...] | None = None) -> dict[str, Any] | None:
        assert self.connection is not None, "DbClient is not connected"
        with self.connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()

    def fetch_all(self, sql: str, params: tuple[Any, ...] | None = None) -> list[dict[str, Any]]:
        assert self.connection is not None, "DbClient is not connected"
        with self.connection.cursor() as cursor:
            cursor.execute(sql, params)
            return list(cursor.fetchall())

    def close(self) -> None:
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    def __enter__(self) -> "DbClient":
        return self.connect()

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()
