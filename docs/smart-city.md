# Smart City synthetic junction

This extension adds a city dashboard to the Lesson 11 starter. All locations, readings and actions are simulated. The original dashboard and its MQTT and SQL probes remain available.

## Run locally

Start Docker with Compose, then run the following from the project root.

```sh
docker compose up -d --build --wait --wait-timeout 240
python3 tools/city.py info
python3 tools/city.py key
```

Open http://127.0.0.1:18080/scripts/city/index.html. The dashboard starts as a viewer. To issue commands, paste the locally generated operator token into the password field. Never publish this token or include it in a recording. The API lives under /api/v1/city on the existing backend. On Windows, use py -3 for host Python.

## Independent trace

In a second terminal start the observer before injecting. It subscribes at QoS 1 to the active run’s telemetry, command and reported-state topics. It prints receipt time, topic and payload with signatures omitted.

```sh
python3 tools/city.py observe --seconds 300
```

In the first terminal run the following. The same source ID must appear at the observer, in both database records, in the API and at the phone size.

```sh
python3 tools/city.py inject S03-X20
python3 tools/city.py wait s03-trace-01 processed
python3 tools/city.py inspect s03-trace-01
python3 tools/city.py api-event s03-trace-01
```

Use the published fixture ID with optional JSON overrides (--set), --id, --number or --drop. A new run UUID is applied consistently to the supplied fixture envelope. Fixed source IDs and UTC fixture times are preserved. The simulator sends through its network gateway client. The ingestion client validates the run, location, metric, value and unit before a raw commit, followed by a separate processed write. Each feature query selects from city_readings by current run and location. Duplicate source IDs are recorded without another processed effect.

For a read-only inspection directly in PostgreSQL, get the run using python3 tools/city.py run-id and use psql variables with these statements.

```sql
SELECT event_id, payload, seen_at FROM city_raw WHERE run_id=:'run' AND event_id=:'eid';
SELECT event_id, value, unit, status, observed_at FROM city_readings WHERE run_id=:'run' AND event_id=:'eid';
```

The phone fetches /api/v1/city/locations/LOC-01 and /api/v1/city/locations/LOC-02. GET /api/v1/city/events/{event_id} returns the selected event. A command POST to /api/v1/city/locations/{location}/commands requires the bearer token. The backend stores a pending command and publishes it. The simulated actuator applies it, then reports the original command ID, state and effect. The ingestion client matches the signed report before confirming. python3 tools/city.py state inspects the simulator independently. The CLI waits up to 12 seconds for a processing stage and 15 seconds for a matching command report.

Sensor fixtures X01–X04 use a human-authorised control. The named threshold fixtures X05–X08 go through a pre-authorised simulator rule only when attested by the local gateway. A qualifying threshold publishes a signed MQTT command named rule-<source-event-id>. Use wait-command with that ID to verify the reported state and inspect the environment. An unsigned input cannot drive this policy. Reset before formal comparisons to see the non-triggering adjacent boundary without an earlier effect.

## Faults and reset

- F-01 sends S03-X23 twice. Inspect s03-failure-01 for the duplicate trace and one row per store.
- F-02 starts with both IDs absent. Run fault write-on --id s03-failure-02, inject S03-X24 and wait for write_failed. Turn the fault off and inspect the old ID. Run fresh S03-X24 and inspect s03-failure-02-fresh and the old ID again. The deliberate SQL constraint failure rolls back only the processed write. There is no automatic replay of the old event.
- F-03 injects S03-X25. The rejected ID has a reason and no accepted raw or typed rows.
- F-04 injects S03-X26. Verify the event, enable fault read-on, observe the safe 503 in the API and phone, then use fault read-off and retrieve the same source ID. This controlled fault simulates a read outage in the repository. PostgreSQL itself continues to run.
- Coordinate with the group and finish in-flight messages before python3 tools/city.py reset --this-run. It clears only the active run’s city tables and restores two seeded simulator locations. Use a fresh IOT_RUN_ID and recreate the three city-dependent services for a fully independent repeat.

## External MQTT and cost comparison

For the course broker, set IOT_RUN_ID to a fresh UUID and CITY_MQTT_HOST to test.mosquitto.org. Recreate backend, city-ingest and city-simulator with docker compose up -d --wait --force-recreate backend city-ingest city-simulator. Confirm the host with the info command and start a new observer before injection. Topics use 128-354/s03/{run_id}/{telemetry|command|state}/{device_id} with UTF-8 JSON and QoS 1. Use only synthetic data. Public telemetry is observable and can be spoofed. Signed commands and reports are a lab safeguard. Never connect actual city devices. The local simulator’s admin endpoint is loopback-only inside its container.

For the timing experiment use seed-air. Show manual-air for manual lookup and the dashboard’s two-location AQI overview for the prototype. Start both measurements at task presentation and stop at the correct identification. Log actual seconds and development hours. Use prototype minus baseline and leave unsupported annual figures null.

## Tests

Run python3 -m unittest discover -s tests -p "test_city_*.py" -v and node --test tests/test_city_frontend.mjs. The Python feature tests use a standalone SQLite test database. With the Docker stack running on an online seed, run python3 tools/city_smoke.py for a PostgreSQL, MQTT, API, device and web route smoke test with unique synthetic IDs. The course’s STACK_TEST_RUNTIME pass also exercises that path. Phone layout, public-broker delivery and human task timings still need direct observations.
