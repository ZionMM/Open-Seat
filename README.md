# Open Seat

A small scale web app that helps Marcy fellows meet people outside their cohort through casual hangouts.

## Stakeholder & Business Problem

**Who it's for:** Marcy fellows who want to meet people outside their own cohort.

**The problem:** Established friend groups, awkward first conversations and fear of being judged make it hard for fellows to connect across cohorts.

**Why it matters:** Fellows miss out on friendships, help, and the community side of Marcy.

**What I learned from users or stakeholders:** I talked to fellows in two SWE classes and a Data Analytics class. They described established friend groups, awkward in-person conversations and a fear of being judged, so I built open hangouts that are easy to join and help hosts welcome newcomers.

---

## Methodology

**Approach:** Fellows browse upcoming hangouts, join one, or host their own. A Flask app saves everything in SQLite, and Gemini can suggest a title and "What to expect" note.

**Steps:**
1. Talked to fellows in two SWE classes and a Data Analytics class, then defined the problem in one sentence.
2. Chose the core features (see, host and join hangouts) and left out accounts and chat.
3. Documented the features, form rules and working rules in `CLAUDE.md`.
4. Built features on separate branches with Claude Code, reviewing its plans first and merging through pull requests.
5. Reviewed and tested the code, then added missing length limits and replaced the cohort text box with a dropdown.
6. Created a mockup and redesigned the app to match it, with light and dark modes.

    
**Tools and data:**
| Tool, library or data source | What I used it for |
|---|---|
| Python, Flask | The web app |
| SQLite | Saving hangouts and joins |
| HTML, CSS, JavaScript | Pages, themes and pop-ups |
| Gemini (google-genai) | "Help me host" suggestions|
| pytest | Testing |
| Claude chat, Claude Code | Planning, building and review|
| Sample data (`src/sample_data.py`) | 4 made-up hangouts I used to fill the app for demos |

**Key decisions and trade-offs:**
| Decision | What I chose | What I didn't choose, and why |
|---|---|---|
| [e.g., What to build first] | [e.g., Question matching] | [e.g., Chat and events: users asked for help most] |
| [e.g., Storage] | [e.g., SQLite] | [e.g., Postgres: more setup than this size needs] |

---

## Takeaways

