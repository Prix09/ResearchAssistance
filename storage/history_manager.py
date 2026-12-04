import json
from uuid import uuid4
from storage.database import get_connection

def save_message(conversation_id, user_id, role, content):
    if role not in ("user", "assistant", "system"):
        raise ValueError("Invalid message role.")

    if not isinstance(content, str):
        content = json.dumps(content, ensure_ascii=False)

    with get_connection() as connection:
        conversation = connection.execute(
            """SELECT conversation_id
            FROM conversations
            WHERE conversation_id = ?
            AND user_id = ?""",
            (conversation_id, user_id)
        ).fetchone()

        if not conversation:
            raise ValueError("Conversation not found or access denied.")

        message_id = str(uuid4())

        connection.execute(
            """INSERT INTO messages (
                message_id,
                conversation_id,
                role,
                content
            )
            VALUES (?, ?, ?, ?)""",
            (
                message_id,
                conversation_id,
                role,
                content
            )
        )

        connection.execute(
            """UPDATE conversations
            SET updated_at = CURRENT_TIMESTAMP
            WHERE conversation_id = ?
            AND user_id = ?""",
            (conversation_id, user_id)
        )
        connection.commit()
    return message_id

def get_conversation_messages(conversation_id, user_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                messages.message_id,
                messages.conversation_id,
                messages.role,
                messages.content,
                messages.created_at
            FROM messages
            INNER JOIN conversations
                ON messages.conversation_id =
                   conversations.conversation_id
            WHERE conversations.conversation_id = ?
            AND conversations.user_id = ?
            ORDER BY messages.created_at ASC, messages.rowid ASC
            """,
            (conversation_id, user_id)
        ).fetchall()
    return [dict(row) for row in rows]

def save_research(
    research_id,
    user_id,
    query,
    research_mode,
    report,
    conversation_id=None
):
    with get_connection() as connection:
        if conversation_id:
            conversation = connection.execute(
                """
                SELECT conversation_id
                FROM conversations
                WHERE conversation_id = ?
                AND user_id = ?
                """,
                (conversation_id, user_id)
            ).fetchone()

            if not conversation:
                raise ValueError("Conversation not found or access denied.")

        connection.execute(
            """INSERT OR REPLACE INTO research_history (
                research_id,
                user_id,
                query,
                research_mode,
                report,
                conversation_id)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                research_id,
                user_id,
                query,
                research_mode,
                json.dumps(report, ensure_ascii=False),
                conversation_id
            )
        )
        connection.commit()

def get_user_history(user_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                research_id,
                query,
                research_mode,
                report,
                conversation_id,
                created_at
            FROM research_history
            WHERE user_id = ?
            ORDER BY created_at DESC""",
            (user_id,)
        ).fetchall()
    history = []

    for row in rows:
        item = dict(row)

        if item["report"]:
            item["report"] = json.loads(item["report"])
        history.append(item)
    return history

def get_research_by_id(research_id, user_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM research_history
            WHERE research_id = ?
            AND user_id = ?""",
            (research_id, user_id)
        ).fetchone()

    if not row:
        return None

    result = dict(row)

    if result["report"]:
        result["report"] = json.loads(result["report"])
    return result

def delete_research(research_id, user_id):
    with get_connection() as connection:
        connection.execute(
            """DELETE FROM research_history
            WHERE research_id = ?
            AND user_id = ?""",
            (research_id, user_id)
        )
        connection.commit()