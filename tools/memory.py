from langchain.tools import tool
import sqlite3
import shutil

DB_PATH = "data/medical.db"

def _connect():
    return sqlite3.connect(DB_PATH)

# Initialize Table
conn = _connect()
cursor = conn.cursor()
cursor.execute("""
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT,
    content TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")
conn.commit()
conn.close()

def save_message(role: str, content: str) -> None:
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO history (role, content) VALUES (?, ?)",
        (role, content)
    )
    conn.commit()
    conn.close()

# ---- NEW: GET CHAT HISTORY (Fixes the ImportError) ----
def get_chat_history(limit: int = 20):
    """Retrieves the most recent messages for the GUI."""
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute("SELECT role, content FROM history ORDER BY id DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    # Return reversed so it's in chronological order for the chat box
    return rows[::-1]

# ---- NEW: GET SESSION SUMMARIES (For the Sidebar) ----
def get_history_previews():
    """Returns unique 'first messages' to show as session starts in the sidebar."""
    conn = _connect()
    cursor = conn.cursor()
    # Simple logic: just show the last few user messages as previews
    cursor.execute("SELECT content FROM history WHERE role='user' ORDER BY id DESC LIMIT 10")
    previews = [row[0][:30] + "..." for row in cursor.fetchall()]
    conn.close()
    return previews
def get_latest_report_content():
    """Retrieves the text content of the most recently uploaded report."""
    conn = _connect()
    cursor = conn.cursor()
    # We select the content of the most recent entry in the documents table
    cursor.execute("SELECT summary FROM documents ORDER BY id DESC LIMIT 3")
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None
@tool
def search_medical_history(query: str, limit: int = 5) -> str:
    """Search stored medical conversations."""
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT role, content FROM history 
        WHERE content LIKE ? LIMIT ?
    """, (f"%{query}%", limit))
    rows = cursor.fetchall()
    conn.close()
    if not rows: return "No matching medical history found."
    return "\n".join([f"{r}: {c}" for r, c in rows])

# Add this to your existing memory.py

def _init_db():
    conn = _connect()
    cursor = conn.cursor()
    # Existing history table...
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT, content TEXT, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )""")
    # NEW: Documents table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        file_name TEXT, 
        file_path TEXT,
        summary TEXT,
        upload_date DATETIME DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.commit()
    conn.close()

def save_document_info(name: str, path: str, summary: str = ""):
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO documents (file_name, file_path, summary) VALUES (?, ?, ?)", 
                   (name, path, summary))
    conn.commit()
    conn.close()

def get_uploaded_reports():
    conn = _connect()
    cursor = conn.cursor()
    cursor.execute("SELECT file_name, file_path FROM documents ORDER BY id DESC")
    reports = cursor.fetchall()
    conn.close()
    return reports

# Call init once
_init_db()