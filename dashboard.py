"""Local-only field operations dashboard. Run with Python 3.10+."""
import argparse, html, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
from uuid import uuid4
from agent import connect, ingest, log

def page(db, fixture=False):
    e=lambda value: html.escape(str(value or ''))
    tasks=db.execute('SELECT * FROM tasks ORDER BY id').fetchall()
    events=db.execute('SELECT * FROM events ORDER BY id DESC').fetchall()
    inbox=db.execute('SELECT * FROM inbox ORDER BY received DESC').fetchall()
    counts=[sum(t['status']==s for t in tasks) for s in ('open','review','completed')]
    def table(headers,rows):
        return '<table><thead><tr>'+''.join(f'<th>{e(h)}</th>' for h in headers)+'</tr></thead><tbody>'+(''.join('<tr>'+''.join(f'<td>{v}</td>' for v in row)+'</tr>' for row in rows) or f'<tr><td colspan="{len(headers)}">No records yet</td></tr>')+'</tbody></table>'
    trows=[]
    for t in tasks:
        action=(f'<form method="post" action="/complete"><input type="hidden" name="id" value="{e(t["id"])}"><button class="small">Complete</button></form>' if t['status']=='open' else '—')
        trows.append([e(t['id']),e(t['title']),e(t['assignee']) or '—',e(t['due_date']) or '—',f'<span class="status {e(t["status"])}">{e(t["status"])}</span>',e(t['reason']),action])
    erows=[[e(t['message_id']),e(t['event'].replace('_',' ')),e(t['timestamp'][:19])] for t in events]
    irows=[[e(t['id']),e(t['message']), 'Processed' if t['processed'] else 'Pending'] for t in inbox]
    mode='Controlled demo · synthetic requests · injected planner responses (not live LLM)' if fixture else 'Local workspace · live worker runs separately'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>FieldFlow AI</title><style>
    *{{box-sizing:border-box}}body{{margin:0;background:#f3f6f5;color:#132d2a;font:15px system-ui,sans-serif}}header{{background:#133c37;color:white;padding:25px 5%}}header h1{{margin:0;font-size:30px;letter-spacing:-1px}}header p{{margin:5px 0 0;color:#b7d5cc}}main{{max-width:1200px;margin:auto;padding:28px}}.mode{{background:#fdf2d8;color:#785315;padding:12px 16px;border-radius:8px;font-size:13px}}.cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:18px 0}}.card,section{{background:white;border:1px solid #dce7e3;border-radius:12px;padding:18px}}.card small{{color:#607972}}.card strong{{display:block;font-size:29px;margin-top:7px}}section{{margin:16px 0}}h2{{margin:0 0 12px;font-size:19px}}p{{line-height:1.5}}form.add{{display:flex;gap:8px}}input[type=text]{{flex:1;min-width:0;border:1px solid #b9cec6;padding:12px;border-radius:7px;font:inherit}}button{{background:#176b58;border:0;color:white;padding:12px 16px;border-radius:7px;cursor:pointer;font-weight:600}}.small{{padding:6px 9px;font-size:12px}}table{{border-collapse:collapse;width:100%;font-size:13px}}th,td{{text-align:left;padding:10px 8px;border-bottom:1px solid #e4ebe8;vertical-align:top}}th{{color:#607972;font-size:11px;text-transform:uppercase;letter-spacing:.04em}}.status{{display:inline-block;border-radius:20px;padding:4px 9px;background:#e0eee7}}.review{{background:#ffedc7;color:#825a13}}.completed{{background:#e3e8ed;color:#495966}}.muted{{color:#607972;font-size:13px}}.tablewrap{{overflow-x:auto}}@media(max-width:700px){{main{{padding:12px}}.cards{{grid-template-columns:repeat(2,1fr)}}form.add{{flex-direction:column}}}}
    </style></head><body><header><h1>FieldFlow AI</h1><p>Field operations workspace · Tasks, reviews &amp; reminders</p></header><main><div class="mode">{mode}</div><div class="cards">{''.join(f'<div class="card"><small>{label}</small><strong>{v}</strong></div>' for label,v in zip(['Inbox requests','Open tasks','Needs review','Completed'],[len(inbox),*counts]))}</div><section><h2>Submit field request</h2><form class="add" action="/add" method="post"><input type="text" name="message" required maxlength="2000" placeholder="Ravi, kal tak Dewas ki report bhej dena"><button>Queue request</button></form><p class="muted">Requests are stored in SQLite. The separate worker processes queued messages. <a href="/">Refresh dashboard</a></p></section><section id="tasks"><h2>Task board</h2><div class="tablewrap">{table(['ID','Task','Assignee','Deadline','Status','Reason','Action'],trows)}</div></section><section id="inbox"><h2>Incoming requests</h2><div class="tablewrap">{table(['ID','Message','State'],irows)}</div></section><section id="events"><h2>Audit trail &amp; reminder queue</h2><div class="tablewrap">{table(['Request','Event','Timestamp (IST)'],erows)}</div><p class="muted">Reminders are local records only; no external messages are sent.</p></section></main></body></html>'''

def serve(path,port,fixture=False):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path!='/': self.send_error(404);return
            db=connect(path)
            try: payload=page(db,fixture).encode('utf-8')
            finally: db.close()
            self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
        def do_POST(self):
            origin=self.headers.get('Origin')
            if origin and origin not in (f'http://127.0.0.1:{port}',f'http://localhost:{port}'):
                self.send_error(403);return
            size=int(self.headers.get('Content-Length','0'))
            if size>8192: self.send_error(413);return
            data=parse_qs(self.rfile.read(size).decode('utf-8'))
            db=connect(path)
            try:
                if self.path=='/add':
                    msg=data.get('message',[''])[0].strip()
                    if not msg or len(msg)>2000: self.send_error(400);return
                    ingest(db,uuid4().hex[:10],msg)
                elif self.path=='/complete':
                    mid=data.get('id',[''])[0]
                    with db:
                        if db.execute("UPDATE tasks SET status='completed' WHERE id=? AND status='open'",(mid,)).rowcount: log(db,mid,'task_completed')
                else: self.send_error(404);return
            finally: db.close()
            self.send_response(303);self.send_header('Location','/');self.end_headers()
    print(f'Dashboard: http://127.0.0.1:{port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--db',default='fieldflow.db');p.add_argument('--port',type=int,default=8080);p.add_argument('--fixture',action='store_true');a=p.parse_args();serve(a.db,a.port,a.fixture)
