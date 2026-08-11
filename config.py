import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'campushub-super-secret-key-2026-production-token')
    DATABASE_PATH = os.path.join(BASE_DIR, 'database', 'campus_hub.db')
    DEBUG = True
