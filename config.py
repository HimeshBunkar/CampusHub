import os
import secrets

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Reads SECRET_KEY from the environment (set it in a local .env file, never commit it).
    # Falls back to a randomly generated key so the app still runs locally,
    # but sessions won't persist across restarts until you set a real one.
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)

    DATABASE_PATH = os.path.join(BASE_DIR, 'database', 'campus_hub.db')

    # Reads FLASK_DEBUG from the environment. Defaults to True for local dev
    # convenience — set FLASK_DEBUG=0 in production to disable the debugger
    # (which otherwise exposes a remote code execution risk via its PIN).
    DEBUG = os.environ.get('FLASK_DEBUG', '1') == '1'
