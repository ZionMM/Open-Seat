# Open Seat

## Problem
Marcy fellows want to meet people outside their cohort, but existing
friend groups and awkwardness make it hard to start.

## Must-have features (in build order)
1. See upcoming hangouts: title, time, place, spots left, host, "What to expect"
2. Host a hangout, rejecting bad input
3. Join a hangout with first name and cohort, blocking joins when full
4. "Help me host": AI suggests a title, plan and welcome note the user can edit
5. Category tags and filter: games, study, food, other
6. My hangouts: show the hangouts this browser joined, marked "Joined"

## Not included
Accounts, chat, comments, homework Q&A, profiles, notifications,
editing or deleting events.

## Stack
Python, Flask, SQLite, HTML/CSS, pytest, python-dotenv. Gemini
(google-genai package) for feature 4.

## Structure
- src/main.py: starts the app
- src/routes.py: pages and forms
- src/data_layer.py: all data reading and writing
- src/ai_client.py: AI calls
- src/templates/ and src/static/: HTML and CSS
- tests/: one test file per module

## Design
Mobile-friendly, simple, easy to read. Rounded corners, 3px borders.
Fonts: Fredoka for headings and buttons, Inter for text.

| Role | Light | Dark |
|---|---|---|
| Background | #f5f2ff | #17132f |
| Cards, header, pop-up | #ffffff | #231d47 |
| Text | #221b4b | #f4f1ff |
| Borders | #221b4b | #8f86d9 |
| Banner, top of pop-up | #ffe58a | #322a66 |
| Buttons, seat dots | #4b3fd1 | #b9b0ff |
| Text on buttons | #ffffff | #17132f |

- Card tops rotate through #cde7ff, #ffd3bf, #bff0dc and #f6ccf0, always with
  #221b4b text, in both themes.
- Main actions are filled buttons. Other buttons are outlined.
- Cards show one dot per open seat (at most 10) plus the number in text.
- Define colors once as CSS variables.
- Follow the device's light/dark setting by default.
- Add a toggle button that remembers the user's choice.
- Never rely on color alone to show meaning.

## Rules for data and forms
- All host and join fields are required.
- Event date/time must be in the future.
- Max spots must be a whole number of 1 or more.
- The same first name and cohort can't join a hangout twice.
- Show a friendly error message and keep what the user typed.
- Collect only first name and cohort. Never send names to the AI.
- Remember joins in a permanent Flask session (a signed cookie). Save only
  hangout IDs in it, never names or cohorts.
- Send only the "Your idea" text to the AI, nothing else from the form.
- Limits: idea 200 characters, title 80, place 80, names 30, "What to expect"
  500. Check them on the server and in the HTML.
- Cohort is a dropdown. The choices are the COHORTS list in src/routes.py, and
  the server rejects anything else.
- If the AI call fails, the host form must still work.

## How to work with me
- I'm a Python learner. Explain changes in plain words.
- Show a plan and wait for my OK before editing.
- Build one small feature at a time, with a test.
- Don't add a package, file or feature I didn't ask for without asking.
- Run the tests before saying something is done, and tell me the result.
- Tell me how to check the change in the browser.
- If something is unclear, ask instead of guessing.
- Don't commit or push unless I ask.
- Never commit .env or put secrets in code.
- Tests must work without .env: pass create_app() a fake secret_key.
- Tests must never call the real Gemini: use a fake client.

## Commands
- Set up: python3 -m venv .venv && source .venv/bin/activate
- Install: pip install -r requirements.txt
- Secrets: cp .env.example .env, then set SECRET_KEY (the app needs it to start)
- Run: python3 -m src.main
- Test: python3 -m pytest