import unittest
from datetime import datetime
from agent import connect, ingest, cycle, validate, IST

class AgentTests(unittest.TestCase):
    def setUp(self): self.db=connect(':memory:'); self.clock=datetime(2026,12,11,tzinfo=IST)
    def tearDown(self): self.db.close()
    def plan(self, msg, received):
        return dict(action='create_task',title='Verify five shops',assignee='Ravi',due_date='2026-12-12',reason='Explicit assignment and deadline')
    def test_create_and_idempotency(self):
        ingest(self.db,'1','Ravi verify shops tomorrow');ingest(self.db,'1','duplicate');cycle(self.db,self.plan,self.clock);cycle(self.db,self.plan,self.clock)
        self.assertEqual(self.db.execute('select count(*) from tasks').fetchone()[0],1)
        self.assertEqual(self.db.execute('select count(*) from events').fetchone()[0],2)
    def test_human_review(self):
        ingest(self.db,'2','Someone check photos soon')
        cycle(self.db,lambda *_:dict(action='human_review',title='Check photos',assignee='',due_date='',reason='Missing owner and deadline'),self.clock)
        self.assertEqual(self.db.execute('select status from tasks').fetchone()[0],'review')
    def test_retry_on_failure(self):
        ingest(self.db,'3','Ravi verify shops tomorrow');cycle(self.db,lambda *_:{},self.clock)
        self.assertEqual(self.db.execute('select processed from inbox').fetchone()[0],0)
        cycle(self.db,self.plan,self.clock);self.assertEqual(self.db.execute('select processed from inbox').fetchone()[0],1)
    def test_overdue(self):
        ingest(self.db,'4','Ravi verify shops tomorrow');cycle(self.db,self.plan,datetime(2026,12,13,tzinfo=IST))
        self.assertIn('overdue_followup_queued',[r[0] for r in self.db.execute('select event from events')])
    def test_invalid_date(self):
        p=self.plan('','');p['due_date']='tomorrow'
        with self.assertRaises(ValueError): validate(p)

class DashboardTests(unittest.TestCase):
    def test_dashboard_empty_and_escaping(self):
        from dashboard import page
        db=connect(':memory:')
        try:
            ingest(db,'x','<script>alert(1)</script>')
            result=page(db,True)
            self.assertIn('&lt;script&gt;',result)
            self.assertNotIn('<script>',result)
            self.assertIn('not live LLM',result)
        finally: db.close()
    def test_fixture_review_and_overdue(self):
        from demo import SAMPLES,fixture_planner
        db=connect(':memory:')
        try:
            for mid,(message,*_) in SAMPLES.items(): ingest(db,mid,message)
            cycle(db,fixture_planner)
            self.assertEqual(db.execute("SELECT count(*) FROM tasks WHERE status='open'").fetchone()[0],3)
            self.assertEqual(db.execute("SELECT count(*) FROM tasks WHERE status='review'").fetchone()[0],1)
            self.assertIn('overdue_followup_queued',[r[0] for r in db.execute('SELECT event from events')])
        finally: db.close()

if __name__=="__main__": unittest.main()
