import json
import unittest

from helpers import run


def estimate(*args):
    code, out, err = run("estimate.py", *args, "--format", "json")
    return code, (json.loads(out) if code == 0 else None), err


class EstimateNumbers(unittest.TestCase):
    def test_worked_example_matches_hand_calculation(self):
        code, r, _ = estimate("--dau", "200000", "--reads", "40", "--writes", "4")
        self.assertEqual(code, 0)
        self.assertAlmostEqual(r["traffic"]["avg_rps"], 200000 * 44 / 86400, delta=0.01)
        self.assertAlmostEqual(r["traffic"]["peak_write_tps"], 200000 * 4 / 86400 * 3, delta=0.01)
        self.assertEqual(r["tier"]["now"], "M")

    def test_rejects_bad_input(self):
        self.assertEqual(estimate("--dau", "-5")[0], 2)
        self.assertEqual(run("estimate.py")[0], 2)


class Scenarios(unittest.TestCase):
    """The size class must follow the numbers, whichever number is the one that grows."""
    CASES = [
        ("hobby app", ["--dau", "200"], "S"),
        ("small fintech", ["--dau", "2000", "--reads", "15", "--writes", "3"], "S"),
        ("business SaaS", ["--dau", "80000", "--reads", "50", "--writes", "10"], "M"),
        ("large marketplace", ["--dau", "3000000", "--reads", "40", "--writes", "2"], "L"),
        ("global social feed", ["--dau", "50000000", "--reads", "100", "--writes", "5"], "XL"),
        ("chat, set by live connections", ["--dau", "30000", "--concurrent-fraction", "0.3"], "M"),
        ("telemetry, set by writes", ["--dau", "10000", "--reads", "1", "--writes", "8640", "--peak-factor", "1.5"], "L"),
        ("just under the first limit", ["--dau", "19999", "--reads", "20", "--writes", "2"], "S"),
        ("at the first user limit", ["--dau", "20000", "--reads", "20", "--writes", "2"], "M"),
    ]

    def test_tiers(self):
        for name, args, expected in self.CASES:
            with self.subTest(name):
                code, r, err = estimate(*args)
                self.assertEqual(code, 0, err)
                self.assertEqual(r["tier"]["now"], expected)

    def test_small_systems_are_told_not_to_add_machinery(self):
        _, r, _ = estimate("--dau", "2000")
        verdicts = {s["component"]: s["verdict"] for s in r["signals"]}
        for part in ("distributed cache", "read replicas", "sharding / distributed database"):
            self.assertEqual(verdicts[part], "not_yet", part)

    def test_large_systems_earn_capacity_parts(self):
        _, r, _ = estimate("--dau", "5000000", "--reads", "60", "--writes", "3")
        verdicts = {s["component"]: s["verdict"] for s in r["signals"]}
        self.assertEqual(verdicts["distributed cache"], "earned")


if __name__ == "__main__":
    unittest.main()
