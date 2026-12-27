"""Local, anonymous profile store. No face image is sent over a network."""
import os
import sqlite3
from contextlib import contextmanager, closing
from pathlib import Path

MAX_PROFILES = 100
SAMPLES_PER_PROFILE = 15


class Database:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if os.name == "posix":
            os.chmod(self.path.parent, 0o700)
        with self.connect() as con:
            con.executescript("""
                CREATE TABLE IF NOT EXISTS profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS face_samples (
                    id INTEGER PRIMARY KEY,
                    profile_id INTEGER NOT NULL REFERENCES profiles(id)
                        ON DELETE CASCADE,
                    image BLOB NOT NULL
                );
                CREATE TABLE IF NOT EXISTS orders (
                    id INTEGER PRIMARY KEY,
                    profile_id INTEGER NOT NULL REFERENCES profiles(id)
                        ON DELETE CASCADE,
                    beverage TEXT NOT NULL,
                    ordered_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS metadata (
                    key TEXT PRIMARY KEY, value TEXT NOT NULL
                );
            """)
        if os.name == "posix":
            os.chmod(self.path, 0o600)

    @contextmanager
    def connect(self):
        with closing(sqlite3.connect(self.path, timeout=5)) as con:
            con.execute("PRAGMA foreign_keys = ON")
            con.execute("PRAGMA secure_delete = ON")
            with con:
                yield con

    def create_profile(self, samples):
        if len(samples) != SAMPLES_PER_PROFILE or not all(samples):
            raise ValueError(f"Expected {SAMPLES_PER_PROFILE} face samples.")
        with self.connect() as con:
            con.execute("BEGIN IMMEDIATE")
            if con.execute("SELECT COUNT(*) FROM profiles").fetchone()[0] >= MAX_PROFILES:
                raise ValueError("Profile limit reached; ask the operator to remove old profiles.")
            profile = con.execute("INSERT INTO profiles DEFAULT VALUES").lastrowid
            con.executemany(
                "INSERT INTO face_samples(profile_id,image) VALUES (?,?)",
                [(profile, sample) for sample in samples],
            )
            return profile

    def samples(self):
        with self.connect() as con:
            return con.execute(
                "SELECT profile_id,image FROM face_samples ORDER BY id"
            ).fetchall()

    def profiles(self):
        with self.connect() as con:
            return con.execute("SELECT id,created_at FROM profiles ORDER BY id").fetchall()

    def record_order(self, profile, beverage):
        # Guest orders are intentionally not stored.
        if profile is None:
            return
        with self.connect() as con:
            con.execute("INSERT INTO orders(profile_id,beverage) VALUES (?,?)",
                        (profile, beverage))

    def predict_order(self, profile, available):
        """Most frequent available beverage; recent order breaks ties."""
        if profile is None or not available:
            return None
        with self.connect() as con:
            rows = con.execute("""
                SELECT beverage, COUNT(*) AS frequency, MAX(id) AS latest
                FROM orders WHERE profile_id=?
                GROUP BY beverage ORDER BY frequency DESC, latest DESC
            """, (profile,)).fetchall()
        return next((drink for drink, _, _ in rows if drink in available), None)

    def delete_profile(self, profile):
        with self.connect() as con:
            deleted = con.execute("DELETE FROM profiles WHERE id=?", (profile,)).rowcount
        # Best-effort local removal, not guaranteed erasure of SSD backups.
        with self.connect() as con:
            con.execute("VACUUM")
        return bool(deleted)

    def seed_demo(self, available):
        """Synthetic demonstration orders only; never called on the real DB."""
        with self.connect() as con:
            if con.execute("SELECT 1 FROM metadata WHERE key='demo_seeded'").fetchone():
                return
            profile = con.execute("INSERT INTO profiles DEFAULT VALUES").lastrowid
            drinks = list(available)
            preferred = "Milk Coffee" if "Milk Coffee" in available else drinks[0]
            history = [drinks[0], preferred, preferred, preferred]
            con.executemany("INSERT INTO orders(profile_id,beverage) VALUES (?,?)",
                            [(profile, name) for name in history])
            con.execute("INSERT INTO metadata VALUES ('demo_seeded','yes')")
