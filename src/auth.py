from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from .config import PATHS


def _connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    p = Path(db_path) if db_path else PATHS.default_db
    return sqlite3.connect(str(p))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _pbkdf2_hash(password: str, salt_hex: str, rounds: int = 200_000) -> str:
    salt = bytes.fromhex(salt_hex)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, rounds)
    return dk.hex()


def _new_salt() -> str:
    return secrets.token_bytes(16).hex()


@dataclass(frozen=True)
class User:
    id: int
    identifier: str  # email or phone
    display_name: str
    role: str  # user | developer


def init_auth(db_path: str | Path | None = None) -> None:
    con = _connect(db_path)
    try:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              created_at TEXT NOT NULL,
              identifier TEXT NOT NULL UNIQUE,
              display_name TEXT NOT NULL,
              role TEXT NOT NULL,
              password_salt TEXT NOT NULL,
              password_hash TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
              token TEXT PRIMARY KEY,
              created_at TEXT NOT NULL,
              expires_at TEXT NOT NULL,
              user_id INTEGER NOT NULL,
              FOREIGN KEY(user_id) REFERENCES users(id)
            );
            CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
            """
        )
        con.commit()
    finally:
        con.close()


def create_user(
    identifier: str,
    password: str,
    display_name: str,
    role: str = "user",
    db_path: str | Path | None = None,
) -> User:
    init_auth(db_path)
    identifier = (identifier or "").strip().lower()
    if not identifier:
        raise ValueError("identifier is required (email or phone).")
    display_name = (display_name or "").strip() or "User"
    role = (role or "user").strip().lower()
    if role not in ("user", "developer"):
        role = "user"
    min_len = 3 if role == "developer" else 6
    if len((password or "").strip()) < min_len:
        raise ValueError(f"password must be at least {min_len} characters.")

    salt = _new_salt()
    ph = _pbkdf2_hash(password, salt)

    con = _connect(db_path)
    try:
        cur = con.execute(
            "INSERT INTO users(created_at, identifier, display_name, role, password_salt, password_hash) VALUES (?,?,?,?,?,?)",
            (_now(), identifier, display_name, role, salt, ph),
        )
        con.commit()
        uid = int(cur.lastrowid)
        return User(id=uid, identifier=identifier, display_name=display_name, role=role)
    finally:
        con.close()


def _get_user_by_identifier(identifier: str, db_path: str | Path | None = None) -> Optional[tuple]:
    init_auth(db_path)
    con = _connect(db_path)
    try:
        return con.execute(
            "SELECT id, identifier, display_name, role, password_salt, password_hash FROM users WHERE identifier=?",
            ((identifier or "").strip().lower(),),
        ).fetchone()
    finally:
        con.close()


def set_user_password(identifier: str, password: str, db_path: str | Path | None = None) -> None:
    """
    Update an existing user's password.
    Used for the constant developer PIN so changing DEV_PIN doesn't permanently lock the account.
    """
    init_auth(db_path)
    identifier = (identifier or "").strip().lower()
    if not identifier:
        raise ValueError("identifier is required.")
    if len((password or "").strip()) < 3:
        raise ValueError("password must be at least 3 characters.")
    salt = _new_salt()
    ph = _pbkdf2_hash(password, salt)
    con = _connect(db_path)
    try:
        con.execute(
            "UPDATE users SET password_salt=?, password_hash=? WHERE identifier=?",
            (salt, ph, identifier),
        )
        con.commit()
    finally:
        con.close()


def verify_user_password(identifier: str, password: str, db_path: str | Path | None = None) -> User | None:
    row = _get_user_by_identifier(identifier, db_path)
    if not row:
        return None
    uid, ident, display_name, role, salt, stored = row
    test = _pbkdf2_hash(password or "", salt)
    if not hmac.compare_digest(test, stored):
        return None
    return User(id=int(uid), identifier=str(ident), display_name=str(display_name), role=str(role))


def create_session(user_id: int, ttl_hours: int = 72, db_path: str | Path | None = None) -> str:
    init_auth(db_path)
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    exp = now + timedelta(hours=int(ttl_hours))
    con = _connect(db_path)
    try:
        con.execute(
            "INSERT INTO sessions(token, created_at, expires_at, user_id) VALUES (?,?,?,?)",
            (token, now.isoformat(), exp.isoformat(), int(user_id)),
        )
        con.commit()
        return token
    finally:
        con.close()


def get_user_for_token(token: str, db_path: str | Path | None = None) -> User | None:
    init_auth(db_path)
    token = (token or "").strip()
    if not token:
        return None
    con = _connect(db_path)
    try:
        row = con.execute(
            """
            SELECT u.id, u.identifier, u.display_name, u.role, s.expires_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token=?
            """,
            (token,),
        ).fetchone()
        if not row:
            return None
        uid, ident, display_name, role, expires_at = row
        try:
            exp = datetime.fromisoformat(str(expires_at).replace("Z", "+00:00"))
            if exp < datetime.now(timezone.utc):
                return None
        except Exception:
            return None
        return User(id=int(uid), identifier=str(ident), display_name=str(display_name), role=str(role))
    finally:
        con.close()


def delete_session(token: str, db_path: str | Path | None = None) -> None:
    init_auth(db_path)
    con = _connect(db_path)
    try:
        con.execute("DELETE FROM sessions WHERE token=?", ((token or "").strip(),))
        con.commit()
    finally:
        con.close()
