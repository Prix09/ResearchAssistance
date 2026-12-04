from uuid import uuid4
from storage.database import get_connection

def create_conversation(user_id, title="New Chat"):
    if not user_id:
        raise ValueError("A valid user ID is required.")

    conversation_id = str(uuid4())
    thread_id = f"{user_id}:{uuid4().hex}"

    title = title.strip() if isinstance(title, str) else "New Chat"

    if not title:
        title = "New Chat"
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO conversations (
                conversation_id,
                user_id,
                title,
                thread_id)
            VALUES (?, ?, ?, ?)""",
            (
                conversation_id,
                user_id,
                title,
                thread_id
            )
        )
        connection.commit()
        row = connection.execute(
            """SELECT *
            FROM conversations
            WHERE conversation_id = ?
            AND user_id = ?""",
            (conversation_id, user_id)
        ).fetchone()
    return dict(row)

def get_user_conversations(user_id):
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT
                conversation_id,
                user_id,
                title,
                thread_id,
                created_at,
                updated_at
            FROM conversations
            WHERE user_id = ?
            ORDER BY updated_at DESC, created_at DESC""",
            (user_id,)
        ).fetchall()
    return [dict(row) for row in rows]

def get_conversation(conversation_id, user_id):
    with get_connection() as connection:
        row = connection.execute(
            """SELECT *
            FROM conversations
            WHERE conversation_id = ?
            AND user_id = ?""",
            (conversation_id, user_id)
        ).fetchone()
    return dict(row) if row else None

def rename_conversation(conversation_id, user_id, new_title):
    if not isinstance(new_title, str) or not new_title.strip():
        raise ValueError("Conversation title cannot be empty.")

    new_title = new_title.strip()

    with get_connection() as connection:
        cursor = connection.execute(
            """UPDATE conversations
            SET title = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE conversation_id = ?
            AND user_id = ?""",
            (
                new_title,
                conversation_id,
                user_id
            )
        )
        connection.commit()
    return cursor.rowcount > 0

def delete_conversation(conversation_id, user_id):
    with get_connection() as connection:
        conversation = connection.execute(
            """SELECT thread_id
            FROM conversations
            WHERE conversation_id = ?
            AND user_id = ?""",
            (conversation_id, user_id)
        ).fetchone()
        if not conversation:
            return False
        thread_id = conversation["thread_id"]

        connection.execute(
            """DELETE FROM research_history
            WHERE conversation_id = ?""",
            (conversation_id,)
        )
        connection.execute(
            """DELETE FROM user_sessions
            WHERE conversation_id = ?""",
            (conversation_id,)
        )
        for table_name in ("writes", "checkpoints"):
            columns = connection.execute(
                f"PRAGMA table_info({table_name})"
            ).fetchall()

            column_names = {
                column["name"]
                for column in columns
            }
            if "thread_id" in column_names:
                connection.execute(
                    f"DELETE FROM {table_name} WHERE thread_id = ?",
                    (thread_id,)
                )
        connection.execute(
            """DELETE FROM conversations
            WHERE conversation_id = ?
            AND user_id = ?""",
            (conversation_id, user_id)
        )
        connection.commit()
    return True