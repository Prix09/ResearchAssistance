
import os
import sqlite3

from langgraph.checkpoint.sqlite import SqliteSaver


CHECKPOINT_DB_PATH = os.path.join(
    "database",
    "research_assistance.db"
)

_connection = None
_checkpointer = None


def get_checkpointer():
    global _connection, _checkpointer

    if _checkpointer is not None:
        return _checkpointer

    os.makedirs(
        os.path.dirname(CHECKPOINT_DB_PATH),
        exist_ok=True
    )

    _connection = sqlite3.connect(
        CHECKPOINT_DB_PATH,
        check_same_thread=False,
        timeout=30
    )

    _connection.execute("PRAGMA journal_mode=WAL")
    _connection.execute("PRAGMA busy_timeout=30000")

    _checkpointer = SqliteSaver(_connection)
    _checkpointer.setup()

    return _checkpointer