- **Stakeholder / End User Impact**
  - [Finding or outcome 1, with a number if you have one, e.g., "Matched 12 questions to fellows in other cohorts in the first week"]
  - [Finding or outcome 2]
  - [Recommendation or next action for them]
  - [How you know: tests, results or user feedback. See [Testing & Verification](#testing--verification).]
- **Limitations**
  - [What it doesn't do yet]
  - [What you haven't tested or verified]
  - [What you suspect but haven't confirmed, e.g., "may slow down past a few hundred users; not load-tested"]
- **Next Steps**
  - [The first thing you'd do next, and why that first]
  - [The second thing]

---

## How to Run

**Requirements:** Python [3.11+] ([JavaScript projects: Node 20+; replace these steps with your `npm` steps])

```bash
# 1. Clone the repo
git clone https://github.com/[YOUR-USERNAME]/[YOUR-REPO-NAME].git
cd [YOUR-REPO-NAME]

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your API keys (only if your project calls an AI model)
cp .env.example .env              # then paste your key into .env; never commit it

# 5. Run the project
[e.g., python src/main.py  |  jupyter notebook analysis/  |  uvicorn src.app:app --reload]

# 6. Run the tests
pytest
```

---

## Testing & Verification

> - **SWE:** test functions and endpoints with normal input, bad input and edge cases (empty, missing, duplicate, very large).
> - **DA:** test your data and results: row counts, no unexpected missing values, valid ranges, no duplicate IDs, totals that match the source, a hand-checked calculation.

| What I checked | How (test or inspection) | Why it matters |
|---|---|---|
| [e.g., Empty input returns an error, not a crash] | [Test: `tests/test_app.py::test_empty_input`] | [Users will submit blank forms] |
| [e.g., No duplicate fellow IDs after cleaning] | [Test: `tests/test_data.py::test_no_duplicate_ids`] | [Duplicates would double-count people] |
| [e.g., Summary numbers match the raw file for one day] | [Inspection: compared by hand] | [Proves the grouping logic is right] |

**What isn't tested yet:** [Be honest. Interviewers respect this.]

---

## AI Use Throughout the Project

**Tools and models:** [e.g., Claude Code with Sonnet for building; Opus for planning; ChatGPT for a second opinion on one bug]

**How I worked with AI:** [2–3 sentences. Full workflow: [`ai/workflow.md`](ai/workflow.md)]

**Why these tools:** [1–2 sentences. Full comparison: [`ai/model-comparison.md`](ai/model-comparison.md)]

**What AI got wrong, and how I caught it:** [One specific example. More in [`ai/validation.md`](ai/validation.md)]

**What I wrote or decided myself:** [The parts you own: the problem, the design, key decisions, specific code or analysis]

---

## Repo Structure

### SWE Fellow

```
[YOUR-REPO-NAME]/
├── README.md
├── LICENSE
├── requirements.txt       # Python packages (JS: package.json instead)
├── .env.example           # Names of the secrets your project needs, no real values
├── .gitignore
├── pytest.ini
├── ai/                    # workflow.md, model-comparison.md, validation.md, images/
├── src/
│   ├── main.py            # [Entry point: starts the app or CLI]
│   ├── routes.py          # [API endpoints, if it's a web app]
│   ├── data_layer.py      # [Everything that reads or writes the database or files]
│   └── [other_module].py  # [e.g., matcher.py, ai_client.py]
└── tests/
    ├── test_routes.py
    └── test_data_layer.py
```

> **Folders**
> - Put application code in `src/`, split into **modules with one job each**: `main.py` (starts the app), `routes.py` or `api/` (endpoints), `data_layer.py` or `db.py` (reads and writes data), `models.py` (data shapes), plus modules for your features (`matcher.py`, `ai_client.py`).
> - Keep the code that calls an AI model in its own module (for example `ai_client.py`) so you can swap models or fake it in tests.
> - `tests/` mirrors `src/`: one test file per module (`test_data_layer.py` tests `data_layer.py`).
> - Delete `data/` and `analysis/` if you didn't use them. Building in JavaScript? Use `package.json`, keep code in `src/`, and use Vitest or Jest.
>
> **Be ready to explain in an interview**
> - **The request flow:** what happens from a user's click to the database and back, naming the module at each step.
> - **Why you split the code this way:** what each module owns, and one design decision with the alternative you didn't choose.
> - **Errors and failure:** what happens with bad input, a missing record, or an AI or API call that fails or times out.
> - **Config and secrets:** why keys live in `.env`, never in the code.
> - **Tests:** which module each test covers, one edge case, and a test that caught a real bug.
> - **One AI-written function**, explained line by line in your own words.

### DA Fellow

```
[YOUR-REPO-NAME]/
├── README.md
├── LICENSE
├── requirements.txt       # pandas, matplotlib, jupyter, pytest...
├── .gitignore
├── pytest.ini
├── ai/                    # workflow.md, model-comparison.md, validation.md, images/
├── data/
│   ├── README.md          # Source, date pulled, data dictionary, cleaning steps
│   ├── raw/               # Original files, never edited by hand
│   └── processed/         # Cleaned files, created by your code
├── analysis/
│   ├── 01_clean.ipynb     # [or 01_clean.py]
│   ├── 02_explore.ipynb
│   ├── 03_findings.ipynb
│   └── charts/            # Final charts used in Takeaways
└── tests/
    └── test_data.py       # Checks on your data and results
```

> **Folders**
> - Work in **notebooks (`.ipynb`) or scripts (`.py`)** in `analysis/`, numbered in the order they run. You don't need a `src/` folder; delete it unless you move reusable cleaning or calculation functions there so your notebooks and tests can import them.
> - `data/raw/` holds the original files untouched; `data/processed/` holds what your code produces, so anyone can recreate it. Fill in `data/README.md` with the source and a data dictionary.
> - SQL work? Add a `sql/` folder with one `.sql` file per query, numbered like your notebooks.
> - Restart and run every notebook top to bottom before you commit, so outputs match the code.
>
> **Be ready to explain in an interview**
> - **The stakeholder and the decision:** who uses your findings and what they'll do differently.
> - **The data:** where it came from, how many rows, what one row represents (the grain), and what was messy.
> - **Cleaning choices:** what you removed, filled or changed, and why, including what you did with missing values and duplicates.
> - **How you checked the numbers:** row counts before and after cleaning, a total matched to the source, one calculation checked by hand, and the tests in `tests/`.
> - **Charts:** why that chart type, and what someone should notice first.
> - **Confidence and limits:** what the data can't tell you, and correlation vs. causation where it matters.
> - **One AI-written query or function**, explained step by step in your own words.

---

## Author

**Zion McLeod** · [LinkedIn](www.linkedin.com/in/zionmmcleod)

Built as part of The Marcy Lab School Fellowship. Licensed under the [MIT License](LICENSE).
