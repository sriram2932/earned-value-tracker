"""Tests for the earned value tracker."""

import json
import os
import tempfile
import unittest

from earned_value_tracker.model import (
    Activity,
    compute_metrics,
    load_activities,
)
from earned_value_tracker.report import render_json, render_text
from earned_value_tracker.cli import main

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLE = os.path.join(HERE, "..", "examples", "single-storey-house.csv")


class TestActivityMetrics(unittest.TestCase):
    def test_variances(self):
        activity = Activity("Test", pv=100, ev=80, ac=90, bac=200)
        self.assertEqual(activity.cost_variance, -10)
        self.assertEqual(activity.schedule_variance, -20)

    def test_cpi_and_spi(self):
        activity = Activity("Test", pv=100, ev=80, ac=90, bac=200)
        self.assertAlmostEqual(activity.cpi, 80 / 90)
        self.assertAlmostEqual(activity.spi, 0.8)

    def test_zero_ac_gives_no_cpi(self):
        activity = Activity("Test", pv=100, ev=50, ac=0, bac=200)
        self.assertIsNone(activity.cpi)

    def test_zero_pv_gives_no_spi(self):
        activity = Activity("Test", pv=0, ev=50, ac=40, bac=200)
        self.assertIsNone(activity.spi)

    def test_percent_complete(self):
        activity = Activity("Test", pv=100, ev=50, ac=40, bac=200)
        self.assertAlmostEqual(activity.percent_complete, 0.25)
        self.assertAlmostEqual(activity.percent_spent, 0.20)


class TestProjectMetrics(unittest.TestCase):
    def setUp(self):
        self.activities = [
            Activity("A", pv=100, ev=90, ac=100, bac=200),
            Activity("B", pv=100, ev=110, ac=100, bac=200),
        ]
        self.metrics = compute_metrics(self.activities)

    def test_totals(self):
        self.assertEqual(self.metrics.pv, 200)
        self.assertEqual(self.metrics.ev, 200)
        self.assertEqual(self.metrics.ac, 200)
        self.assertEqual(self.metrics.bac, 400)

    def test_indices(self):
        self.assertAlmostEqual(self.metrics.cpi, 1.0)
        self.assertAlmostEqual(self.metrics.spi, 1.0)

    def test_eac_etc_vac(self):
        # CPI is 1.0, so EAC equals BAC and VAC is zero.
        self.assertAlmostEqual(self.metrics.eac, 400)
        self.assertAlmostEqual(self.metrics.etc, 200)
        self.assertAlmostEqual(self.metrics.vac, 0)

    def test_eac_with_cost_overrun(self):
        metrics = compute_metrics(
            [Activity("A", pv=100, ev=80, ac=100, bac=200)]
        )
        # CPI 0.8, so EAC is 200 / 0.8 = 250.
        self.assertAlmostEqual(metrics.eac, 250)
        self.assertAlmostEqual(metrics.etc, 150)
        self.assertAlmostEqual(metrics.vac, -50)

    def test_tcpi(self):
        metrics = compute_metrics(
            [Activity("A", pv=100, ev=80, ac=100, bac=200)]
        )
        # (200 - 80) / (200 - 100) = 1.2
        self.assertAlmostEqual(metrics.tcpi, 1.2)

    def test_status_labels(self):
        on_track = compute_metrics(
            [Activity("A", pv=100, ev=110, ac=100, bac=200)]
        )
        self.assertEqual(on_track.cost_status, "on or under budget")
        self.assertEqual(on_track.schedule_status, "on or ahead of schedule")
        over_budget = compute_metrics(
            [Activity("A", pv=100, ev=80, ac=100, bac=200)]
        )
        self.assertEqual(over_budget.cost_status, "over budget")
        self.assertEqual(over_budget.schedule_status, "behind schedule")

    def test_flagged_activities_sorted_worst_first(self):
        metrics = compute_metrics(
            [
                Activity("Mild", pv=100, ev=95, ac=100, bac=200),
                Activity("Bad", pv=100, ev=50, ac=100, bac=200),
                Activity("Good", pv=100, ev=110, ac=90, bac=200),
            ]
        )
        flagged = metrics.flagged_activities()
        self.assertEqual([a.name for a in flagged], ["Bad", "Mild"])

    def test_empty_project(self):
        metrics = compute_metrics([])
        self.assertEqual(metrics.pv, 0)
        self.assertIsNone(metrics.cpi)
        self.assertIsNone(metrics.spi)
        self.assertIsNone(metrics.eac)
        self.assertEqual(metrics.cost_status, "unknown")


