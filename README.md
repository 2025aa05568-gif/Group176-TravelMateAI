# TravelMate AI — Group 176
**BITS Pilani WILP | Conversational AI | Assignment 1 — Phase I**

A Streamlit-based, task-oriented conversational travel itinerary planner. The prototype creates day-wise Bengaluru itineraries from a fixed synthetic attraction catalogue, subject to travel dates, selected interests, budget and attraction opening hours.

## Features
- Streamlit interface with trip setup controls and conversational chat.
- Fixed synthetic attraction catalogue in `data/attractions.json`.
- Rule-based extraction of budget, interests, ISO-format date-range corrections and traveller count from follow-up messages.
- Session-state context across chat turns.
- Day-wise scheduling with opening-hour checks, estimated ticket costs, meals and local transport.
- Confirmation step that writes a local mock confirmation record (`output/confirmed_itinerary.json`).
- Eight automated unit tests.

## Requirements
- Python 3.10 or newer (developed for compatibility with Python 3.13).
- pip.

## Setup (Windows PowerShell)
```powershell
cd path\to\Group176_TravelMateAI
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

## Run the application
```powershell
py -m streamlit run app.py
```
Streamlit prints a local URL (usually `http://localhost:8501`). Open it in a browser.

## Run tests
```powershell
py -m unittest test_planner.py -v
```

## Example interaction
1. In the sidebar, choose a date range, total budget, traveller count and interests.
2. Select **Generate itinerary**.
3. Review each day's attractions, timings and estimated cost.
4. In chat, try:
   - `Change budget to 15000`
   - `I prefer nature and food`
   - `Change dates to 2027-02-10 to 2027-02-12`
   - `4 travellers`
5. Review the regenerated plan and select **Confirm and save this itinerary**.
6. Download the mock confirmation JSON if required.

## Architecture
```mermaid
flowchart TD
    U[User] --> UI[Streamlit UI]
    UI --> P[Trip preferences + chat message]
    P --> E[Rule-based entity and correction extraction]
    E --> S[Session-state dialogue context]
    S --> V[Input validation]
    V --> C[Itinerary planner]
    D[(Synthetic attraction JSON)] --> C
    C --> R[Budget and opening-hour constrained schedule]
    R --> UI
    UI -->|User confirmation| W[Mock confirmation writer]
    W --> O[(confirmed_itinerary.json)]
```

## Design decisions
| Concern | Phase I choice | Reason |
|---|---|---|
| UI | Streamlit | Fast, reproducible interactive Python interface |
| Dialogue handling | Rule-based extraction + session state | Transparent, testable, no API credentials |
| Data | Local synthetic JSON | Meets assignment requirement for synthetic/mock data |
| Scheduling | Deterministic greedy scheduler | Easy to explain and reproduce |
| Write action | Local JSON confirmation | Demonstrates explicit confirmation and verifiable outcome |
| Tests | Python `unittest` | Built-in test runner; no extra test dependency |

## Important scope and limitations
- The catalogue is synthetic and limited to Bengaluru sample attractions; prices and hours are not live or authoritative.
- Chat extraction supports a documented set of corrections, not unrestricted natural-language understanding.
- Dates in chat corrections must use `YYYY-MM-DD to YYYY-MM-DD`; use the sidebar for initial setup.
- Travel time is represented by a simple fixed buffer rather than live routing.
- The confirmation is a local mock write; there is no external reservation, payment or booking.
- No external LLM or live search is used in this Phase I baseline.

## Repository submission checklist
- [ ] Add all four members' names and registration numbers to the report.
- [ ] Each member owns and commits a meaningful module; do not fabricate commit history.
- [ ] Run the application and capture genuine screenshots.
- [ ] Run the unit tests and paste the actual terminal output into the report.
- [ ] Demonstrate five scenarios and at least two negative/edge cases.
- [ ] Record a 12–20 minute Microsoft Stream screen-and-voice demo with all four members.
- [ ] Add the GitHub and Stream links to the report.
- [ ] Tag the verified submission commit as `assignment-1`.

## Suggested scenario coverage
1. Generate a two-day nature/history itinerary within budget.
2. Ask for a different interest set and verify the plan is regenerated.
3. Change the date range in chat using ISO dates.
4. Increase the budget and verify the estimate is recalculated.
5. Confirm the itinerary and inspect the saved JSON.
6. Negative: end date before start date.
7. Negative: trip longer than seven days or unsupported/empty interest selection.

## AI assistance disclosure
Generative AI assistance was used to help draft and review portions of the initial code and documentation. The group must review, understand, test, adapt and acknowledge the final assistance accurately in its submitted report. Each member is responsible for explaining the code they claim.
