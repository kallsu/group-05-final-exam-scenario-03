import json
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend-api"))
from app.city import control, model
from app.city.store import Store, ReadUnavailable
class Lab(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.db=Store("sqlite:"+str(Path(tmp.name)/"test.db"));self.db.initialize()
        self.run="test-run-1";self.key="unit-test-only"
        self.env=model.CityEnvironment(self.run,self.key);self.loc="LOC-01"
        self.fixtures={f["id"]:f["payload"] for f in json.loads((ROOT/"fixtures/scenario-cases.yml").read_text(encoding="utf-8-sig"))["fixtures"]}
    def event(self,fid,**changes):return {**self.fixtures[fid],"run_id":self.run,**changes}
    def ingest(self,fid,**changes):
        data=self.event(fid,**changes);self.env.input(data)
        return self.db.accept(self.run,data["device_id"],data)
    def view(self):return self.db.dashboard(self.run,self.loc)
    def act(self,action,cid="cmd-test",allowed=True):
        queue=[]
        control.request_command(self.db,self.run,self.loc,action,cid,allowed,self.key,lambda r,l,msg:queue.append(msg))
        self.assertEqual("pending",self.view()["commands"][0]["status"])
        report=self.env.apply(queue[0],self.loc)
        self.assertTrue(self.db.report(self.run,self.loc,report,self.key))
        return report
    def edges(self,fid,field,values,statuses,metric):
        for i,(value,status) in enumerate(zip(values,statuses)):
            self.db.reset(self.run);self.env.reset()
            ev=control.gateway_envelope(self.event(fid,**{field:value}),"gateway-test-key")
            self.assertEqual("processed",self.db.accept(self.run,self.loc,ev))
            def send(run,loc,command):
                receipt=self.env.apply(command,loc)
                self.assertTrue(self.db.report(run,loc,receipt,self.key))
            result=control.apply_rule(self.db,self.run,self.loc,ev,self.key,"gateway-test-key",send)
            self.assertEqual(status,self.view()["readings"][metric]["status"])
            feature=model.RULES[metric]
            if status==feature.ACTIVE:
                self.assertEqual("rule-"+ev["event_id"],result["command_id"])
                self.assertEqual(feature.REPORT,self.view()["commands"][0]["reported_state"])
                self.assertEqual(feature.EFFECT,self.env.places[self.loc][feature.EFFECT_KEY])
                self.assertEqual("duplicate",self.db.accept(self.run,self.loc,ev))
                self.assertIsNone(control.apply_rule(self.db,self.run,self.loc,ev,self.key,"gateway-test-key",send))
                self.assertEqual(1,len(self.view()["commands"]))
            else:self.assertIsNone(result);self.assertEqual([],self.view()["commands"])