class TestLoading(unittest.TestCase):
    def test_load_example(self):
        activities = load_activities(EXAMPLE)
        self.assertEqual(len(activities), 8)
        self.assertEqual(activities[0].name, "Site clearing and earthworks")
        metrics = compute_metrics(activities)
        self.assertEqual(metrics.bac, 321000)
        # Project is both over budget and behind schedule in the sample.
        self.assertLess(metrics.cpi, 1.0)
        self.assertLess(metrics.spi, 1.0)

    def test_missing_column(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8"
        ) as handle:
            handle.write("activity,pv,ev\nA,100,90\n")
            path = handle.name
        try:
            with self.assertRaises(ValueError) as ctx:
                load_activities(path)
            self.assertIn("ac", str(ctx.exception))
        finally:
            os.unlink(path)

    def test_non_numeric_value(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8"
        ) as handle:
            handle.write("activity,pv,ev,ac,bac\nA,abc,90,100,200\n")
            path = handle.name
        try:
            with self.assertRaises(ValueError):
                load_activities(path)
        finally:
            os.unlink(path)

    def test_blank_values_count_as_zero(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8"
        ) as handle:
            handle.write("activity,pv,ev,ac,bac\nA,,,100,200\n")
            path = handle.name
        try:
            activities = load_activities(path)
            self.assertEqual(activities[0].pv, 0.0)
            self.assertEqual(activities[0].ev, 0.0)
        finally:
            os.unlink(path)

    def test_empty_file(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8"
        ) as handle:
            handle.write("activity,pv,ev,ac,bac\n")
            path = handle.name
        try:
            with self.assertRaises(ValueError):
                load_activities(path)
        finally:
            os.unlink(path)


class TestReport(unittest.TestCase):
    def setUp(self):
        self.metrics = compute_metrics(load_activities(EXAMPLE))

    def test_text_report_contains_key_figures(self):
        text = render_text(self.metrics)
        self.assertIn("Earned Value Status Report", text)
        self.assertIn("CPI:", text)
        self.assertIn("SPI:", text)
        self.assertIn("Estimate at completion", text)
        self.assertIn("Flagged activities", text)
        self.assertIn("Roofing and waterproofing", text)

    def test_json_report_parses(self):
        data = json.loads(render_json(self.metrics))
        self.assertEqual(data["totals"]["bac"], 321000)
        self.assertAlmostEqual(data["indices"]["cpi"], self.metrics.cpi)
        self.assertEqual(len(data["activities"]), 8)


class TestCli(unittest.TestCase):
    def test_cli_runs_on_example(self):
        self.assertEqual(main([EXAMPLE]), 0)

    def test_cli_json_runs(self):
        self.assertEqual(main([EXAMPLE, "--json"]), 0)

    def test_cli_missing_file(self):
        self.assertEqual(main(["no-such-file.csv"]), 1)

    def test_cli_writes_output_file(self):
        with tempfile.NamedTemporaryFile(
            suffix=".txt", delete=False
        ) as handle:
            path = handle.name
        try:
            self.assertEqual(main([EXAMPLE, "--output", path]), 0)
            with open(path, encoding="utf-8") as handle:
                self.assertIn("Earned Value Status Report", handle.read())
        finally:
            os.unlink(path)


if __name__ == "__main__":
    unittest.main()
