"""Generate a synthetic demo database with controlled planner responses. No LLM call."""
import argparse
from datetime import timedelta
from agent import connect, ingest, cycle, now
SAMPLES={
'demo-1':('Ravi, kal tak Dewas ki 5 shops ki verification report bhej dena.', 'Verify 5 shops in Dewas','Ravi',1),
'demo-2':('Koi photos jaldi check kar do.','Check photos','',None),
'demo-3':('Neha, aaj Indore survey form submit karna.','Submit Indore survey form','Neha',0),
'demo-4':('Aman, Mhow ka survey yesterday submit karna tha.','Submit Mhow survey','Aman',-1),
}
def fixture_planner(message, received):
    for msg,title,owner,offset in SAMPLES.values():
        if message==msg:
            if offset is None: return dict(action='human_review',title=title,assignee='',due_date='',reason='Missing assignee and exact deadline')
            return dict(action='create_task',title=title,assignee=owner,due_date=(now().date()+timedelta(days=offset)).isoformat(),reason='Explicit assignee and deadline in fixture')
    return dict(action='human_review',title='Review request',assignee='',due_date='',reason='No matching controlled fixture; test live model separately')

def seed(path):
    db=connect(path)
    for mid,(message,*_) in SAMPLES.items(): ingest(db,mid,message)
    cycle(db,fixture_planner);db.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',default='demo.db');a=p.parse_args();seed(a.db)
