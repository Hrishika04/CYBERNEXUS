import sqlite3

DB_NAME = "database.db"

def get_db():
    """Connect to the SQLite database"""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize the database with tables if they don’t exist"""
    conn = get_db()
    cursor = conn.cursor()

    # Example table (you can customize later)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            score INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            level INTEGER,
            completed BOOLEAN DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Player progress table for tracking scores per level
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS player_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_id TEXT NOT NULL,
            player_name TEXT,
            level INTEGER NOT NULL,
            sublevel INTEGER DEFAULT 1,
            score INTEGER DEFAULT 0,
            medal TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(player_id, level)
        )
    """)

    conn.commit()
    conn.close()
    print("✅ Database initialized successfully")
