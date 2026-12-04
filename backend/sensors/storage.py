from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


class SensorStorage:
    def __init__(self, path: str | Path | None = None, retention_hours: int = 24) -> None:
        default_path = Path(__file__).resolve().parents[2] / "data" / "sensor_history.sqlite3"
        self.path = Path(path or os.getenv("CAMPUSGUARD_SENSOR_DB", default_path))
        self.retention = timedelta(hours=int(os.getenv("CAMPUSGUARD_SENSOR_RETENTION_HOURS", retention_hours)))

    def _connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("PRAGMA synchronous=NORMAL")
        return connection

    def _finish(self, connection: sqlite3.Connection) -> None:
        connection.close()

    def initialize(self) -> None:
        connection = self._connect()
        try:
            connection.execute("""CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY, sensor_id TEXT NOT NULL, sensor_type TEXT NOT NULL,
                value REAL NOT NULL, unit TEXT NOT NULL, timestamp TEXT NOT NULL,
                status TEXT NOT NULL, scenario TEXT NOT NULL)""")
            connection.execute("CREATE INDEX IF NOT EXISTS idx_readings_sensor_time ON readings(sensor_id, timestamp)")
            if 'observed_at' not in {row[1] for row in connection.execute('PRAGMA table_info(readings)')}:
                connection.execute('ALTER TABLE readings ADD COLUMN observed_at TEXT')
            connection.execute('CREATE INDEX IF NOT EXISTS idx_readings_observed_at ON readings(observed_at)')
            connection.commit()
        finally:
            self._finish(connection)

    def insert_batch(self, readings: list[dict[str, Any]], scenario: str) -> None:
        connection = self._connect()
        try:
            connection.executemany(
                "INSERT INTO readings(sensor_id,sensor_type,value,unit,timestamp,status,scenario,observed_at) VALUES(?,?,?,?,?,?,?,?)",
                [(r["sensorId"], r["type"], r["lastKnownReading"], r["unit"], r["timestamp"], r["status"], scenario, datetime.now(timezone.utc).isoformat()) for r in readings],
            )
            connection.commit()
        finally:
            self._finish(connection)

    def prune(self) -> int:
        cutoff = (datetime.now(timezone.utc) - self.retention).isoformat()
        connection = self._connect()
        try:
            cursor = connection.execute("DELETE FROM readings WHERE timestamp < ?", (cutoff,))
            connection.commit()
            return cursor.rowcount
        finally:
            self._finish(connection)

    def history(self, sensor_id: str, limit: int = 120) -> list[dict[str, Any]]:
        cutoff = (datetime.now(timezone.utc) - self.retention).isoformat()
        connection = self._connect()
        try:
            rows = connection.execute(
                "SELECT value,unit,timestamp,status,scenario FROM readings WHERE sensor_id=? AND timestamp>=? ORDER BY timestamp DESC LIMIT ?",
                (sensor_id, cutoff, limit),
            ).fetchall()
        finally:
            self._finish(connection)
        return [dict(row) for row in reversed(rows)]
