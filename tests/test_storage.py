import os, tempfile, unittest
from datetime import date, timedelta
from pathlib import Path
from runwise_desktop import core, storage

class DataTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.prev=os.environ.get('RUNWISE_DATA_DIR')
        os.environ['RUNWISE_DATA_DIR']=self.temp.name
        self.path=storage.database_path()
        storage.initialize(self.path)
    def tearDown(self):
        if self.prev is None:os.environ.pop('RUNWISE_DATA_DIR',None)
        else:os.environ['RUNWISE_DATA_DIR']=self.prev
        self.temp.cleanup()
    def test_add_read_edit_delete(self):
        storage.insert_run(self.path,'2026-10-01',5,30,6,'Easy')
        run=storage.fetch(self.path,'runs')[0]
        self.assertEqual(run['session_load'],180)
        self.assertTrue(storage.update_run(self.path,run['id'],'2026-10-01',5,35,7,'Revised'))
        self.assertEqual(storage.fetch(self.path,'runs')[0]['session_load'],245)
        self.assertTrue(storage.delete_run(self.path,run['id']))
        self.assertFalse(storage.fetch(self.path,'runs'))
    def test_wellness_upsert(self):
        storage.add_wellness(self.path,'2026-10-01',7,4,6)
        storage.add_wellness(self.path,'2026-10-01',8,3,8)
        rows=storage.fetch(self.path,'wellness')
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['sleep_hours'],8.)
    def test_profile_goal(self):
        storage.set_profile(self.path,'Runner X','Intermediate',42)
        storage.set_goal(self.path,29)
        self.assertEqual(storage.get_profile(self.path)['name'],'Runner X')
        self.assertEqual(storage.get_goal(self.path)['target_minutes'],29)
    def test_backup_independent(self):
        storage.insert_run(self.path,'2026-09-01',3,24,6)
        dst=storage.backup(self.path)
        self.assertTrue(dst.is_file())
        storage.delete_run(self.path,1)
        self.assertEqual(len(storage.fetch(dst,'runs')),1)
    def test_demo_safe(self):
        storage.insert_run(self.path,'2026-09-01',3,24,6)
        dpath=storage.database_path(True)
        storage.seed_demo(dpath,reference=date(2026,12,15))
        self.assertEqual(len(storage.fetch(self.path,'runs')),1)
        demo=storage.fetch(dpath,'runs')
        self.assertEqual(len(demo),8)
        weeks=core.weekly_summary(demo)
        self.assertEqual(weeks[0]['distance'],18)
        self.assertEqual(weeks[1]['distance'],26)
        self.assertAlmostEqual(core.change_percent(26,18),44.4444444,places=5)
    def test_demo_guard(self):
        with self.assertRaises(ValueError): storage.seed_demo(self.path)
    def test_csv_validation(self):
        rows=storage.validate_csv(b'date,distance_km,duration_min,rpe,notes\n2026-10-01,5,30,6,Easy\n')
        self.assertEqual(len(rows),1)
        added,skip=storage.import_csv(self.path,rows)
        self.assertEqual((added,skip),(1,0))
        added,skip=storage.import_csv(self.path,rows)
        self.assertEqual((added,skip),(0,1))
    def test_csv_atomic_validation(self):
        with self.assertRaises(ValueError):storage.validate_csv(b'date,distance_km,duration_min,rpe\n2026-10-01,5,30,6\n2026-10-03,-5,30,6\n')
        self.assertEqual(storage.fetch(self.path,'runs'),[])
    def test_csv_future_and_nan(self):
        with self.assertRaises(ValueError):storage.validate_csv(b'date,distance_km,duration_min,rpe\n2999-01-01,5,30,6\n')
        with self.assertRaises(ValueError):storage.validate_csv(b'date,distance_km,duration_min,rpe\n2026-10-01,nan,30,6\n')
    def test_export(self):
        storage.insert_run(self.path,'2026-10-01',5,30,6)
        dst=Path(self.temp.name)/'out.csv'
        self.assertEqual(storage.export_csv(self.path,'runs',dst),1)
        self.assertTrue('date,distance' in dst.read_text())
    def test_v3_migration(self):
        src=Path(self.temp.name)/'v3.db'
        storage.initialize(src)
        storage.insert_run(src,'2026-10-01',7,45,8)
        storage.set_profile(src,'V3 User','Beginner',25)
        previous=storage.import_v3(self.path,src)
        self.assertTrue(previous.is_file())
        self.assertEqual(storage.fetch(self.path,'runs')[0]['session_load'],360)
        self.assertEqual(storage.get_profile(self.path)['name'],'V3 User')
        with self.assertRaises(ValueError):storage.import_v3(self.path,src)
    def test_stale_wellness(self):
        storage.add_wellness(self.path,'2026-01-01',7,2,8)
        ctx=core.latest_context([],storage.fetch(self.path,'wellness'))
        self.assertIsNone(ctx['score'])
