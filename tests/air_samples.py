"""Run the S03 air fixtures through the project logic with temporary SQLite storage."""
import argparse
import json
import secrets
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend-api"))
from app.city import control, model
from app.city.store import Store


def capture():
    fixtures = json.loads((ROOT / "fixtures/scenario-cases.yml").read_text(encoding="utf-8-sig"))
    payload = {item["id"]: item["payload"] for item in fixtures["fixtures"]}
    run = str(uuid4())
    device_key, gateway_key = secrets.token_hex(16), secrets.token_hex(16)
    places = ("LOC-01", "LOC-02")

    with tempfile.TemporaryDirectory(prefix="s03-air-") as folder:
        db = Store("sqlite:" + str(Path(folder) / "air.sqlite"))
        db.initialize()
        device = model.CityEnvironment(run, device_key)

        def reset():
            db.reset(run)
            device.reset()

        def receive(event):
            device.input(event)
            result = db.accept(run, event["device_id"], event)
            if result != "processed":
                raise ValueError("Expected a processed reading, got " + result)

        def snapshot(eid=None):
            # Keep only application observations. No keys, signatures or tokens leave this run.
            snap = {"locations": {p: db.dashboard(run, p) for p in places},
                    "displays": {p: device.places[p]["display"] for p in places}}
            if eid:
                stored = db.inspect(run, eid)
                with db.tx() as q:
                    counts = [q("SELECT COUNT(*) AS n FROM " + table +
                                " WHERE run_id=? AND event_id=?", (run, eid)).fetchone()["n"]
                              for table in ("city_raw", "city_readings")]
                raw = json.loads(stored["raw"]["payload"]) if stored["raw"] else {}
                snap["event"] = {"id": eid, "raw_rows": counts[0], "processed_rows": counts[1],
                                 "raw_value": raw.get("value", raw.get("air_quality_index")),
                                 "processed_value": stored["processed"]["value"] if stored["processed"] else None}
            return snap

        def complete(run_name, place, message):
            report = device.apply(message, place)
            if not report or not db.report(run_name, place, report, device_key):
                raise ValueError("Matching device report was not confirmed")

        event = dict(payload["S03-X04"], run_id=run)
        eid = event["event_id"]
        receive(event)
        direct = {"ready": snapshot(eid)}
        pending = []
        control.request_command(db, run, places[0], "show poor-air warning", "air-operator-08",
                                True, device_key, lambda r, p, msg: pending.append((r, p, msg)))
        direct["pending"] = snapshot(eid)
        complete(*pending.pop())
        direct["confirmed"] = snapshot(eid)

        boundary = []
        for value in (149, 150, 160):
            reset()
            event = dict(payload["S03-X08"], run_id=run, air_quality_index=value)
            event = control.gateway_envelope(event, gateway_key)
            receive(event)
            control.apply_rule(db, run, places[0], event, device_key, gateway_key, complete)
            boundary.append(snapshot(event["event_id"]))

        reset()
        for fixture, place, aqi in (("S03-X30", places[0], 160), ("S03-X31", places[1], 40)):
            task = payload[fixture]
            receive(dict(run_id=run, device_id=place, event_id=task["event_id"],
                         timestamp=task["timestamp"], sensor_field="air_quality_index",
                         value=aqi, unit="AQI"))
        with db.tx() as q:
            manual = [dict(row) for row in q(
                "SELECT location,event_id,value,unit FROM city_readings WHERE run_id=? "
                "AND event_id IN (?,?) ORDER BY location", (run, "s03-cost-30", "s03-cost-31")
            ).fetchall()]
        timing = snapshot()
        timing["manual"] = manual
        return {"direct": direct, "boundary": boundary, "timing": timing}


def explain(samples):
    direct = samples["direct"]
    row = direct["ready"]["locations"]["LOC-01"]["readings"]["air"]
    ev = direct["ready"]["event"]
    print("AC-08 |", row["location"], "|", row["event_id"], "|", format(row["value"], "g"),
          row["unit"], "| raw", ev["raw_rows"], "/ processed", ev["processed_rows"])
    for name in ("ready", "pending", "confirmed"):
        snap = direct[name]
        cmd = snap["locations"]["LOC-01"]["commands"]
        feedback = cmd[0]["status"] if cmd else "no command"
        print("       ", feedback, "| display", snap["displays"]["LOC-01"])
    for snap in samples["boundary"]:
        row = snap["locations"]["LOC-01"]["readings"]["air"]
        print("AC-09 |", format(row["value"], "g"), "AQI |", row["status"],
              "| display", snap["displays"]["LOC-01"])
    for row in samples["timing"]["manual"]:
        card = samples["timing"]["locations"][row["location"]]["readings"]["air"]
        print("AC-17 |", row["location"], "| SQL", format(row["value"], "g"),
              "| dashboard", format(card["value"], "g"), card["unit"], "|", card["status"])
    print("Human stopwatch times were not measured. No MQTT or Docker services were contacted.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Emit the local observations for a frontend test.")
    args = parser.parse_args()
    result = capture()
    if args.json:
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    else:
        explain(result)
