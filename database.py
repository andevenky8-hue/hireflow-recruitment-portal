import sqlite3
from config import DATABASE, INSTANCE_DIR


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            account_type TEXT NOT NULL CHECK(account_type IN ('candidate','recruiter','viewer'))
        );
        CREATE TABLE IF NOT EXISTS applications (
            application_id TEXT PRIMARY KEY,
            role TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('open','pending','closed')),
            submitted_date TEXT NOT NULL,
            reviewer_role TEXT NOT NULL,
            candidate_user_id INTEGER,
            candidate_name TEXT,
            candidate_email TEXT,
            FOREIGN KEY(candidate_user_id) REFERENCES users(user_id)
        );
        CREATE TABLE IF NOT EXISTS application_history (
            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id TEXT NOT NULL,
            previous_status TEXT,
            new_status TEXT NOT NULL,
            changed_by TEXT NOT NULL,
            changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(application_id) REFERENCES applications(application_id)
        );
        """)

import sqlite3
from config import DATABASE, INSTANCE_DIR


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)

    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            account_type TEXT NOT NULL
            CHECK(account_type IN ('candidate','recruiter','viewer'))
        );

        CREATE TABLE IF NOT EXISTS applications (
            application_id TEXT PRIMARY KEY,
            role TEXT NOT NULL,
            status TEXT NOT NULL
            CHECK(status IN ('open','pending','closed')),
            submitted_date TEXT NOT NULL,
            reviewer_role TEXT NOT NULL,
            candidate_user_id INTEGER,
            candidate_name TEXT,
            candidate_email TEXT,
            FOREIGN KEY(candidate_user_id) REFERENCES users(user_id)
        );

        CREATE TABLE IF NOT EXISTS application_history (
            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            application_id TEXT NOT NULL,
            previous_status TEXT,
            new_status TEXT NOT NULL,
            changed_by TEXT NOT NULL,
            changed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(application_id) REFERENCES applications(application_id)
        );

        CREATE TABLE IF NOT EXISTS password_reset_tokens (
            token_hash TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            expires_at TEXT NOT NULL,
            used_at TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(user_id)
        );
        """)

