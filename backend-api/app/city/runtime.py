import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import RLock
from . import model, settings, wire, control
from .store import Store

def gateway(event,run,client):
    loc=model.place(event.get("device_id"))
    model.ident(event.get("event_id"))
    if event.get("run_id")!=run:raise ValueError("run mismatch")
    wire.send(client,settings.topic(run,"telemetry",loc),control.gateway_envelope(event,settings.key("gateway")))
    print("gateway telemetry",loc,event["event_id"],flush=True)

def serve_simulator(run):
    env=model.CityEnvironment(run,settings.key("sign"));lock=RLock()
    gate=wire.connect("gateway")
    def on_command(path,msg):
        loc=path.rsplit("/",1)[-1]
        with lock:report=env.apply(msg,loc)
        if report:wire.send(gate,settings.topic(run,"state",loc),report)
    actuator=wire.connect("device",[settings.topic(run,"command","+")],on_command)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,code,data):
            b=json.dumps(data,allow_nan=False).encode()
            self.send_response(code);self.send_header("Content-Type","application/json");self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
        def do_GET(self):
            if self.path=="/state":
                with lock:self.reply(200,{"run_id":run,"locations":env.places})
            else:self.reply(404,{"error":"no route"})
        def do_POST(self):
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 0<=length<=16000:raise ValueError()
                data=json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(data,dict):raise ValueError()
                if self.path=="/reset" and data.get("run_id")==run:
                    with lock:env.reset()
                    return self.reply(200,{"reset_run":run})
                if self.path=="/inject":
                    if data.get("run_id")!=run:raise ValueError()
                    with lock:env.input(data)
                    gateway(data,run,gate)
                    return self.reply(202,{"published":data["event_id"],"run_id":run})
                self.reply(404,{"error":"no route"})
            except (TypeError,ValueError):self.reply(400,{"error":"invalid injection"})
            except Exception:self.reply(503,{"error":"transport unavailable"})
    # Admin and reset endpoints stay inside the simulator container.
    server=ThreadingHTTPServer(("127.0.0.1",8092),Handler)
    try:server.serve_forever()
    finally:
        server.server_close()
        for c in (gate,actuator):c.disconnect();c.loop_stop()

def ingest(run):
    Path("/tmp/city-ingest-ready").unlink(missing_ok=True)
    db=Store();db.initialize();secret=settings.key("sign");gateway_key=settings.key("gateway")
    def dispatch(path,doc):
        _,_,namespace,kind,loc=path.split("/")
        if namespace!=run or loc not in model.LOCS:return
        if kind=="telemetry":
            stage=db.accept(run,loc,doc)
            if stage=="processed":control.apply_rule(db,run,loc,doc,secret,gateway_key,wire.publish_command)
        elif kind=="state":stage="confirmed" if db.report(run,loc,doc,secret) else "unmatched"
        else:return
        print("ingest",kind,loc,stage,flush=True)
    client=wire.connect("ingest",[settings.topic(run,k,"+") for k in ("telemetry","state")],dispatch)
    Path("/tmp/city-ingest-ready").touch()
    try:
        while True:time.sleep(30)
    finally:
        Path("/tmp/city-ingest-ready").unlink(missing_ok=True);client.disconnect();client.loop_stop()

if __name__=="__main__":
    run=settings.run_id()
    if sys.argv[1]=="ingest":ingest(run)
    elif sys.argv[1]=="simulator":serve_simulator(run)
    else:raise SystemExit("use ingest or simulator")
