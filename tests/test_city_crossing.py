from city_support import Lab
class CrossingTests(Lab):
    def test_ac04_crossing(self):
        self.ingest("S03-X03");self.assertEqual(20,self.view()["readings"]["crossing"]["value"])
        self.assertEqual("crossing_30_s",self.act("extend crossing phase")["state"])
        self.assertEqual(30,self.env.places[self.loc]["crossing_s"])
    def test_ac07_boundary_and_zero(self):
        self.edges("S03-X07","pedestrian_count_persons_min",[0,15,16],["normal","normal","busy"],"crossing")
    def test_ac12_bad_and_missing(self):
        for e in [self.event("S03-X21"),self.event("S03-X03",event_id="missing")]:
            if e["event_id"]=="missing":del e["value"]
            self.assertEqual("rejected",self.db.accept(self.run,self.loc,e))
            evidence=self.db.inspect(self.run,e["event_id"])
            self.assertIsNone(evidence["raw"]);self.assertIsNone(evidence["processed"])
    def test_ac15_invalid_numeric(self):
        self.assertEqual("rejected",self.ingest("S03-X25"))
        e=self.db.inspect(self.run,"s03-failure-03")
        self.assertIsNone(e["raw"]);self.assertIsNone(e["processed"]);self.assertEqual("rejected",e["trace"][0]["stage"])
