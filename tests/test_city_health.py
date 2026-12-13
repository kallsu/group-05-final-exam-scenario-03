from city_support import Lab,ReadUnavailable,control
from app.city import model
from unittest import skipUnless
class HealthTests(Lab):
    @skipUnless("lighting" in model.RULES,"requires the lighting feature for its official light fixture or command")
    def test_ac10_last_safe_timing(self):
        self.ingest("S03-X09");s=self.view();self.assertEqual("stale",s["readings"]["health"]["status"])
        self.assertEqual(30,s["last_safe_green_s"])
        with self.assertRaises(control.Conflict):self.act("turn lights on")
    @skipUnless("lighting" in model.RULES,"requires the lighting feature for its official light fixture or command")
    def test_ac11_feedback_needs_match(self):
        self.act("turn lights on",self.fixtures["S03-X22"]["event_id"])
        report=dict(next(iter(self.env.reports.values())),source_command_id="unrelated")
        report["signature"]=model.sign(report,self.key)
        self.assertFalse(self.db.report(self.run,self.loc,report,self.key))
        self.assertEqual("confirmed",self.view()["commands"][0]["status"])
    @skipUnless("lighting" in model.RULES,"requires the lighting feature for its official light fixture or command")
    def test_unmatched_leaves_new_command_pending(self):
        old=self.act("turn lights on","older")
        self.db.pending(self.run,"newer",self.loc,"turn lights on")
        self.db.report(self.run,self.loc,old,self.key)
        self.assertEqual("pending",self.view()["commands"][0]["status"])
    def test_viewer_cannot_act(self):
        with self.assertRaises(control.Denied):self.act("turn lights on",allowed=False)
        self.assertEqual([],self.view()["commands"])
        if "lighting" in model.RULES:
            msg=self.event("S03-X05")
            self.db.accept(self.run,self.loc,msg)
            result=control.apply_rule(self.db,self.run,self.loc,msg,self.key,"gateway",lambda *args:self.fail("untrusted telemetry cannot invoke policy"))
            self.assertIsNone(result)
    @skipUnless("lighting" in model.RULES,"requires the lighting feature for its official light fixture or command")
    def test_ac16_read_restored_same_event(self):
        self.ingest("S03-X26");eid="s03-failure-04";self.db.fault(self.run,"read","*")
        with self.assertRaises(ReadUnavailable):self.db.inspect(self.run,eid,public=True)
        self.db.fault(self.run,"read")
        self.assertEqual(eid,self.db.inspect(self.run,eid,public=True)["processed"]["event_id"])
    @skipUnless("lighting" in model.RULES,"requires the lighting feature for its official light fixture or command")
    def test_reset_is_scoped(self):
        e=self.event("S03-X20",run_id="another-run")
        self.db.accept("another-run",self.loc,e);self.db.reset(self.run)
        self.assertIsNotNone(self.db.inspect("another-run","s03-trace-01")["raw"])
