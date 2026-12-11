"""The simulator and API share private keys through a local Docker volume."""
import os
import secrets
import uuid
from pathlib import Path
from .model import ident

def shared(name, factory):
    root=Path(os.environ.get("CITY_KEYS_DIR","/run/city-keys"))
    root.mkdir(parents=True,exist_ok=True)
    target=root/name
    if not target.exists():
        temp=root/(name+"-"+uuid.uuid4().hex)
        fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w") as writer: writer.write(factory())
        try: os.link(temp,target)
        except FileExistsError: pass
        finally: temp.unlink(missing_ok=True)
    return target.read_text().strip()

def run_id():
    return ident(os.environ.get("CITY_RUN_ID") or shared("run",lambda:str(uuid.uuid4())))
def key(name):
    return shared(name,lambda:secrets.token_hex(32))
def host():
    return os.environ.get("CITY_MQTT_HOST","public-broker")
def topic(run,kind,loc):
    return f"128-354/s03/{run}/{kind}/{loc}"
