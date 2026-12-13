import hmac
from fastapi import APIRouter, Header, HTTPException
from . import control, model, settings, wire
from .store import Store, ReadUnavailable
router=APIRouter(prefix="/api/v1/city",tags=["Synthetic Smart City"])

def use(fn):
    try:return fn()
    except control.Denied:raise HTTPException(403,"Operator permission required.") from None
    except control.Conflict as exc:raise HTTPException(409,str(exc)) from None
    except ValueError:raise HTTPException(400,"Invalid synthetic request.") from None
    except Exception:raise HTTPException(503,"City data is temporarily unavailable.") from None

@router.get("/locations/{location}")
def dashboard(location:str):
    return use(lambda:Store().dashboard(settings.run_id(),model.place(location)))

@router.get("/events/{event_id}")
def event(event_id:str):
    return use(lambda:Store().inspect(settings.run_id(),model.ident(event_id),public=True))

@router.post("/locations/{location}/commands",status_code=202)
def command(location:str,body:dict,authorization:str=Header(default="")):
    def issue():
        actual=authorization.removeprefix("Bearer ") if authorization.startswith("Bearer ") else ""
        allowed=bool(actual) and actual.isascii() and hmac.compare_digest(actual,settings.key("operator"))
        return control.request_command(Store(),settings.run_id(),location,body.get("command"),body.get("event_id"),allowed,settings.key("sign"),wire.publish_command)
    return use(issue)
