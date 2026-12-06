"""Deterministic, stateful itinerary planning logic for the Group 176 demo."""
from __future__ import annotations
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

DEFAULT_DATA = Path(__file__).parent / "data" / "attractions.json"
INTERESTS = {"nature", "history", "science", "culture", "wildlife", "adventure", "shopping", "art", "food"}

class PlannerError(ValueError):
    pass

class ItineraryPlanner:
    def __init__(self, data_path: str | Path = DEFAULT_DATA):
        self.data_path = Path(data_path)
        self.attractions = self._load_attractions()

    def _load_attractions(self) -> list[dict[str, Any]]:
        if not self.data_path.exists():
            raise FileNotFoundError(f"Attraction dataset not found: {self.data_path}")
        with self.data_path.open(encoding="utf-8") as f:
            rows = json.load(f)
        if not isinstance(rows, list) or not rows:
            raise PlannerError("The attraction dataset must be a non-empty JSON list.")
        for row in rows:
            for key in ("id", "name", "category", "open", "close", "visit_hours", "ticket_per_person"):
                if key not in row:
                    raise PlannerError(f"Attraction record is missing '{key}'.")
            datetime.strptime(row["open"], "%H:%M")
            datetime.strptime(row["close"], "%H:%M")
        return rows

    def validate_trip(self, start: date, end: date, budget: float, people: int) -> None:
        if end < start:
            raise PlannerError("The end date must be on or after the start date.")
        if (end - start).days > 6:
            raise PlannerError("For this Phase I demo, a trip can be at most 7 days.")
        if budget <= 0:
            raise PlannerError("Budget must be greater than zero.")
        if people < 1 or people > 10:
            raise PlannerError("Travellers must be between 1 and 10.")

    def build_itinerary(self, start: date, end: date, budget: float,
                        interests: list[str] | None = None, people: int = 1) -> dict[str, Any]:
        self.validate_trip(start, end, budget, people)
        chosen = {x.lower() for x in (interests or []) if x.lower() in INTERESTS}
        candidates = [a for a in self.attractions if not chosen or a["category"] in chosen]
        if not candidates:
            raise PlannerError("No attractions match those interests. Try another interest.")
        days_count = (end - start).days + 1
        # Spread the attractions across days, prioritising category matches and lower ticket cost.
        candidates.sort(key=lambda a: (a["ticket_per_person"], a["name"]))
        # Rotate the list so a multi-day trip does not repeat attractions.
        daily_fixed_cost = 300 * people + 350 * people  # local transport + meals estimate
        remaining = float(budget)
        days = []
        cursor = 0
        for day_index in range(days_count):
            current_date = start + timedelta(days=day_index)
            current_time = 9 * 60
            items = []
            day_ticket_total = 0
            while len(items) < 3 and cursor < len(candidates):
                attraction = candidates[cursor]
                cursor += 1
                open_min = self._minutes(attraction["open"])
                close_min = self._minutes(attraction["close"])
                duration = int(float(attraction["visit_hours"]) * 60)
                start_min = max(current_time, open_min)
                end_min = start_min + duration
                ticket_total = int(attraction["ticket_per_person"]) * people
                # Leave a 30-minute travel buffer between visits and preserve opening hours.
                if end_min > close_min or start_min >= close_min:
                    continue
                if daily_fixed_cost + day_ticket_total + ticket_total > remaining:
                    continue
                items.append({
                    "id": attraction["id"], "name": attraction["name"],
                    "category": attraction["category"], "area": attraction.get("area", ""),
                    "start": self._clock(start_min), "end": self._clock(end_min),
                    "open": attraction["open"], "close": attraction["close"],
                    "ticket_cost": ticket_total, "description": attraction.get("description", "")
                })
                day_ticket_total += ticket_total
                current_time = end_min + 30
            day_cost = (daily_fixed_cost + day_ticket_total) if items else 0
            remaining -= day_cost
            days.append({
                "date": current_date.isoformat(), "attractions": items,
                "estimated_cost": day_cost,
                "note": "Includes estimated meals and local transport; attraction tickets are based on the synthetic catalogue."
            })
        total = sum(d["estimated_cost"] for d in days)
        scheduled = sum(len(d["attractions"]) for d in days)
        return {
            "destination": "Bengaluru, India", "start_date": start.isoformat(),
            "end_date": end.isoformat(), "budget": float(budget), "travellers": people,
            "interests": sorted(chosen) if chosen else ["all"],
            "days": days, "estimated_total": total, "remaining_budget": float(budget) - total,
            "attractions_scheduled": scheduled,
            "warnings": (["Some days have fewer than three attractions because of opening hours, budget, or catalogue limits."]
                         if any(len(d["attractions"]) < 3 for d in days) else [])
        }

    @staticmethod
    def _minutes(value: str) -> int:
        h, m = map(int, value.split(":"))
        return h * 60 + m

    @staticmethod
    def _clock(value: int) -> str:
        return f"{value // 60:02d}:{value % 60:02d}"

    def apply_chat_update(self, message: str, prefs: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
        """Extract supported corrections from a free-text chat message."""
        updated = dict(prefs)
        changes: list[str] = []
        text = message.strip()
        low = text.lower()

        budget_match = re.search(r"(?:budget|spend|cost)\D{0,18}(?:₹|rs\.?|inr)?\s*([\d,]+)", low)
        if budget_match:
            updated["budget"] = float(budget_match.group(1).replace(",", ""))
            changes.append(f"budget updated to ₹{updated['budget']:,.0f}")

        # Accept explicit ISO dates: 'dates 2026-12-10 to 2026-12-12'.
        date_match = re.search(r"(20\d{2}-\d{2}-\d{2})\s*(?:to|until|-)\s*(20\d{2}-\d{2}-\d{2})", low)
        if date_match:
            try:
                updated["start_date"] = date.fromisoformat(date_match.group(1))
                updated["end_date"] = date.fromisoformat(date_match.group(2))
                changes.append(f"travel dates updated to {updated['start_date']} through {updated['end_date']}")
            except ValueError:
                changes.append("date format was recognised, but one of the dates is invalid")

        # Duration is inclusive of the start date; explicit date ranges take precedence.
        duration_match = re.search(r"\b(\d+)\s*[- ]?\s*days?\b", low)
        if duration_match and not date_match:
            duration = int(duration_match.group(1))
            if not 1 <= duration <= 7:
                raise PlannerError("Trip duration must be between 1 and 7 days.")
            updated["end_date"] = updated["start_date"] + timedelta(days=duration - 1)
            changes.append(f"trip duration updated to {duration} day(s)")

        interest_terms = {i for i in INTERESTS if re.search(r"\b" + re.escape(i) + r"\b", low)}
        if interest_terms and any(word in low for word in ("interest", "prefer", "focus", "like", "instead", "change")):
            updated["interests"] = sorted(interest_terms)
            changes.append("interests updated to " + ", ".join(sorted(interest_terms)))

        people_match = re.search(r"(\d+)\s*(?:people|travellers|travelers|persons)", low)
        if people_match:
            updated["people"] = int(people_match.group(1))
            changes.append(f"traveller count updated to {updated['people']}")

        if any(word in low for word in ("all attractions", "all interests", "no preference")):
            updated["interests"] = []
            changes.append("interest filter cleared")

        return updated, changes

    def confirm_itinerary(self, itinerary: dict[str, Any], output_dir: str | Path = "output") -> Path:
        """Mock write action: persist the user-confirmed itinerary as a JSON booking record."""
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        record = dict(itinerary)
        record["status"] = "CONFIRMED_DEMO"
        record["confirmation_id"] = "TM-" + datetime.now().strftime("%Y%m%d%H%M%S")
        path = out / "confirmed_itinerary.json"
        path.write_text(json.dumps(record, indent=2), encoding="utf-8")
        return path
