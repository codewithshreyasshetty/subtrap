import tempfile
import unittest
from datetime import date
from pathlib import Path

from subtrap.cli import main
from subtrap.detect import Subscription
from subtrap.report import render_html


class HtmlReport(unittest.TestCase):
    def test_escapes_names_and_skips_unsafe_links(self):
        s = Subscription("<script>x</script>", "monthly", 9.99, 119.88, 3,
                         date(2026, 1, 1), date(2026, 3, 1), "javascript:alert(1)", ["price hike"])
        out = render_html([s], date(2026, 3, 1))
        self.assertNotIn("<script>x", out)
        self.assertNotIn("javascript:", out)
        self.assertIn("119.88", out)
        self.assertIn("price hike", out)

    def test_stopped_not_in_total(self):
        a = Subscription("A", "monthly", 10, 120, 3, date(2026, 1, 1), date(2026, 3, 1))
        b = Subscription("B", "monthly", 5, 60, 3, date(2025, 1, 1), date(2025, 3, 1), flags=["looks stopped"])
        self.assertIn("<b>120.00</b>", render_html([a, b], date(2026, 3, 1)))

    def test_cli_writes_file(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "r.html"
            main(["examples/sample.csv", "--html", str(out)])
            self.assertIn("subtrap", out.read_text(encoding="utf-8"))
