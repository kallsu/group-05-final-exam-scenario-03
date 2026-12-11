import hashlib
from uuid import uuid4
from . import model
class Denied(Exception): pass
class Conflict(Exception): pass

def request_command(store,run,loc,action,cid,authorised,secret,publish,source_event=None):
    if not authorised: raise Denied()
    loc=model.place(loc)
    if not isinstance(action,str) or action not in model.ACTIONS:raise ValueError("unknown action")
    mod=model.ACTIONS[action]; cid=model.ident(cid or str(uuid4()))
    snap=store.dashboard(run,loc); health=snap["readings"].get("health")
    if health and health["status"]=="stale":raise Conflict("link is stale")
    row=snap["readings"].get(mod.KEY)
    if mod.KEY!="lighting" and (not row or row["status"]!=mod.ACTIVE): raise Conflict("threshold not met")
    # A manual lights-on command is explicitly allowed by the direct-control fixture.
    if not store.pending(run,cid,loc,action):raise Conflict("command ID already used")
    message=dict(kind="command",run_id=run,device_id=loc,event_id=cid,command=action,timestamp=model.now())
    if source_event is not None:message["source_event_id"]=source_event
    message["signature"]=model.sign(message,secret)
    try:publish(run,loc,message)
    except Exception:
        store.sent_unknown(run,cid);raise
    return {"command_id":cid,"status":"accepted"}

RULE_FIELDS=("ambient_light_lux","traffic_count_vehicles_min","pedestrian_count_persons_min","air_quality_index")

def gateway_envelope(event,gateway_key):
    """Only the local simulator gateway may attest a named, deterministic rule fixture."""
    event=dict(event)
    event.pop("signature",None);event.pop("kind",None)
    if any(field in event for field in RULE_FIELDS):
        event["kind"]="fixture-rule";event["signature"]=model.sign(event,gateway_key)
    return event

def apply_rule(store,run,loc,event,sign_key,gateway_key,publish):
    if event.get("kind")!="fixture-rule" or not model.authentic(event,gateway_key):return None
    row=model.reading(event,run,loc);mod=model.RULES[row["metric"]]
    if not getattr(mod,"ACTION",None) or row["status"]!=mod.ACTIVE:return None
    eid=row["event_id"]
    suffix=eid if len(eid)<=75 else hashlib.sha256(eid.encode()).hexdigest()[:42]
    try:return request_command(store,run,loc,mod.ACTION,"rule-"+suffix,True,sign_key,publish,source_event=eid)
    except Conflict:
        store.trace(run,eid,"rule_suppressed","link, threshold or command state changed")
        return None
