from ..model import number, correlates

KEY="health"
UNIT="s"
ACTION=None

def matches(event):
    return "link_state" in event

def read(event):
    state=event.get("link_state")
    if state not in ("online","stale"): raise ValueError("invalid link state")
    value=number(event["last_green_phase_s"]) if "last_green_phase_s" in event else None
    return value,state

def confirmed(command, report, module):
    return command["status"] in ("pending","delivery unknown","confirmed") and correlates(command,report,module)
