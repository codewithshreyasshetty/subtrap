import os
import tempfile
import unittest
from datetime import date

from subtrap import detect, load_csv
from subtrap.io import Txn
from subtrap.merchants import normalize

HERE = os.path.dirname(__file__)
SAMPLE = os.path.join(HERE, "..", "examples", "sample.csv")


class Sample(unittest.TestCase):
    def setUp(self):
        self.subs = {s.name: s for s in detect(load_csv(SAMPLE), today=date(2026, 4, 20))}

    def test_finds_the_real_ones(self):
        for n in ["Netflix", "Spotify", "Planet Fitness", "Adobe", "Apple", "Dropbox"]:
            self.assertIn(n, self.subs)

    def test_groceries_and_gas_are_not_subscriptions(self):
        self.assertFalse([n for n in self.subs if "Whole" in n or "Shell" in n])

    def test_price_hike_flagged(self):
        self.assertTrue(any("price went up" in f for f in self.subs["Netflix"].flags))

    def test_trial_turned_paid(self):
        self.assertIn("trial turned paid", self.subs["Adobe"].flags)

    def test_yearly_cadence(self):
        self.assertEqual(self.subs["Dropbox"].cadence, "yearly")
        self.assertEqual(self.subs["Dropbox"].yearly_cost, 119.88)


class Parsing(unittest.TestCase):
    def _csv(self, text):
        f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False)
        f.write(text)
        f.close()
        self.addCleanup(os.unlink, f.name)
        return f.name

    def test_debit_credit_columns(self):
        p = self._csv("Posted Date,Payee,Debit,Credit\n01/05/2026,HULU 877,7.99,\n01/06/2026,PAY,,100\n")
        t = load_csv(p)
        self.assertEqual(len(t), 1)
        self.assertEqual(t[0].amount, 7.99)

    def test_positive_charges_and_symbols(self):
        p = self._csv('Date,Description,Amount\n2026-01-01,HULU,"$7.99"\n2026-01-02,REFUND,"(5.00)"\n')
        t = load_csv(p, charges_negative=False)
        self.assertEqual([x.amount for x in t], [7.99])

    def test_normalize(self):
        self.assertEqual(normalize("NETFLIX.COM 866-579-7172 CA"), "Netflix")
        self.assertEqual(normalize("SQ *JOES COFFEE 4421"), normalize("SQ *JOES COFFEE 9982"))


class Stopped(unittest.TestCase):
    def test_looks_stopped(self):
        t = [Txn(date(2025, m, 1), "HULU", 7.99) for m in (1, 2, 3)]
        s = detect(t, today=date(2025, 12, 1))[0]
        self.assertIn("looks stopped", s.flags)


if __name__ == "__main__":
    unittest.main()


class NewMerchants(unittest.TestCase):
    def test_descriptors(self):
        from subtrap.merchants import normalize
        for desc, name in [("CRUNCHYROLL*MEMBERSHIP", "Crunchyroll"), ("GITHUB, INC.", "GitHub"),
                           ("WMT PLUS NOV 2026", "Walmart+"), ("CALM.COM SAN FRANCISCO", "Calm"),
                           ("CALMING TEAS LLC", "Calming Teas")]:
            self.assertEqual(normalize(desc), name)


class FriendlyErrors(unittest.TestCase):
    def _run(self, *args):
        import subprocess, sys
        return subprocess.run([sys.executable, "-m", "subtrap", *args], capture_output=True, text=True)

    def test_unknown_columns_points_to_issue(self):
        import tempfile, os
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.csv")
            open(p, "w").write("Foo,Bar\n1,2\n")
            r = self._run(p)
        self.assertEqual(r.returncode, 2)
        self.assertIn("issues/4", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_missing_file(self):
        r = self._run("definitely-not-here.csv")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)
