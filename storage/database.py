import sqlite3
from config import DATABASE_PATH

def get_connection():
    connection = sqlite3.connect(
        str(DATABASE_PATH),
        check_same_thread=False,
        timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout=30000")
    connection.execute("PRAGMA foreign_keys=ON")
    return connection

def get_table_columns(connection, table_name):
    rows = connection.execute(
        f"PRAGMA table_info({table_name})"
    ).fetchall()
    return {
        row["name"]
        for row in rows
    }

def initialize_database():
    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS research_history (
                research_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                query TEXT NOT NULL,
                research_mode TEXT NOT NULL,
                report TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS user_sessions (
                thread_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                research_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                conversation_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL DEFAULT 'New Chat',
                thread_id TEXT NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id)
                    REFERENCES users(user_id)
                    ON DELETE CASCADE
            )""")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                message_id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(conversation_id)
                    ON DELETE CASCADE
            )""")
        research_columns = get_table_columns( connection, "research_history")

        if "conversation_id" not in research_columns:
            connection.execute("""ALTER TABLE research_history
                ADD COLUMN conversation_id TEXT""")

        session_columns = get_table_columns(connection, "user_sessions")

        if "conversation_id" not in session_columns:
            connection.execute("""
                ALTER TABLE user_sessions
                ADD COLUMN conversation_id TEXT""")

        connection.execute("""CREATE INDEX IF NOT EXISTS idx_users_email
            ON users(email)""")

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_conversations_user
            ON conversations(user_id, updated_at)""")

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id, created_at)""")

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_research_user
            ON research_history(user_id, created_at)""")

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_user
            ON user_sessions(user_id, created_at)""")

        connection.commit()