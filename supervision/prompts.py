"""Keep submitted prompts locally until the session transcript includes them."""

import os
import sqlite3
import stat
import tempfile
import time
from contextlib import closing, contextmanager
from pathlib import Path


@contextmanager
def _store():
    directory = Path(tempfile.gettempdir(), f"codex-supervision-{os.getuid()}")
    directory.mkdir(mode=0o700, exist_ok=True)
    info = directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise PermissionError("監視記録の一時ディレクトリが非公開ではありません")
    with closing(sqlite3.connect(directory / "prompts.sqlite3", timeout=10)) as db, db:
        db.execute("PRAGMA secure_delete=ON")
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS prompts (
            seq INTEGER PRIMARY KEY, session TEXT NOT NULL,
            start_at INTEGER NOT NULL, body TEXT NOT NULL, created REAL NOT NULL
        )""")
        # A hook may not run again after an abrupt exit. The next invocation,
        # including one for another session, also removes abandoned entries.
        db.execute("DELETE FROM prompts WHERE created < ?", (time.time() - 86400,))
        yield db


def _session(event):
    key = event.get("session_id") or event.get("transcript_path")
    if not isinstance(key, str) or not key:
        raise ValueError("監視記録のセッションを識別できません")
    return key


def record(event):
    if __package__:
        from .hook import read_transcript
    else:
        from hook import read_transcript

    body = event["prompt"].strip()
    if not body:
        return
    with _store() as db:
        try:
            users, _, _ = read_transcript(event["transcript_path"])
        except FileNotFoundError:
            users = []
        start = len(users)
        if users and users[-1] == body:
            start -= 1
        db.execute("INSERT INTO prompts(session,start_at,body,created) VALUES (?,?,?,?)",
                   (_session(event), start, body, time.time()))


def pending(event, users):
    session = _session(event)
    with _store() as db:
        rows = db.execute("SELECT seq,start_at,body FROM prompts WHERE session=? ORDER BY seq",
                          (session,)).fetchall()
        cursor = 0
        for index, (seq, start, body) in enumerate(rows):
            try:
                cursor = users.index(body, max(cursor, start)) + 1
            except ValueError:
                db.execute("UPDATE prompts SET start_at=max(start_at, ?) WHERE seq=?",
                           (cursor, seq))
                return [row[2] for row in rows[index:]]
            db.execute("DELETE FROM prompts WHERE seq=?", (seq,))
        return []
