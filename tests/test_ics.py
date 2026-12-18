import unittest
from datetime import date

from subtrap.detect import Subscription
from subtrap.ics import next_renewal, render_ics


class Ics(unittest.TestCase):
    def test_reminder_before_next_renewal(self):
        s = Subscription("Netflix", "monthly", 15.49, 185.88, 3, date(2026, 1, 5), date(2026, 3, 5), "https://x")
        self.assertEqual(next_renewal(s, date(2026, 3, 10)), date(2026, 4, 4))
        out = render_ics([s], date(2026, 3, 10))
        self.assertIn("DTSTART;VALUE=DATE:20260401", out)
        self.assertIn("Keep or cancel Netflix?", out)
        self.assertTrue(out.startswith("BEGIN:VCALENDAR\r\n"))

    def test_skips_stopped_and_escapes(self):
        a = Subscription("A, B; C", "yearly", 99, 99, 2, date(2025, 1, 1), date(2026, 1, 1))
        b = Subscription("Gone", "monthly", 5, 60, 3, date(2025, 1, 1), date(2025, 3, 1), flags=["looks stopped"])
        out = render_ics([a, b], date(2026, 2, 1))
        self.assertIn("A\\, B\; C", out)
        self.assertNotIn("Gone", out)
