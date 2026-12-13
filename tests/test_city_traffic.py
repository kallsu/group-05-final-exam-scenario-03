from city_support import Lab
class TrafficTests(Lab):
    def test_ac03_count_and_green(self):
        self.ingest("S03-X02");self.assertEqual(80,self.view()["readings"]["traffic"]["value"])
        self.assertEqual(45,self.act("extend green phase")["effect"])
    def test_ac06_boundary(self):
        self.edges("S03-X06","traffic_count_vehicles_min",[60,61],["normal","heavy"],"traffic")
    def test_ac14_failed_and_fresh_are_different(self):
        eid="s03-failure-02";self.db.fault(self.run,"write",eid)
        self.assertEqual("write_failed",self.ingest("S03-X24"))
        self.db.fault(self.run,"write")
        old=self.db.inspect(self.run,eid);self.assertIsNotNone(old["raw"]);self.assertIsNone(old["processed"])
        fresh=dict(self.fixtures["S03-X24"]["fresh_payload"],run_id=self.run)
        self.assertEqual("processed",self.db.accept(self.run,self.loc,fresh))
        self.assertIsNotNone(self.db.inspect(self.run,eid+"-fresh")["processed"])
        self.assertIsNone(self.db.inspect(self.run,eid)["processed"])
