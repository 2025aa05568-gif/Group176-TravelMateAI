import tempfile
import unittest
from datetime import date
from pathlib import Path
from planner import ItineraryPlanner, PlannerError

class PlannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.planner = ItineraryPlanner()

    def test_catalogue_loads(self):
        self.assertGreaterEqual(len(self.planner.attractions), 10)

    def test_interest_filter_is_applied(self):
        plan = self.planner.build_itinerary(date(2027, 1, 10), date(2027, 1, 10), 10000, ["nature"], 1)
        scheduled = [a for d in plan["days"] for a in d["attractions"]]
        self.assertTrue(all(a["category"] == "nature" for a in scheduled))

    def test_all_visits_fit_opening_hours(self):
        plan = self.planner.build_itinerary(date(2027, 1, 10), date(2027, 1, 11), 20000, [], 2)
        for day in plan["days"]:
            for item in day["attractions"]:
                self.assertGreaterEqual(self.planner._minutes(item["start"]), self.planner._minutes(item["open"]))
                self.assertLessEqual(self.planner._minutes(item["end"]), self.planner._minutes(item["close"]))

    def test_total_does_not_exceed_budget(self):
        plan = self.planner.build_itinerary(date(2027, 1, 10), date(2027, 1, 11), 5000, ["nature", "history"], 1)
        self.assertLessEqual(plan["estimated_total"], 5000)

    def test_date_correction_is_extracted(self):
        prefs = {"start_date": date(2027, 1, 1), "end_date": date(2027, 1, 2), "budget": 10000, "people": 1, "interests": []}
        updated, changes = self.planner.apply_chat_update("Change dates to 2027-02-10 to 2027-02-12", prefs)
        self.assertEqual(updated["start_date"], date(2027, 2, 10))
        self.assertEqual(updated["end_date"], date(2027, 2, 12))
        self.assertTrue(changes)

    def test_interest_correction_is_extracted(self):
        prefs = {"start_date": date(2027, 1, 1), "end_date": date(2027, 1, 1), "budget": 10000, "people": 1, "interests": []}
        updated, changes = self.planner.apply_chat_update("I prefer nature and food", prefs)
        self.assertEqual(set(updated["interests"]), {"nature", "food"})
        self.assertTrue(changes)

    def test_duration_update_preserves_context(self):
        prefs = {"start_date": date(2027, 1, 1), "end_date": date(2027, 1, 3), "budget": 10000, "people": 2, "interests": ["nature"]}
        updated, changes = self.planner.apply_chat_update("Change my trip to 2 days", prefs)
        self.assertEqual(updated, {**prefs, "end_date": date(2027, 1, 2)})
        self.assertTrue(changes)
        plan = self.planner.build_itinerary(updated["start_date"], updated["end_date"], updated["budget"], updated["interests"], updated["people"])
        self.assertEqual(len(plan["days"]), 2)

    def test_invalid_duration_is_rejected(self):
        prefs = {"start_date": date(2027, 1, 1)}
        for duration in (0, 8):
            with self.assertRaises(PlannerError):
                self.planner.apply_chat_update(f"Change my trip to {duration} days", prefs)

    def test_invalid_date_range_is_rejected(self):
        with self.assertRaises(PlannerError):
            self.planner.build_itinerary(date(2027, 1, 3), date(2027, 1, 1), 10000, [], 1)

    def test_confirmation_writes_mock_record(self):
        plan = self.planner.build_itinerary(date(2027, 1, 10), date(2027, 1, 10), 10000, ["nature"], 1)
        with tempfile.TemporaryDirectory() as tmp:
            path = self.planner.confirm_itinerary(plan, tmp)
            self.assertTrue(path.exists())
            import json
            record = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(record["status"], "CONFIRMED_DEMO")
            self.assertTrue(record["confirmation_id"].startswith("TM-"))

if __name__ == "__main__":
    unittest.main(verbosity=2)
