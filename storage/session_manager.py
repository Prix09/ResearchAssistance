from uuid import uuid4
from storage.database import get_connection

def create_session(user_id, research_id=None):
    thread_id = f"{user_id}:{uuid4().hex}"

    with get_connection() as connection:
        connection.execute(
            """INSERT INTO user_sessions
            (thread_id, user_id, research_id)
            VALUES (?, ?, ?)""",
            (thread_id, user_id, research_id)
        )
        connection.commit()
    return thread_id

def get_user_sessions(user_id):
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT thread_id, research_id, created_at
            FROM user_sessions
            WHERE user_id = ?
            ORDER BY created_at DESC""",
            (user_id,)
        ).fetchall()
    return [dict(row) for row in rows]

def update_session(thread_id, research_id):
    with get_connection() as connection:
        connection.execute(
            """UPDATE user_sessions
            SET research_id = ?
            WHERE thread_id = ?""",
            (research_id, thread_id)
        )
        connection.commit()

def delete_session(thread_id, user_id):
    with get_connection() as connection:
        connection.execute(
            """DELETE FROM user_sessions
            WHERE thread_id = ? AND user_id = ?""",
            (thread_id, user_id)
        )
        connection.commit()