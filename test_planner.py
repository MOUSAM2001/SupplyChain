import csv
import itertools
import tempfile
import unittest
from pathlib import Path

from supplychain_toolkit import LINES, STORES, SUPPLY, TOTALS, allocate, plan

EXAMPLES = Path(__file__).parent / "examples"


class TestAllocation(unittest.TestCase):
    def test_integer_conservation_and_quota(self):
        for counts in itertools.product(range(6), repeat=3):
            needs = dict(zip("ABC", counts))
            total = sum(counts)
            for capacity in range(17):
                result = allocate(needs, capacity)
                self.assertEqual(sum(result.values()), min(total, capacity))
                for store, qty in result.items():
                    self.assertTrue(0 <= qty <= needs[store])
                    if capacity < total:
                        self.assertLess(abs(qty * total - capacity * needs[store]), total)

    def test_ties_ignore_input_order(self):
        self.assertEqual(allocate({"B": 2, "A": 2}, 1), {"A": 1, "B": 0})

    def test_rejects_invalid_capacity(self):
        for cap in (-1, 3.5, True):
            with self.subTest(capacity=cap), self.assertRaises(ValueError):
                allocate({"A": 2}, cap)

    def test_rejects_invalid_store_requests(self):
        for needs in ({"A": -1}, {"A": False}, {"A": 2.1}, {" ": 1}, {1: 3}):
            with self.subTest(needs=needs), self.assertRaises(ValueError):
                allocate(needs, 3)

    def test_empty_requests(self):
        self.assertEqual(allocate({}, 5), {})

    def test_large_unit_counts(self):
        n = 10**17
        self.assertEqual(allocate({"A": n, "B": n + 1}, 1), {"A": 0, "B": 1})


class TestReviewCycle(unittest.TestCase):
    def run_plan(self, supply, stores):
        with tempfile.TemporaryDirectory() as temp:
            dc, locations = Path(temp) / "dc.csv", Path(temp) / "stores.csv"
            dc.write_text(",".join(SUPPLY) + "\n" + supply, encoding="utf-8")
            locations.write_text(",".join(STORES) + "\n" + stores, encoding="utf-8")
            return plan(dc, locations)

    def test_sample_outputs(self):
        lines, totals = plan(EXAMPLES / "supply.csv", EXAMPLES / "stores.csv")
        for name, fields, rows in [("shipments", LINES, lines), ("balance", TOTALS, totals)]:
            with (EXAMPLES / "expected" / f"{name}.csv").open(newline="") as source:
                expected = list(csv.reader(source))
            self.assertEqual(expected, [list(fields)] + [list(map(str, row)) for row in rows])

    def test_string_paths(self):
        supply, stores = EXAMPLES / "supply.csv", EXAMPLES / "stores.csv"
        self.assertEqual(plan(str(supply), str(stores)), plan(supply, stores))

    def test_negative_position_and_buffer(self):
        lines, totals = self.run_plan("X,11,2", "X,A,2,1,3,1,1,2,5")
        self.assertEqual(lines, [("X", "A", 9, -2, 11, 9, 2)])
        self.assertEqual(totals, [("X", 11, 2, 11, 9, 2, 2)])

    def test_zero_need_and_sku_without_stores(self):
        lines, totals = self.run_plan("X,4,0\nY,7,1", "X,A,1,1,2,0,4,0,0")
        self.assertEqual(lines[0][4:], (0, 0, 0))
        self.assertEqual(totals[-1], ("Y", 7, 1, 0, 0, 7, 0))

    def test_no_stock_for_allocation(self):
        lines, _ = self.run_plan("X,5,5", "X,A,1,1,2,0,0,0,0")
        self.assertEqual(lines[0][4:], (3, 0, 3))

    def test_duplicate_rows(self):
        store = "X,A,2,0,1,1,1,0,0"
        with self.assertRaisesRegex(ValueError, "duplicate store"):
            self.run_plan("X,8,1", store + "\n" + store)
        with self.assertRaisesRegex(ValueError, "duplicate supply"):
            self.run_plan("X,8,1\nX,8,1", store)

    def test_invalid_supply(self):
        for supply in ("X,1,2", "X,-1,0", "X,3.5,0", "X,3,", "X,3,0,4", "Y,1,0"):
            with self.subTest(supply=supply), self.assertRaises(ValueError):
                self.run_plan(supply, "X,A,1,1,1,1,1,1,1")


if __name__ == "__main__":
    unittest.main()
