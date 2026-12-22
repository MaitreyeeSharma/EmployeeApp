import sqlite3
import unittest
import pandas as pd

from workforce.metrics import headcount, workforce_metrics, monthly_workforce, recruitment_metrics
from workforce.warehouse import WorkforceRepository, create_demo_database


class WorkforceTests(unittest.TestCase):
    def setUp(self):
        self.employees = pd.DataFrame({"hired_on": pd.to_datetime(["2023-01-01", "2024-01-05", "2023-05-01"]),
                                      "exited_on": pd.to_datetime([None, None, "2024-01-10"])})
        self.applications = pd.DataFrame({k: pd.to_datetime(v) for k,v in {
            "applied_on": ["2024-01-01", "2024-01-02"], "screened_on": ["2024-01-02", "2024-01-03"],
            "interviewed_on": ["2024-01-04", None], "offered_on": ["2024-01-05", None],
            "accepted_on": ["2024-01-06", None], "hired_on": ["2024-02-01", None]}.items()})

    def test_exit_date_excluded_from_headcount(self):
        self.assertEqual(headcount(self.employees, "2024-01-10"), 2)

    def test_period_movements_reconcile(self):
        result = workforce_metrics(self.employees, "2024-01-01", "2024-01-31")
        self.assertEqual((result.opening, result.closing, result.hires, result.exits), (2, 2, 1, 1))
        self.assertEqual(result.attrition_pct, 50)

    def test_empty_workforce(self):
        self.assertIsNone(workforce_metrics(self.employees.iloc[:0], "2024-01-01", "2024-01-31").attrition_pct)

    def test_partial_period(self):
        self.assertEqual(len(monthly_workforce(self.employees, "2024-01-15", "2024-02-05")), 2)

    def test_cohort_censoring(self):
        funnel, summary = recruitment_metrics(self.applications, "2024-01-01", "2024-01-31")
        self.assertEqual(funnel.Count.tolist(), [2,2,1,1,1,0])
        self.assertIsNone(summary["median_time_to_hire_days"])

    def test_median_time_to_hire(self):
        _, summary = recruitment_metrics(self.applications, "2024-01-01", "2024-02-29")
        self.assertEqual(summary["median_time_to_hire_days"], 31)
        self.assertEqual(summary["offer_acceptance_pct"], 100)

    def test_demo_repository(self):
        with sqlite3.connect(":memory:") as connection:
            create_demo_database(connection)
            repo = WorkforceRepository(connection)
            self.assertEqual(len(repo.employees()), 600)
            self.assertEqual(len(repo.applications()), 1500)
            self.assertEqual(set(repo.employees(["Technology"]).department), {"Technology"})
            self.assertTrue(repo.employees(["' OR 1=1 --"]).empty)


if __name__ == "__main__":
    unittest.main()
