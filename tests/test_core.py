import unittest
from datetime import date, timedelta
from runwise_desktop import core

class CoreTests(unittest.TestCase):
    def test_pace(self): self.assertEqual(core.pace_label(core.pace(5,30)),'6:00 /km')
    def test_load(self): self.assertEqual(core.training_load(40,7),280)
    def test_change(self):
        self.assertAlmostEqual(core.change_percent(26,18),44.4444444,places=5)
        self.assertIsNone(core.change_percent(26,0))
    def test_validate_rejects_future(self):
        with self.assertRaises(ValueError): core.validate_run('2999-01-01',5,30,6)
    def test_validate_rejects_invalid_effort(self):
        with self.assertRaises(ValueError): core.validate_run('2026-01-01',5,30,6.5)
    def test_validate_rejects_nonfinite(self):
        with self.assertRaises(ValueError): core.validate_run('2026-01-01',float('nan'),30,6)
    def test_status(self): self.assertEqual(core.training_status(50)[0],'High load increase')
    def test_readiness(self):
        score,label,breakdown=core.readiness(6.5,7,5,8,69)
        self.assertEqual((score,label),(30,'Recovery focus'))
        self.assertEqual(breakdown['Weekly load change'],-15.)
    def test_readiness_clamp(self):
        self.assertTrue(0<=core.readiness(1,10,1,10,50)[0]<=100)
        self.assertTrue(0<=core.readiness(12,1,10,1,0)[0]<=100)
    def test_week_gap(self):
        monday=date.today()-timedelta(days=date.today().weekday())
        runs=[{'date':str(monday-timedelta(days=21)),'distance_km':4,'duration_min':30,'rpe':5,'session_load':150},
              {'date':str(monday-timedelta(days=7)),'distance_km':5,'duration_min':34,'rpe':7,'session_load':238}]
        weeks=core.weekly_summary(runs)
        self.assertEqual(len(weeks),3)
        self.assertEqual(weeks[1]['distance'],0)
    def test_records(self):
        rows=[{'date':'2026-01-01','distance_km':5,'duration_min':30,'rpe':5,'session_load':150}]
        self.assertEqual(core.records(rows)['avg_pace'],6)
