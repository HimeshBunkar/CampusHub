import sqlite3
import os
from flask import g
from config import Config

def get_db():
    """Opens a new database connection if there is none yet for the current application context."""
    if 'db' not in g:
        # Ensure database folder exists
        os.makedirs(os.path.dirname(Config.DATABASE_PATH), exist_ok=True)
        g.db = sqlite3.connect(Config.DATABASE_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON;")
    return g.db

def close_db(e=None):
    """Closes the database again at the end of the request."""
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    """Initializes the database using schema.sql."""
    os.makedirs(os.path.dirname(Config.DATABASE_PATH), exist_ok=True)
    db = sqlite3.connect(Config.DATABASE_PATH)
    db.execute("PRAGMA foreign_keys = ON;")
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    with open(schema_path, 'r', encoding='utf-8') as f:
        db.executescript(f.read())
    db.commit()
    db.close()

def query_db(query, args=(), one=False):
    """Convenience method to query the database and return clean dictionaries."""
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    if not rv:
        return None if one else []
    if one:
        return dict(rv[0])
    return [dict(row) for row in rv]

def execute_db(query, args=(), commit=True):
    """Convenience method to execute insert/update/delete operations and return lastrowid."""
    db = get_db()
    cur = db.execute(query, args)
    if commit:
        db.commit()
    last_id = cur.lastrowid
    cur.close()
    return last_id

def log_activity(user_id, action, details=""):
    """Helper to log system activities."""
    try:
        execute_db(
            "INSERT INTO activity_logs (user_id, action, details) VALUES (?, ?, ?)",
            (user_id, action, details)
        )
    except Exception as e:
        print(f"Error logging activity: {e}")

def create_notification(user_id, title, message, notif_type='info', link_url=None):
    """Helper to create a notification for a specific user."""
    try:
        execute_db(
            "INSERT INTO notifications (user_id, title, message, type, link_url) VALUES (?, ?, ?, ?, ?)",
            (user_id, title, message, notif_type, link_url)
        )
    except Exception as e:
        print(f"Error creating notification: {e}")
