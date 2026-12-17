"""Session-isolated, durable JSON ticket store; SQLite default, optional PostgreSQL."""
from __future__ import annotations
from datetime import datetime, timezone, timedelta
import json, os, sqlite3, threading
from pathlib import Path
from contextlib import contextmanager

ROOT=Path(__file__).resolve().parents[1]
FIXTURES=json.loads((ROOT/"dist/seed.json").read_text())
LOCK=threading.RLock()
def utc(): return datetime.now(timezone.utc)
def stamp(): return utc().isoformat()
def event(ticket, message, actor):
    ticket.setdefault("timeline",[]).append({"at":stamp(),"event":message,"actor":actor});ticket["updated_at"]=stamp()
def seed():
    out=[]
    for entry in FIXTURES:
        t=entry.copy();age=t.pop("age_minutes");t["created_at"]=(utc()-timedelta(minutes=age)).isoformat()
        t["updated_at"]=stamp();t["timeline"]=[{"at":t["created_at"],"event":"Ticket created","actor":"Customer"}]
        if t.get("response"):event(t,"Agent resolved with knowledge source" if t["status"]=="resolved" else "Escalated to human review","Agent")
        out.append(t)
    return out
def postgres(): return os.getenv("DATABASE_URL","").startswith(("postgresql://","postgres://"))
@contextmanager
def connection():
    if postgres():
        import psycopg
        url=os.environ["DATABASE_URL"].replace("postgres://","postgresql://",1)
        con=psycopg.connect(url)
    else:
        path=Path(os.getenv("SQLITE_PATH",str(ROOT/"data/resolveai.db")))
        path.parent.mkdir(parents=True,exist_ok=True)
        con=sqlite3.connect(str(path),timeout=20)
        con.execute("PRAGMA journal_mode=WAL")
    try:
        yield con
        con.commit()
    except BaseException:
        con.rollback();raise
    finally:con.close()
def query(con,sql,args=()):
    return con.execute(sql.replace("?","%s") if postgres() else sql,args)
def init():
    with connection() as con:query(con,"CREATE TABLE IF NOT EXISTS workspaces (sid TEXT PRIMARY KEY, tickets TEXT NOT NULL)")
def load(con,sid):
    row=query(con,"SELECT tickets FROM workspaces WHERE sid=?"+(" FOR UPDATE" if postgres() else ""),(sid,)).fetchone()
    if row:return json.loads(row[0])
    t=seed();query(con,"INSERT INTO workspaces(sid,tickets) VALUES (?,?) ON CONFLICT(sid) DO NOTHING",(sid,json.dumps(t)))
    row=query(con,"SELECT tickets FROM workspaces WHERE sid=?",(sid,)).fetchone()
    return json.loads(row[0])
def save(con,sid,tickets):query(con,"UPDATE workspaces SET tickets=? WHERE sid=?",(json.dumps(tickets),sid))
@contextmanager
def workspace(sid):
    with LOCK,connection() as con:
        # SQLite protects cross-process writes; PostgreSQL selects row FOR UPDATE.
        if not postgres():con.execute("BEGIN IMMEDIATE")
        tickets=load(con,sid)
        yield tickets
        save(con,sid,tickets)
def monitor(tickets):
    count=0
    for t in tickets:
        if t["status"]=="resolved" or t.get("sla_flag"):continue
        if utc()-datetime.fromisoformat(t["created_at"])<timedelta(minutes=60):continue
        t["sla_flag"]=True;t["priority"]="high"
        if t["status"]=="open":t.update(status="review",response="This ticket exceeded the 60-minute sandbox response target and needs human attention.",action="SLA escalation",category="Operations",sources=[],engine="SLA monitor")
        event(t,"SLA monitor: over 60 minutes; flagged high priority","Monitor");count+=1
    return count
def monitor_all():
    init()
    with connection() as con:ids=[r[0] for r in query(con,"SELECT sid FROM workspaces").fetchall()]
    count=0
    for sid in ids:
        with workspace(sid) as tickets:count+=monitor(tickets)
    return count
