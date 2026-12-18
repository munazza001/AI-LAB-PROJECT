
import sqlite3
from contextlib import closing
from datetime import datetime

from . import config


def connect():
    config.DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(str(config.DB_FILE))


def init_db():
    with closing(connect()) as con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS events ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, session TEXT, time TEXT, event TEXT)"
        )
        con.execute(
            "CREATE TABLE IF NOT EXISTS sessions ("
            "session TEXT PRIMARY KEY, driver TEXT, duration REAL, blinks INTEGER, "
            "yawns INTEGER, nods INTEGER, alarms INTEGER, max_score REAL, "
            "avg_score REAL, safety INTEGER, grade TEXT)"
        )
        columns = [row[1] for row in con.execute("PRAGMA table_info(sessions)").fetchall()]
        if "grade" not in columns:
            con.execute("ALTER TABLE sessions ADD COLUMN grade TEXT")
        con.commit()


def log_event(session, text):
    with closing(connect()) as con:
        con.execute(
            "INSERT INTO events (session, time, event) VALUES (?, ?, ?)",
            (session, datetime.now().strftime("%H:%M:%S"), text),
        )
        con.commit()


def get_events(session=None, limit=200):
    with closing(connect()) as con:
        if session:
            return con.execute(
                "SELECT time, event FROM events WHERE session=? ORDER BY id DESC LIMIT ?",
                (session, limit),
            ).fetchall()
        return con.execute(
            "SELECT time, event FROM events ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()


def save_session(session, driver, summary):
    with closing(connect()) as con:
        con.execute(
            "INSERT OR REPLACE INTO sessions "
            "(session, driver, duration, blinks, yawns, nods, alarms, max_score, avg_score, safety, grade) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (session, driver, summary["duration_sec"], summary["blinks"], summary["yawns"],
             summary["head_nods"], summary["alarms"], summary["max_score"], summary["avg_score"],
             summary["safety"], summary["grade"]),
        )
        con.commit()


def get_sessions(limit=100):
    with closing(connect()) as con:
        return con.execute(
            "SELECT session, driver, duration, blinks, yawns, nods, alarms, max_score, avg_score, "
            "safety, COALESCE(grade, 'C') FROM sessions ORDER BY session DESC LIMIT ?", (limit,)
        ).fetchall()
