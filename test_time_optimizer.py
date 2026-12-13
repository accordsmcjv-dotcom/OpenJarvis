import datetime
import math
import unittest

from time_optimizer import build_time_optimizer, validate_reschedule_timestamps


class SmartTimeOptimizerTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime.datetime(2026, 12, 1, 10, 0, tzinfo=datetime.timezone.utc)

    def test_overdue_reminders_require_confirmation_and_are_not_auto_changed(self):
        reminders = [
            {"text": "औषधाची आठवण", "due": (self.now - datetime.timedelta(hours=1)).timestamp()},
        ]

        result = build_time_optimizer(reminders, self.now)

        self.assertEqual(len(result["suggestions"]), 1)
        suggestion = result["suggestions"][0]
        self.assertTrue(suggestion["requires_confirmation"])
        self.assertEqual(suggestion["reminder_text"], "औषधाची आठवण")
        self.assertFalse(result["automatic_reschedule"])
        self.assertEqual(reminders[0]["due"], (self.now - datetime.timedelta(hours=1)).timestamp())

    def test_suggestions_avoid_existing_and_other_proposed_slots(self):
        reminders = [
            {"text": "पहिली जुनी आठवण", "due": (self.now - datetime.timedelta(hours=2)).timestamp()},
            {"text": "दुसरी जुनी आठवण", "due": (self.now - datetime.timedelta(hours=1)).timestamp()},
            {"text": "आधीची नियोजित आठवण", "due": (self.now + datetime.timedelta(hours=2)).timestamp()},
        ]

        result = build_time_optimizer(reminders, self.now)
        slots = [
            datetime.datetime.fromisoformat(item["suggested_due"])
            for item in result["suggestions"]
        ]
        existing = datetime.datetime.fromtimestamp(reminders[2]["due"], tz=datetime.timezone.utc)

        self.assertEqual(len(slots), 2)
        self.assertGreaterEqual(abs((slots[0] - existing).total_seconds()), 3600)
        self.assertGreaterEqual(abs((slots[1] - existing).total_seconds()), 3600)
        self.assertGreaterEqual(abs((slots[1] - slots[0]).total_seconds()), 3600)

    def test_conflicts_include_all_pairs_within_one_hour(self):
        reminders = [
            {"text": label, "due": (self.now + datetime.timedelta(minutes=offset)).timestamp()}
            for label, offset in (("A", 0), ("B", 20), ("C", 40))
        ]

        result = build_time_optimizer(reminders, self.now)

        self.assertEqual(len(result["conflicts"]), 3)

    def test_invalid_reminders_are_ignored(self):
        result = build_time_optimizer([
            None,
            {"text": "NaN", "due": math.nan},
            {"text": "Infinity", "due": math.inf},
            {"text": "Bad", "due": "not-a-timestamp"},
            {"text": "Boolean", "due": True},
        ], self.now)

        self.assertEqual(result["suggestions"], [])
        self.assertEqual(result["conflicts"], [])

    def test_reschedule_timestamp_validation_accepts_valid_future_time(self):
        old_due, new_due = validate_reschedule_timestamps(
            1000, 2000, now_timestamp=1500
        )
        self.assertEqual((old_due, new_due), (1000.0, 2000.0))

    def test_reschedule_timestamp_validation_rejects_non_finite_and_invalid_values(self):
        invalid_pairs = [
            (math.nan, 2000),
            (1000, math.nan),
            (math.inf, 2000),
            (1000, math.inf),
            (True, 2000),
            (1000, False),
            (1000, 1500),
            ("bad", 2000),
        ]
        for old_due, new_due in invalid_pairs:
            with self.subTest(old_due=old_due, new_due=new_due):
                with self.assertRaises(ValueError):
                    validate_reschedule_timestamps(
                        old_due, new_due, now_timestamp=1500
                    )


if __name__ == "__main__":
    unittest.main()
