import tempfile
import unittest
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

import run


class JourneyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = run.make_visits()
        cls.q = run.query(cls.v)
        cls.fixes = run.size_fixes(cls.v, cls.q)

    def test_sql_matches_pandas(self):
        v, f = self.v, self.q["funnel"].iloc[0]
        self.assertEqual(f.redeemed, (v.result == "redeemed").sum())
        self.assertEqual(f.chose, v.chose.sum())
        self.assertEqual(self.q["weekly"].redeemed.sum(), f.redeemed)

    def test_every_chosen_reward_has_one_outcome(self):
        f, losses = self.q["funnel"].iloc[0], self.q["losses"]
        self.assertEqual(f.chose, f.redeemed + losses.visits.sum())
        self.assertAlmostEqual(losses.share_pct.sum(), 100, delta=.2)

    def test_nobody_redeems_what_they_cannot_afford(self):
        done = self.v[self.v.result == "redeemed"]
        self.assertTrue((done.balance >= done.price - 1).all())

    def test_otp_estimate_finds_the_fault_and_only_when_it_exists(self):
        late = self.v[(self.v.week > 8) & (self.v.version == run.NEW) & self.v.result.isin(["redeemed", "changed_mind", "otp_failed"])]
        expected = len(late) * (.21 - .04)
        self.assertAlmostEqual(run.otp_rescue(self.q["otp_by_version"]) / expected, 1, delta=.15)
        clean = run.query(run.make_visits(fault=False))["otp_by_version"]
        self.assertLess(run.otp_rescue(clean), .15 * expected)

    def test_otp_estimate_on_a_case_worked_out_by_hand(self):
        t = pd.DataFrame({"week": [12, 12], "version": [run.OTHER, run.NEW], "tries": [100, 50], "failed": [10, 20]})
        self.assertAlmostEqual(run.otp_rescue(t), 15)

    def test_workbook_has_formulas_and_matching_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "t.xlsx"
            run.build_workbook(path, self.q["weekly"], self.fixes, run.NAMES)
            wb = load_workbook(path)
        self.assertEqual([wb["Weekly data"].cell(r, 4).value for r in range(2, 14)], self.q["weekly"].redeemed.tolist())
        self.assertTrue(str(wb["Dashboard"]["B7"].value).startswith("=SUM"))
        self.assertAlmostEqual(wb["Priorities"]["B5"].value * wb["Priorities"]["C5"].value, self.fixes.gain[0], delta=1)


if __name__ == "__main__":
    unittest.main()
