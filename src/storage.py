from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional

from .config import PATHS


@dataclass(frozen=True)
class Report:
    id: int
    created_at: str
    lat: float
    lon: float
    region: str | None
    crop: str
    label: str
    confidence: float


SCHEMA = """
CREATE TABLE IF NOT EXISTS reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL,
  lat REAL NOT NULL,
  lon REAL NOT NULL,
  region TEXT,
  crop TEXT NOT NULL,
  label TEXT NOT NULL,
  confidence REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_reports_label ON reports(label);
"""


def _connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    p = Path(db_path) if db_path else PATHS.default_db
    return sqlite3.connect(str(p))


def init_db(db_path: str | Path | None = None) -> None:
    con = _connect(db_path)
    try:
        con.executescript(SCHEMA)
        # Lightweight migration: add region column if DB was created earlier.
        cols = [r[1] for r in con.execute("PRAGMA table_info(reports)").fetchall()]
        if "region" not in cols:
            con.execute("ALTER TABLE reports ADD COLUMN region TEXT")
        con.commit()
    finally:
        con.close()


def add_report(
    lat: float,
    lon: float,
    crop: str,
    label: str,
    confidence: float,
    region: str | None = None,
    db_path: str | Path | None = None,
) -> int:
    init_db(db_path)
    con = _connect(db_path)
    try:
        created_at = datetime.now(timezone.utc).isoformat()
        cur = con.execute(
            "INSERT INTO reports(created_at, lat, lon, region, crop, label, confidence) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (created_at, float(lat), float(lon), (str(region) if region else None), str(crop), str(label), float(confidence)),
        )
        con.commit()
        return int(cur.lastrowid)
    finally:
        con.close()


def list_reports(limit: int = 500, label: Optional[str] = None, db_path: str | Path | None = None) -> list[Report]:
    init_db(db_path)
    con = _connect(db_path)
    try:
        if label:
            rows = con.execute(
                "SELECT id, created_at, lat, lon, region, crop, label, confidence FROM reports WHERE label=? ORDER BY id DESC LIMIT ?",
                (label, int(limit)),
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT id, created_at, lat, lon, region, crop, label, confidence FROM reports ORDER BY id DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        return [Report(*r) for r in rows]
    finally:
        con.close()
