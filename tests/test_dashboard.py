"""Check dashboard counts, rank order and the aggregate source without a live server."""
import csv
import shutil
import tempfile
import unittest
from pathlib import Path

from credit_risk.dashboard import REFERENCE, VIEWS, chart, header, load_data


class DashboardTests(unittest.TestCase):
    def test_reference_totals(self):
        metrics, tables = load_data(REFERENCE)
        self.assertEqual((metrics["customers"], metrics["defaults"]), (30_000, 6_636))
        self.assertIn("NT$167,484", header(metrics))
        self.assertEqual([len(g) for g in tables.values()], [11, 4, 7])
        for rows in tables.values():
            self.assertEqual(sum(n for _, n, _ in rows), 30_000)
            self.assertEqual(sum(d for _, _, d in rows), 6_636)

    def test_all_rates_and_order(self):
        metrics, tables = load_data(REFERENCE)
        for view in VIEWS:
            rows = tables[view[1]]
            for ranked in (False, True):
                html = chart(view, rows, metrics, ranked)
                rates = [float(s.split("%")[0]) for s in html.split('<span class="rate">')[1:]]
                expected = [round(100 * d / n, 2) for _, n, d in rows]
                self.assertEqual(rates, sorted(expected, reverse=True) if ranked else expected)

    def test_mismatched_totals_stop_the_dashboard(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "snapshot"
            shutil.copytree(REFERENCE, folder)
            path = folder / "default_by_credit_limit.csv"
            with path.open(newline="") as f:
                rows = list(csv.reader(f))
            rows[1][1] = str(int(rows[1][1]) - 1)
            with path.open("w", newline="") as f:
                csv.writer(f).writerows(rows)
            with self.assertRaises(ValueError):
                load_data(folder)
