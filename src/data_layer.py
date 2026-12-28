"""Data layer: everything that reads or writes the database or files."""

import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

# The database file sits in the project's main folder. Git ignores *.db files.
DEFAULT_DATABASE = Path(__file__).resolve().parent.parent / "open_seat.db"


def connect(database):
    """Open the database. Rows can be read by column name, like row["title"]."""
    connection = sqlite3.connect(database)
    connection.row_factory = sqlite3.Row
    return connection


def create_tables(database):
    """Create the tables if they don't exist yet."""
    with closing(connect(database)) as connection, connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS hangouts (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                starts_at TEXT NOT NULL,
                place TEXT NOT NULL,
                max_spots INTEGER NOT NULL,
                host TEXT NOT NULL,
                what_to_expect TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'other'
            )
            """
        )
        # Databases made before categories existed don't have that column yet.
        # Adding it keeps every saved hangout and labels it "other".
        columns = connection.execute("PRAGMA table_info(hangouts)").fetchall()
        if "category" not in [column["name"] for column in columns]:
            connection.execute(
                "ALTER TABLE hangouts ADD COLUMN category TEXT NOT NULL DEFAULT 'other'"
            )
        # NOCASE ignores capital letters, so "sam" and "Sam" count as the same.
        # UNIQUE stops the same first name and cohort joining a hangout twice.
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS joins (
                id INTEGER PRIMARY KEY,
                hangout_id INTEGER NOT NULL REFERENCES hangouts (id),
                first_name TEXT NOT NULL COLLATE NOCASE,
                cohort TEXT NOT NULL COLLATE NOCASE,
                UNIQUE (hangout_id, first_name, cohort)
            )
            """
        )


def add_hangout(
    database, title, starts_at, place, max_spots, host, what_to_expect, category
):
    """Save one hangout. starts_at is a datetime."""
    with closing(connect(database)) as connection, connection:
        # The ? marks keep user text separate from the SQL, so it can't run as SQL.
        connection.execute(
            """
            INSERT INTO hangouts
                (title, starts_at, place, max_spots, host, what_to_expect, category)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title,
                to_text(starts_at),
                place,
                max_spots,
                host,
                what_to_expect,
                category,
            ),
        )


def count_hangouts(database):
    """Return how many hangouts are saved, including past ones."""
    with closing(connect(database)) as connection:
        return connection.execute("SELECT COUNT(*) FROM hangouts").fetchone()[0]


def get_upcoming_hangouts(database):
    """Return hangouts that haven't started yet, soonest first."""
    with closing(connect(database)) as connection:
        rows = connection.execute(
            """
            SELECT *, max_spots - (
                SELECT COUNT(*) FROM joins WHERE joins.hangout_id = hangouts.id
            ) AS spots_left
            FROM hangouts
            WHERE starts_at > ?
            ORDER BY starts_at
            """,
            (to_text(datetime.now()),),
        ).fetchall()

    hangouts = []
    for row in rows:
        hangout = dict(row)
        hangout["starts_at"] = datetime.fromisoformat(row["starts_at"])
        hangouts.append(hangout)
    return hangouts


def join_hangout(database, hangout_id, first_name, cohort):
    """Try to join a hangout. Return "joined", "duplicate", "full" or "closed".

    "closed" means the hangout has started or doesn't exist.
    """
    with closing(connect(database)) as connection, connection:
        # Only one person can join at a time, so two people clicking at the
        # same moment can't both take the last spot.
        connection.execute("BEGIN IMMEDIATE")

        hangout = connection.execute(
            "SELECT max_spots FROM hangouts WHERE id = ? AND starts_at > ?",
            (hangout_id, to_text(datetime.now())),
        ).fetchone()
        if hangout is None:
            return "closed"

        already_joined = connection.execute(
            "SELECT 1 FROM joins WHERE hangout_id = ? AND first_name = ? AND cohort = ?",
            (hangout_id, first_name, cohort),
        ).fetchone()
        if already_joined:
            return "duplicate"

        taken = connection.execute(
            "SELECT COUNT(*) FROM joins WHERE hangout_id = ?", (hangout_id,)
        ).fetchone()[0]
        if taken >= hangout["max_spots"]:
            return "full"

        connection.execute(
            "INSERT INTO joins (hangout_id, first_name, cohort) VALUES (?, ?, ?)",
            (hangout_id, first_name, cohort),
        )
        return "joined"


def to_text(moment):
    """Turn a datetime into text like 2027-01-05T18:00, which sorts by date."""
    return moment.isoformat(timespec="minutes")
