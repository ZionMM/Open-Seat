"""AI client: the only file that talks to Gemini."""

import json
import logging

from google import genai
from google.genai import types

MODEL = "gemini-3.5-flash-lite"
TIMEOUT_MS = 30_000  # The package counts in milliseconds: this is 30 seconds.

INSTRUCTIONS = """You help students at a coding school host small, friendly hangouts
for people who don't know each other yet. Turn the host's rough idea into:
- title: short and inviting, at most 60 characters.
- what_to_expect: a one-sentence welcome note, then a simple plan in two or
  three short sentences. At most 400 characters in total.
Use plain, warm words. Don't make up a date, time, place, price or person's name."""

# Tells Gemini to answer with exactly these two pieces of text.
ANSWER_SHAPE = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "what_to_expect": {"type": "string"},
    },
    "required": ["title", "what_to_expect"],
}

logger = logging.getLogger(__name__)


class SuggestionError(Exception):
    """Gemini couldn't give a usable suggestion."""


def suggest_hangout(idea, api_key, title_limit, what_to_expect_limit):
    """Ask Gemini to turn an idea into a title and "What to expect".

    Only the idea is sent. Raises SuggestionError if anything goes wrong.
    """
    if not api_key:
        logger.warning("Help me host: GEMINI_API_KEY is missing from .env")
        raise SuggestionError

    try:
        answer = json.loads(ask_gemini(idea, api_key))
        title = answer["title"].strip()
        what_to_expect = answer["what_to_expect"].strip()
    # Many things can fail here: the internet, the key, the daily limit, or an
    # answer in the wrong shape. The page treats them all the same way.
    except Exception as error:
        # Log the kind of problem for the developer, but never the idea or key.
        code = getattr(error, "code", "none")
        logger.warning("Help me host: %s (code: %s)", type(error).__name__, code)
        raise SuggestionError from error

    if not 1 <= len(title) <= title_limit:
        raise SuggestionError
    if not 1 <= len(what_to_expect) <= what_to_expect_limit:
        raise SuggestionError
    return {"title": title, "what_to_expect": what_to_expect}


def ask_gemini(idea, api_key):
    """Send the idea to Gemini and return its answer as JSON text."""
    options = types.HttpOptions(
        timeout=TIMEOUT_MS,
        retry_options=types.HttpRetryOptions(attempts=1),  # Try only once.
    )
    with genai.Client(api_key=api_key, http_options=options) as client:
        response = client.models.generate_content(
            model=MODEL,
            contents=idea,
            config=types.GenerateContentConfig(
                system_instruction=INSTRUCTIONS,
                response_mime_type="application/json",
                response_json_schema=ANSWER_SHAPE,
                # A short writing task doesn't need long thinking, which is slow.
                thinking_config=types.ThinkingConfig(thinking_level="LOW"),
            ),
        )
    return response.text
