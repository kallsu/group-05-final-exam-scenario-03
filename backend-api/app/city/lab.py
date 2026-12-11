"""Local, synthetic fixture driver. Invoke through tools/city.py in the checkout."""
import argparse
import json
import os
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from uuid import uuid4
from . import model,settings,wire
from .store import Store
SIM="http://127.0.0.1:8092"
API="http://backend:8000/api/v1/city"

def call(url,data=None,token=None):
    headers={"Content-Type":"application/json"}
    if token:headers["Authorization"]="Bearer "+token
    req=Request(url,data=json.dumps(data).encode() if data is not None else None,headers=headers)
    try:
        with urlopen(req,timeout=12) as r:return json.load(r)
    except HTTPError as e:
        raise ValueError(f"HTTP {e.code}: "+e.read(1000).decode(errors="replace")) from None

def fixture(fid):
    f=json.loads(Path(os.environ.get("CITY_FIXTURES","/app/city-fixtures/scenario-cases.yml")).read_text(encoding="utf-8-sig"))
    return next(x["payload"].copy() for x in f["fixtures"] if x["id"]==fid)

def put(run,p):
    p=dict(p,run_id=run)
    return call(SIM+"/inject",p)

def issue(loc,action,cid=None,operator=True):
    return call(f"{API}/locations/{loc}/commands",dict(command=action,event_id=cid),settings.key("operator") if operator else None)

def cli(args=None):
    p=argparse.ArgumentParser();s=p.add_subparsers(dest="sub",required=True)
    for name in ["info","run-id","key","state","seed-air","manual-air"]:s.add_parser(name)
    j=s.add_parser("observe");j.add_argument("--seconds",type=int,default=120)
    j=s.add_parser("inject");j.add_argument("fixture");j.add_argument("--set",dest="changes",default="{}",help="JSON object of fixture overrides");j.add_argument("--drop",action="append",default=[]);j.add_argument("--id",dest="eid");j.add_argument("--number",type=float)
    j=s.add_parser("fresh");j.add_argument("fixture",default="S03-X24",nargs="?")
    j=s.add_parser("inspect");j.add_argument("event_id")
    j=s.add_parser("api-event");j.add_argument("event_id")
    j=s.add_parser("dashboard");j.add_argument("location",nargs="?",default="LOC-01")
    j=s.add_parser("command");j.add_argument("action");j.add_argument("--location",default="LOC-01");j.add_argument("--id",dest="cid");j.add_argument("--viewer",action="store_true")
    j=s.add_parser("fault");j.add_argument("mode",choices=["read-on","read-off","write-on","write-off"]);j.add_argument("--id",dest="cid",default="s03-failure-02")
    j=s.add_parser("reset");j.add_argument("--this-run",action="store_true",required=True)
    j=s.add_parser("wait");j.add_argument("event_id");j.add_argument("stage",choices=["processed","duplicate","write_failed","rejected"]);j.add_argument("--seconds",type=int,default=12)
    j=s.add_parser("wait-command");j.add_argument("command_id");j.add_argument("--location",default="LOC-01")
    a=p.parse_args(args);run=settings.run_id();db=Store()
    if a.sub=="info":return {"run_id":run,"broker":settings.host(),"dashboard":"http://127.0.0.1:18080/scripts/city/index.html"}
    if a.sub=="run-id":return run
    if a.sub=="key":return settings.key("operator")
    if a.sub=="state":return call(SIM+"/state")
    if a.sub=="dashboard":return call(API+"/locations/"+model.place(a.location))
    if a.sub=="api-event":return call(API+"/events/"+model.ident(a.event_id))
    if a.sub=="inspect":return db.inspect(run,model.ident(a.event_id))
    if a.sub=="command":return issue(model.place(a.location),a.action,a.cid,not a.viewer)
    if a.sub=="fresh":return put(run,fixture(a.fixture)["fresh_payload"])
    if a.sub=="inject":
        data=fixture(a.fixture)
        changes=json.loads(a.changes)
        if not isinstance(changes,dict):raise ValueError("--set must be a JSON object")
        data.update(changes)
        if a.eid:data["event_id"]=model.ident(a.eid)
        if a.number is not None:
            field=next((s for s in ("value","ambient_light_lux","traffic_count_vehicles_min","pedestrian_count_persons_min","air_quality_index","last_green_phase_s") if s in data),None)
            if not field:raise ValueError("fixture has no numeric field")
            data[field]=a.number
        for field in a.drop:data.pop(field,None)
        if a.fixture=="S03-X22":return issue(model.place(data["device_id"]),data["command"],data["event_id"])
        if a.fixture in ("S03-X30","S03-X31"):raise ValueError("Use seed-air, manual-air and the dashboard for the timed task.")
        return put(run,data)
    if a.sub=="fault":
        kind,switch=a.mode.split("-")
        db.fault(run,kind,(model.ident(a.cid) if kind=="write" else "*") if switch=="on" else None)
        return {"fault":kind,"enabled":switch=="on","run_id":run}
    if a.sub=="reset":
        call(SIM+"/reset",{"run_id":run});db.reset(run);return {"reset_run":run}
    if a.sub=="wait-command":
        deadline=time.monotonic()+15
        while time.monotonic()<deadline:
            found=next((c for c in db.dashboard(run,model.place(a.location))["commands"] if c["event_id"]==a.command_id),None)
            if found and found["status"]=="confirmed":return found
            time.sleep(.2)
        raise RuntimeError("matched report not observed before timeout")
    if a.sub=="wait":
        deadline=time.monotonic()+max(1,min(120,a.seconds))
        while time.monotonic()<deadline:
            doc=db.inspect(run,model.ident(a.event_id))
            if any(t["stage"]==a.stage for t in doc["trace"]):return {"event_id":a.event_id,"observed_stage":a.stage}
            time.sleep(.2)
        raise RuntimeError("expected stage not observed before timeout")
    if a.sub=="seed-air":
        result=[]
        for fid,loc,value in [("S03-X30","LOC-01",160),("S03-X31","LOC-02",40)]:
            source=fixture(fid)
            result.append(put(run,dict(event_id=source["event_id"],device_id=loc,timestamp=source["timestamp"],sensor_field="air_quality_index",value=value,unit="AQI")))
        return result
    if a.sub=="manual-air":
        with db.tx() as q:
            rows=q("SELECT location,event_id,value,unit FROM city_readings WHERE run_id=? AND event_id IN (?,?) ORDER BY location",(run,"s03-cost-30","s03-cost-31")).fetchall()
            return [dict(row) for row in rows]
    if a.sub=="observe":
        def show(path,doc):
            clean={k:v for k,v in doc.items() if k!="signature"}
            print(json.dumps({"observed_at":model.now(),"topic":path,"payload":clean}),flush=True)
        c=wire.connect("observer-"+uuid4().hex[:8],[settings.topic(run,k,"+") for k in ("telemetry","command","state")],show)
        print("Observer subscribed to run "+run,flush=True)
        try:time.sleep(max(1,min(3600,a.seconds)))
        finally:c.disconnect();c.loop_stop()
        return {"observer":"finished"}
if __name__=="__main__":
    try:
        result=cli()
        print(result if isinstance(result,str) else json.dumps(result,indent=2,ensure_ascii=False))
    except (ValueError,RuntimeError,OSError,KeyError,StopIteration) as e:
        print("City lab:",str(e) or "unknown fixture",file=sys.stderr);sys.exit(1)
