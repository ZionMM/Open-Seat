"""Sample data: made-up hangouts for trying out the app.

Load them from the project's main folder with:  python3 -m src.sample_data
"""

from datetime import datetime, timedelta

from src.data_layer import (
    DEFAULT_DATABASE,
    add_hangout,
    count_hangouts,
    create_tables,
)

# To add an example, copy a block and change the values. Use invented names.
SAMPLE_HANGOUTS = [
    {
        "title": "Board Game Night",
        "category": "games",
        "days_from_now": 3,
        "hour": 18,
        "place": "Student lounge",
        "max_spots": 6,
        "host": "Maya",
        "what_to_expect": "Easy games, no experience needed. Come solo!",
    },
    {
        "title": "Quiet Study Hour",
        "category": "study",
        "days_from_now": 1,
        "hour": 16,
        "place": "Library, second floor",
        "max_spots": 4,
        "host": "Andre",
        "what_to_expect": "Bring your own work. We study, then chat for 10 minutes.",
    },
    {
        "title": "Taco Lunch",
        "category": "food",
        "days_from_now": 5,
        "hour": 12,
        "place": "Front entrance",
        "max_spots": 8,
        "host": "Priya",
        "what_to_expect": "We walk to a taco spot together. Everyone pays for their own food.",
    },
    {
        "title": "Sunset Walk",
        "category": "other",
        "days_from_now": 8,
        "hour": 17,
        "place": "Park main gate",
        "max_spots": 10,
        "host": "Leo",
        "what_to_expect": "A slow 30-minute walk with easy conversation starters.",
    },
]


def load_samples(database):
    """Add the sample hangouts to an empty database. Return how many were added."""
    create_tables(database)
    if count_hangouts(database) > 0:
        return 0

    for sample in SAMPLE_HANGOUTS:
        day = datetime.now() + timedelta(days=sample["days_from_now"])
        add_hangout(
            database,
            title=sample["title"],
            starts_at=day.replace(hour=sample["hour"], minute=0),
            place=sample["place"],
            max_spots=sample["max_spots"],
            host=sample["host"],
            what_to_expect=sample["what_to_expect"],
            category=sample["category"],
        )
    return len(SAMPLE_HANGOUTS)


if __name__ == "__main__":
    added = load_samples(DEFAULT_DATABASE)
    if added:
        print(f"Added {added} sample hangouts.")
    else:
        print("Nothing added: the database already has hangouts.")
