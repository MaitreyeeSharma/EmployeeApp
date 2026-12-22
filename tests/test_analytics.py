import unittest
import sqlite3
import pandas as pd
from workforce.warehouse import WorkforceRepository,create_demo_database
from workforce.analytics import segments,retention_cohorts,stage_durations,plan_headcount
from workforce.metrics import workforce_metrics
class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        c=sqlite3.connect(":memory:");self.addCleanup(c.close);create_demo_database(c);r=WorkforceRepository(c);self.e=r.employees();self.a=r.applications()
    def test_segments_reconcile(self):
        s=segments(self.e,self.a,"2025-01-01","2025-12-31")
        self.assertEqual(s.Headcount.sum(),workforce_metrics(self.e,"2025-01-01","2025-12-31").closing)
    def test_retention_censoring(self):
        e=pd.DataFrame({"hired_on":pd.to_datetime(["2025-01-01","2025-03-01"]),"exited_on":pd.to_datetime(["2025-02-01",None])})
        r=retention_cohorts(e,"2025-04-01",months=[3]);self.assertEqual(r.Eligible.iloc[0],1);self.assertEqual(r.Retained.iloc[0],0)
    def test_scenario(self):
        self.assertAlmostEqual(plan_headcount(100,10,5,2).Headcount.iloc[1],109.75)
    def test_stage_duration(self):
        d=stage_durations(self.a,"2025-01-01","2025-12-31");self.assertTrue((d["P90 days"]>=d["Median days"]).all())
