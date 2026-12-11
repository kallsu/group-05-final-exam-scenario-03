import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from . import model
HERE=Path(__file__).parent
class ReadUnavailable(Exception): pass

class Store:
    def __init__(self, dsn=None):
        self.dsn=dsn or os.environ["DATABASE_URL"]
        self.sqlite=self.dsn.startswith("sqlite:")
    @contextmanager
    def tx(self):
        if self.sqlite:
            con=sqlite3.connect(self.dsn[7:],timeout=8); con.row_factory=sqlite3.Row
            con.execute("PRAGMA foreign_keys=ON")
        else:
            import psycopg
            from psycopg.rows import dict_row
            con=psycopg.connect(self.dsn,connect_timeout=4,row_factory=dict_row)
        try:
            def sql(query, args=()):
                return con.execute(query if self.sqlite else query.replace("?","%s"),args)
            yield sql
            con.commit()
        except Exception:
            con.rollback();raise
        finally: con.close()
    def initialize(self):
        with self.tx() as q:
            for stmt in (HERE/"schema.sql").read_text().split(";"):
                if stmt.strip(): q(stmt)
    def trace(self,run,eid,stage,detail=""):
        with self.tx() as q: q("INSERT INTO city_trace VALUES (?,?,?,?,?)",(run,eid,stage,detail,model.now()))
    def fault(self,run,kind,target=None):
        if kind not in ("read","write"): raise ValueError("unknown fault")
        with self.tx() as q:
            q("DELETE FROM city_faults WHERE run_id=? AND kind=?",(run,kind))
            if target:
                q("INSERT INTO city_faults VALUES (?,?,?)",(run,kind,target))
    def reset(self,run):
        with self.tx() as q:
            for table in ("city_commands","city_readings","city_raw","city_trace","city_faults"):
                q("DELETE FROM "+table+" WHERE run_id=?",(run,))
    def accept(self,run,loc,payload):
        try: eid=model.ident(payload.get("event_id"))
        except (ValueError,AttributeError): eid="unknown"
        try: row=model.reading(payload,run,loc)
        except (ValueError, TypeError) as exc:
            self.trace(run,eid,"rejected",str(exc));return "rejected"
        seen=model.now()
        with self.tx() as q:
            new=q("INSERT INTO city_raw VALUES (?,?,?,?,?) ON CONFLICT(run_id,event_id) DO NOTHING",
                  (run,eid,loc,seen,json.dumps(payload,ensure_ascii=False,allow_nan=False))).rowcount
        if not new:
            self.trace(run,eid,"duplicate");return "duplicate"
        self.trace(run,eid,"raw_accepted")
        with self.tx() as q:
            fail=q("DELETE FROM city_faults WHERE run_id=? AND kind='write' AND target=?",(run,eid)).rowcount
        try:
            with self.tx() as q:
                q("INSERT INTO city_readings VALUES (?,?,?,?,?,?,?,?,?)",(run,eid,loc,row["metric"],row["value"],
                  None if fail else row["unit"],row["status"],row["observed_at"],seen))
        except Exception:
            self.trace(run,eid,"write_failed","processed write rolled back");return "write_failed"
        self.trace(run,eid,"processed");return "processed"
    def guard_read(self,q,run):
        if q("SELECT 1 FROM city_faults WHERE run_id=? AND kind='read'",(run,)).fetchone():
            raise ReadUnavailable()
    def inspect(self,run,eid,public=False):
        with self.tx() as q:
            if public: self.guard_read(q,run)
            raw=q("SELECT * FROM city_raw WHERE run_id=? AND event_id=?",(run,eid)).fetchone()
            typed=q("SELECT * FROM city_readings WHERE run_id=? AND event_id=?",(run,eid)).fetchone()
            trace=q("SELECT stage,detail,at_time FROM city_trace WHERE run_id=? AND event_id=? ORDER BY at_time",(run,eid)).fetchall()
            return dict(raw=dict(raw) if raw else None,processed=dict(typed) if typed else None,trace=[dict(t) for t in trace])
    def dashboard(self,run,loc):
        with self.tx() as q:
            self.guard_read(q,run); reads={}
            for name in sorted(model.RULES):
                row=q((HERE/"queries"/(name+".sql")).read_text(),(run,loc)).fetchone()
                reads[name]=dict(row) if row else None
            commands=q("SELECT * FROM city_commands WHERE run_id=? AND location=? ORDER BY issued_at DESC LIMIT 40",(run,loc)).fetchall()
            timing=q("SELECT effect FROM city_commands WHERE run_id=? AND location=? AND action=? AND status='confirmed' ORDER BY issued_at DESC LIMIT 1",(run,loc,"extend green phase")).fetchone()
        safe=json.loads(timing["effect"]) if timing else None
        health=reads.get("health")
        if health and health["value"] is not None and (health["status"]=="stale" or safe is None):safe=health["value"]
        return dict(run_id=run,location=loc,readings=reads,commands=[dict(c) for c in commands],last_safe_green_s=safe)
    def pending(self,run,cid,loc,action):
        with self.tx() as q:
            return bool(q("INSERT INTO city_commands VALUES (?,?,?,?, 'pending',NULL,NULL,?) ON CONFLICT(run_id,event_id) DO NOTHING",
                          (run,cid,loc,action,model.now())).rowcount)
    def sent_unknown(self,run,cid):
        with self.tx() as q:q("UPDATE city_commands SET status='delivery unknown' WHERE run_id=? AND event_id=? AND status='pending'",(run,cid))
    def report(self,run,loc,receipt,key):
        cid=receipt.get("source_command_id")
        if receipt.get("kind")!="state" or receipt.get("device_id")!=loc or receipt.get("run_id")!=run or not model.authentic(receipt,key):return False
        module=model.ACTIONS.get(receipt.get("command"));health=model.RULES.get("health")
        if not module:return False
        confirm=health.confirmed if health else model.correlates
        with self.tx() as q:
            row=q("SELECT * FROM city_commands WHERE run_id=? AND event_id=?",(run,cid)).fetchone()
            if not row or not confirm(dict(row),receipt,module):return False
            q("UPDATE city_commands SET status='confirmed',reported_state=?,effect=? WHERE run_id=? AND event_id=? AND status!='confirmed'",
              (receipt["state"],json.dumps(receipt["effect"]),run,cid))
        return True
