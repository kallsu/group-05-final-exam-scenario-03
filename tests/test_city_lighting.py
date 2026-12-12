from city_support import Lab


class LightingTests(Lab):
    def test_ac01_fixed_phone_source(self):
        self.ingest("S03-X20")
        reading = self.view()["readings"]["lighting"]
        self.assertEqual(
            (reading["event_id"], reading["value"], reading["unit"]),
            ("s03-trace-01", 40, "lux"),
        )
        self.assertIsNotNone(self.db.inspect(self.run, "s03-trace-01")["raw"])

    def test_ac02_command_changes_device(self):
        self.ingest("S03-X01")
        self.assertEqual("on", self.act("turn lights on")["state"])
        self.assertEqual("on", self.env.places[self.loc]["street_lights"])

    def test_ac05_threshold_is_strict(self):
        self.edges(
            "S03-X05", "ambient_light_lux", [49, 50],
            ["dark", "normal"], "lighting",
        )

    def test_ac13_duplicate_has_one_effect(self):
        event_id = "s03-failure-01"
        self.assertEqual("processed", self.ingest("S03-X23"))
        self.assertEqual("duplicate", self.ingest("S03-X23"))

        with self.db.tx() as query:
            for table in ("city_raw", "city_readings"):
                row = query(
                    f"SELECT count(*) AS n FROM {table} WHERE run_id=? AND event_id=?",
                    (self.run, event_id),
                ).fetchone()
                self.assertEqual(1, row["n"])

        trace = self.db.inspect(self.run, event_id)["trace"]
        self.assertIn("duplicate", [row["stage"] for row in trace])
