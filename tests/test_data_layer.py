"""Tests for src/data_layer.py and the sample data that uses it."""

from datetime import datetime, timedelta

import pytest

from src.data_layer import (
    add_hangout,
    count_hangouts,
    create_tables,
    get_upcoming_hangouts,
)
from src.sample_data import SAMPLE_HANGOUTS, load_samples


@pytest.fixture
def database(tmp_path):
    # tmp_path is a new temporary folder for each test.
    path = tmp_path / "test.db"
    create_tables(path)
    return path


def add_test_hangout(database, title, days_from_now):
    add_hangout(
        database,
        title=title,
        starts_at=datetime.now() + timedelta(days=days_from_now),
        place="Lounge",
        max_spots=5,
        host="Sam",
        what_to_expect="Snacks",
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
