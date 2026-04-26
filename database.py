import sqlite3
import os
from contextlib import contextmanager
from werkzeug.security import generate_password_hash

# Resolve DB path relative to this file so it works from any working directory
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "appointments.db")


@contextmanager
def get_connection():
    """Context manager that auto-commits and closes the connection."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row          # rows accessible by column name
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# Keep a legacy connect() for the pandas read_sql_query call in app.py
def connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            name     TEXT    NOT NULL,
            email    TEXT    UNIQUE NOT NULL,
            password TEXT    NOT NULL,
            phone    TEXT
        )""")

        cur.execute("""
        CREATE TABLE IF NOT EXISTS doctors (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            name             TEXT NOT NULL,
            specialization   TEXT NOT NULL,
            email            TEXT UNIQUE NOT NULL,
            password         TEXT NOT NULL,
            available_days   TEXT,
            available_time   TEXT
        )""")

        cur.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id INTEGER NOT NULL REFERENCES patients(id),
            doctor_id  INTEGER NOT NULL REFERENCES doctors(id),
            date       TEXT    NOT NULL,
            time       TEXT    NOT NULL,
            status     TEXT    NOT NULL DEFAULT 'Booked',
            reason     TEXT,
            created_at TEXT    DEFAULT (datetime('now'))
        )""")

        cur.execute("""
        CREATE TABLE IF NOT EXISTS admin (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            email    TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )""")

        # Default admin (idempotent)
        cur.execute("SELECT id FROM admin WHERE email='admin@hospital.com'")
        if not cur.fetchone():
            cur.execute(
                "INSERT INTO admin (email, password) VALUES (?, ?)",
                ("admin@hospital.com", generate_password_hash("admin123")),
            )
