"""Pure rules shared by the simulator, ingestion and backend."""
import hashlib
import hmac
import importlib
import json
import math
import pkgutil
import re
from datetime import datetime, timezone
from . import features

KNOWN = {"lighting", "traffic", "crossing", "air", "health"}
def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")

def ident(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", value):
        raise ValueError("invalid identifier")
    return value

def place(value):
    if value not in LOCS:
        raise ValueError("unknown synthetic location")
    return value

def number(value):
    if type(value) not in (float, int) or not math.isfinite(value) or value < 0 or value > 1e12:
        raise ValueError("expected a finite non-negative number")
    return value

def time_utc(value):
    if not isinstance(value, str) or len(value)>48:
        raise ValueError("missing ISO timestamp")
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError()
        return stamp.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError) as exc:
        raise ValueError("invalid UTC timestamp") from exc

def reading(event, run, device):
    if not isinstance(event, dict) or event.get("run_id")!=run or event.get("device_id")!=place(device):
        raise ValueError("run or device mismatch")
    if event.get("location_id", device)!=device:
        raise ValueError("location mismatch")
    eid = ident(event.get("event_id"))
    stamp = time_utc(event.get("timestamp"))
    matches = [m for m in RULES.values() if m.matches(event)]
    if len(matches)!=1:
        raise ValueError("unknown or ambiguous metric")
    m = matches[0]
    value, status = m.read(event)
    return dict(event_id=eid, location=device, metric=m.KEY, value=value, unit=m.UNIT,
                status=status, observed_at=stamp)

def metric_value(event, field, unit):
    if "unit" in event and event["unit"]!=unit:
        raise ValueError("unit mismatch")
    if "value" in event and field in event and event["value"]!=event[field]:
        raise ValueError("value mismatch")
    return number(event.get("value",event.get(field)))

def sign(message, key):
    raw = json.dumps({k:v for k,v in message.items() if k!="signature"},sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    return hmac.new(key.encode(),raw,hashlib.sha256).hexdigest()

def authentic(message, key):
    sig=message.get("signature")
    return isinstance(sig,str) and len(sig)==64 and hmac.compare_digest(sig,sign(message,key))

def correlates(command,report,module):
    return (command["event_id"]==report.get("source_command_id")
            and command["location"]==report.get("device_id")
            and command["action"]==report.get("command")
            and command["run_id"]==report.get("run_id")
            and module.REPORT==report.get("state") and module.EFFECT==report.get("effect"))

def default_location():
    return {"street_lights":"off","green_phase_s":30,"crossing_s":15,"display":"clear","link":"online"}

class CityEnvironment:
    def __init__(self, run, key):
        self.run, self.key=run,key
        self.reset()

    def reset(self):
        self.places={loc:default_location() for loc in LOCS}
        self.reports={}

    def input(self, event):
        loc=place(event.get("device_id"))
        if event.get("link_state") in ("online","stale"):
            if event.get("location_id",loc)!=loc: raise ValueError("location mismatch")
            try: reading(event,self.run,loc)
            except ValueError: return
            s=self.places[loc]
            s["link"]=event["link_state"]
            if "last_green_phase_s" in event:
                s["green_phase_s"]=number(event["last_green_phase_s"])

    def apply(self, command, topic_device):
        loc=place(topic_device)
        if command.get("kind")!="command" or command.get("run_id")!=self.run or command.get("device_id")!=loc or not authentic(command,self.key):
            return None
        cid=ident(command.get("event_id"))
        if cid in self.reports: return self.reports[cid]
        module=ACTIONS.get(command.get("command"))
        if not module or self.places[loc]["link"]=="stale": return None
        module.apply(self.places[loc])
        report=dict(kind="state",run_id=self.run,device_id=loc,event_id="r-"+hashlib.sha256(cid.encode()).hexdigest()[:28],
                    source_command_id=cid,command=module.ACTION,state=module.REPORT,
                    effect=self.places[loc][module.EFFECT_KEY],timestamp=now())
        if "source_event_id" in command:report["source_event_id"]=command["source_event_id"]
        report["signature"]=sign(report,self.key)
        self.reports[cid]=report
        return report

RULES = {name: importlib.import_module(f"{features.__name__}.{name}")
         for _, name, _ in pkgutil.iter_modules(features.__path__) if name in KNOWN}
LOCS = ("LOC-01", "LOC-02")
ACTIONS = {m.ACTION: m for m in RULES.values() if getattr(m, "ACTION", None)}

