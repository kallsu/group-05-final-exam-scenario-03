"""Charlie's Scenario 03 acceptance checks using a fresh local database per test."""
import json

from city_support import Lab
from app.city import control


class AirTests(Lab):
    def test_ac08_warning(self):
        source = self.fixtures["S03-X04"]["event_id"]
        self.assertEqual(self.ingest("S03-X04"), "processed")

        event = self.db.inspect(self.run, source)
        raw = json.loads(event["raw"]["payload"])
        card = self.view()["readings"]["air"]
        for row in (raw, event["processed"], card):
            self.assertEqual((row["event_id"], row["value"], row["unit"]), (source, 160, "AQI"))
        self.assertEqual(card["status"], "poor air")
        self.assertEqual(self.env.places[self.loc]["display"], "clear")
        self.assertEqual(self.view()["commands"], [])

        command_id = "air-operator-08"
        queued = []
        accepted = control.request_command(
            self.db, self.run, self.loc, "show poor-air warning", command_id,
            True, self.key, lambda run, location, message: queued.append(message)
        )
        self.assertEqual(accepted["status"], "accepted")
        self.assertEqual(self.view()["commands"][0]["status"], "pending")
        self.assertEqual(self.env.places[self.loc]["display"], "clear")

        report = self.env.apply(queued[0], self.loc)
        self.assertEqual((report["source_command_id"], report["state"]), (command_id, "warning"))
        self.assertTrue(self.db.report(self.run, self.loc, report, self.key))
        command = self.view()["commands"][0]
        self.assertEqual((command["status"], command["reported_state"]), ("confirmed", "warning"))
        self.assertEqual(self.env.places[self.loc]["display"], "warning")
        self.assertEqual(self.env.places["LOC-02"]["display"], "clear")

    def test_ac09_threshold_includes_150(self):
        source = self.fixtures["S03-X08"]["event_id"]
        cases = [(149, "normal", "clear"), (150, "poor air", "warning"), (160, "poor air", "warning")]
        for value, status, display in cases:
            with self.subTest(aqi=value):
                # The shared edge test resets the database and both devices before each value.
                self.edges("S03-X08", "air_quality_index", [value], [status], "air")
                event = self.db.inspect(self.run, source)
                self.assertEqual(json.loads(event["raw"]["payload"])["air_quality_index"], value)
                self.assertEqual(event["processed"]["value"], value)
                row = self.view()["readings"]["air"]
                self.assertEqual((row["event_id"], row["value"], row["status"]), (source, value, status))
                self.assertEqual(self.env.places[self.loc]["display"], display)

    def test_ac17_input_pair_only(self):
        # The two official task fixtures describe the trials. Seed their IDs as AQI readings.
        for fixture, place, value in [("S03-X30", "LOC-01", 160), ("S03-X31", "LOC-02", 40)]:
            trial = self.fixtures[fixture]
            self.assertIsNone(trial["elapsed_s"])
            self.assertEqual(self.ingest("S03-X04", device_id=place, event_id=trial["event_id"],
                                         value=value, timestamp=trial["timestamp"]), "processed")
        with self.db.tx() as query:
            baseline = query(
                "SELECT location,event_id,value,unit FROM city_readings WHERE run_id=? "
                "AND event_id IN (?,?) ORDER BY location",
                (self.run, "s03-cost-30", "s03-cost-31")
            ).fetchall()
        cards = [self.db.dashboard(self.run, loc)["readings"]["air"] for loc in ("LOC-01", "LOC-02")]
        expected = [("LOC-01", "s03-cost-30", 160, "AQI"), ("LOC-02", "s03-cost-31", 40, "AQI")]
        for method in (baseline, cards):
            self.assertEqual([tuple(row[key] for key in ("location", "event_id", "value", "unit"))
                              for row in method], expected)
        self.assertEqual([r["location"] for r in cards if r["status"] == "poor air"], ["LOC-01"])

    def test_viewer_cannot_request_a_warning(self):
        self.ingest("S03-X04")
        with self.assertRaises(control.Denied):
            self.act("show poor-air warning", allowed=False)
        self.assertEqual(self.view()["commands"], [])
        self.assertEqual(self.env.places[self.loc]["display"], "clear")

    def test_warning_cannot_be_applied_to_a_normal_location(self):
        self.ingest("S03-X04")
        self.ingest("S03-X04", device_id="LOC-02", event_id="air-clear", value=40)
        with self.assertRaises(control.Conflict):
            control.request_command(self.db, self.run, "LOC-02", "show poor-air warning",
                                    "air-wrong-location", True, self.key,
                                    lambda *_: self.fail("No command should be published"))
        self.assertEqual(self.db.dashboard(self.run, "LOC-02")["commands"], [])
        self.assertEqual(self.env.places["LOC-02"]["display"], "clear")

    def test_query_selects_only_the_latest_air_in_the_current_run_and_location(self):
        self.ingest("S03-X04")
        self.ingest("S03-X04", device_id="LOC-02", event_id="other-location", value=40)
        self.ingest("S03-X04", event_id="updated-reading", value=151)
        other = self.event("S03-X04", run_id="another-run", event_id="other-run", value=20)
        self.assertEqual(self.db.accept("another-run", self.loc, other), "processed")
        row = self.view()["readings"]["air"]
        self.assertEqual((row["event_id"], row["value"]), ("updated-reading", 151))
