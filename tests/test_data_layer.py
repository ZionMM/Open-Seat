"""Tests for src/data_layer.py and the sample data that uses it."""

import sqlite3
from contextlib import closing
from datetime import datetime, timedelta

import pytest

from src.data_layer import (
    add_hangout,
    count_hangouts,
    create_tables,
    get_upcoming_hangouts,
    join_hangout,
)
from src.sample_data import SAMPLE_HANGOUTS, load_samples


@pytest.fixture
def database(tmp_path):
    # tmp_path is a new temporary folder for each test.
    path = tmp_path / "test.db"
    create_tables(path)
    return path


def add_test_hangout(database, title, days_from_now, max_spots=5):
    add_hangout(
        database,
        title=title,
        starts_at=datetime.now() + timedelta(days=days_from_now),
        place="Lounge",
        max_spots=max_spots,
        host="Sam",
        what_to_expect="Snacks",
        category="food",
    )


def test_upcoming_hangouts_are_soonest_first(database):
    # Added out of order on purpose, so the function has to sort them.
    add_test_hangout(database, "Later", days_from_now=9)
    add_test_hangout(database, "Soon", days_from_now=1)
    add_test_hangout(database, "Middle", days_from_now=4)

    titles = [hangout["title"] for hangout in get_upcoming_hangouts(database)]

    assert titles == ["Soon", "Middle", "Later"]


def test_past_hangouts_are_left_out(database):
    add_test_hangout(database, "Yesterday", days_from_now=-1)
    add_test_hangout(database, "Tomorrow", days_from_now=1)

    titles = [hangout["title"] for hangout in get_upcoming_hangouts(database)]

    assert titles == ["Tomorrow"]


def test_loading_samples_twice_adds_no_duplicates(database):
    assert load_samples(database) == len(SAMPLE_HANGOUTS)
    assert load_samples(database) == 0
    assert count_hangouts(database) == len(SAMPLE_HANGOUTS)


def test_joining_takes_one_spot(database):
    add_test_hangout(database, "Chess", days_from_now=1, max_spots=5)
    hangout_id = get_upcoming_hangouts(database)[0]["id"]

    assert join_hangout(database, hangout_id, "Sam", "Fall 2026") == "joined"
    assert get_upcoming_hangouts(database)[0]["spots_left"] == 4


def test_full_hangout_cannot_be_joined(database):
    add_test_hangout(database, "Chess", days_from_now=1, max_spots=1)
    hangout_id = get_upcoming_hangouts(database)[0]["id"]

    assert join_hangout(database, hangout_id, "Sam", "Fall 2026") == "joined"
    assert join_hangout(database, hangout_id, "Ana", "Fall 2026") == "full"
    assert get_upcoming_hangouts(database)[0]["spots_left"] == 0


def test_same_name_and_cohort_cannot_join_twice(database):
    add_test_hangout(database, "Chess", days_from_now=1)
    hangout_id = get_upcoming_hangouts(database)[0]["id"]

    assert join_hangout(database, hangout_id, "Sam", "Fall 2026") == "joined"
    # Different capital letters still count as the same person.
    assert join_hangout(database, hangout_id, "sam", "FALL 2026") == "duplicate"
    # The same first name in another cohort is a different person.
    assert join_hangout(database, hangout_id, "Sam", "Spring 2026") == "joined"


def test_past_or_missing_hangout_cannot_be_joined(database):
    add_test_hangout(database, "Yesterday", days_from_now=-1)

    assert join_hangout(database, 1, "Sam", "Fall 2026") == "closed"
    assert join_hangout(database, 999, "Sam", "Fall 2026") == "closed"


def test_category_is_saved(database):
    add_test_hangout(database, "Lunch", days_from_now=1)

    assert get_upcoming_hangouts(database)[0]["category"] == "food"


def test_old_database_gets_categories_and_keeps_its_data(tmp_path):
    # Build a database the way it looked before categories existed.
    path = tmp_path / "old.db"
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute(
            """
            CREATE TABLE hangouts (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                starts_at TEXT NOT NULL,
                place TEXT NOT NULL,
                max_spots INTEGER NOT NULL,
                host TEXT NOT NULL,
                what_to_expect TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            INSERT INTO hangouts
            VALUES (7, 'Chess', '2999-01-05T18:00', 'Lounge', 5, 'Sam', 'Fun')
            """
        )
        connection.execute(
            """
            CREATE TABLE joins (
                id INTEGER PRIMARY KEY,
                hangout_id INTEGER,
                first_name TEXT,
                cohort TEXT
            )
            """
        )
        connection.execute("INSERT INTO joins VALUES (1, 7, 'Ana', 'A')")

    create_tables(path)
    create_tables(path)  # Starting the app again must not cause an error.

    [hangout] = get_upcoming_hangouts(path)
    assert hangout["id"] == 7
    assert hangout["title"] == "Chess"
    assert hangout["category"] == "other"
    assert hangout["spots_left"] == 4  # The join is still there.
