# S03 · Smart City

Monitor simulated public lighting, traffic and air quality across locations Staff need timely condition signals without live municipal control systems. Deterministic visibility of lighting, crossing and air warning state.

The [Lesson 11 starter](README.md#start-the-stack) is the baseline. Lesson 11 starter has connected-home telemetry, SQL, browser views and manual AC/fan command feedback. Extend that stack to one reusable synthetic location model with light, traffic count, pedestrian count and air-quality inputs, deterministic signal timing, public warning display and connection alert. Implement the assessed behaviour as student work.

Use synthetic location codes and aggregate counts only, without cameras, people or live municipal infrastructure; restrict control and state public-safety limits.

Use US and AC codes in issues; cite case, requirement and fixture IDs from the [fixture matrix](fixtures/scenario-cases.yml). Record event IDs, expected and observed results and broker, raw, SQL, browser and log evidence.

## US-01 — Read current conditions from a phone

As a municipal operator, I want to see the latest readings on my phone so that I can decide where to act first.

Trace `S03-C20` · `S03-R20` · `S03-X20`.

```gherkin
Scenario: AC-01 S03-C20
  Given Scoped external broker and clean local SQL.
  When Publish the fixed event and inspect the independent MQTT observation, raw row and SQL row.
  And Reload the dashboard in a named smartphone profile with a 390 px-wide portrait viewport.
  Then One raw and one SQL row for s03-trace-01, processed 40 lux; phone browser shows the same source event ID, value and unit.
```

The dashboard must adapt to the smartphone viewport. The operator must be able to find LOC-01 and read the labels, event ID `s03-trace-01`, value `40 lux` and status without zooming or horizontal page scrolling. Text and controls must remain free of clipping and overlap.

In the same phone viewport, use the dashboard to turn the street lights on in AC-02. Confirm that the control is reachable and operable and that the command feedback and reported state (street lights report on) are visible. Also verify that the dashboard retrieval error in AC-16 is readable in the phone layout.

Record the submitted revision, browser, smartphone profile, viewport dimensions and orientation, reading shown, control exercised and observed outcome. Capture any failure with a screenshot or reproducible description, then rerun the affected check after fixing it.

## US-02 — Keep junctions lit and moving

As a municipal operator, I want to adjust lighting and signal timings in response to local demand so that a simulated junction can respond as conditions change.

Trace `S03-C01` · `S03-R01` · `S03-X01`.

```gherkin
Scenario: AC-02 S03-C01
  Given Synthetic LOC-01 ambient_light is 40 lux, satisfying below 50 lux.
  When Inject S03-X01 and issue authorised turn lights on network command.
  Then street lights reports on; street illumination state becomes on; SQL and browser show 40 lux for the same event ID.
```

Trace `S03-C02` · `S03-R02` · `S03-X02`.

```gherkin
Scenario: AC-03 S03-C02
  Given Synthetic LOC-01 traffic_count is 80 vehicles/min, satisfying above 60 vehicles/min.
  When Inject S03-X02 and issue authorised extend green phase network command.
  Then traffic signal reports green_45_s; green phase becomes 45 s; SQL and browser show 80 vehicles/min for the same event ID.
```

Trace `S03-C03` · `S03-R03` · `S03-X03`.

```gherkin
Scenario: AC-04 S03-C03
  Given Synthetic LOC-01 pedestrian_count is 20 persons/min, satisfying above 15 persons/min.
  When Inject S03-X03 and issue authorised extend crossing phase network command.
  Then pedestrian-crossing signal reports crossing_30_s; crossing phase becomes 30 s; SQL and browser show 20 persons/min for the same event ID.
```

Trace `S03-C05` · `S03-R05` · `S03-X05`.

```gherkin
Scenario: AC-05 S03-C05
  Given Fixed synthetic fields: {"ambient_light_lux": 40}.
  When Inject the fixture and inspect raw, SQL, browser and reported state; reset and test the adjacent boundary described by the rule.
  Then street lights on below 50 lux; SQL/browser agree on source event ID and status.
```

Trace `S03-C06` · `S03-R06` · `S03-X06`.

```gherkin
Scenario: AC-06 S03-C06
  Given Fixed synthetic fields: {"traffic_count_vehicles_min": 80}.
  When Inject the fixture and inspect raw, SQL, browser and reported state; reset and test the adjacent boundary described by the rule.
  Then green phase 45 s for 80 vehicles/min; SQL/browser agree on source event ID and status.
```

Trace `S03-C07` · `S03-R07` · `S03-X07`.

```gherkin
Scenario: AC-07 S03-C07
  Given Fixed synthetic fields: {"pedestrian_count_persons_min": 20}.
  When Inject the fixture and inspect raw, SQL, browser and reported state; reset and test the adjacent boundary described by the rule.
  Then crossing phase 30 s for 20 persons/min; SQL/browser agree on source event ID and status.
```

## US-03 — Warn people when air quality is poor

As a municipal operator, I want a warning on the public display when air quality deteriorates so that people at that location see the change.

Trace `S03-C04` · `S03-R04` · `S03-X04`.

```gherkin
Scenario: AC-08 S03-C04
  Given Synthetic LOC-01 air_quality_index is 160 AQI, satisfying AQI at least 150.
  When Inject S03-X04 and issue authorised show poor-air warning network command.
  Then public warning display reports warning; public display shows poor-air warning; SQL and browser show 160 AQI for the same event ID.
```

Trace `S03-C08` · `S03-R08` · `S03-X08`.

```gherkin
Scenario: AC-09 S03-C08
  Given Fixed synthetic fields: {"air_quality_index": 160}.
  When Inject the fixture and inspect raw, SQL, browser and reported state; reset and test the adjacent boundary described by the rule.
  Then poor-air warning visible for AQI 160; SQL/browser agree on source event ID and status.
```

## US-04 — Keep the last safe timing visible

As a municipal operator, I want a stale-link alert and the last safe timing so that I know which junction needs a connection check.

Trace `S03-C09` · `S03-R09` · `S03-X09`.

```gherkin
Scenario: AC-10 S03-C09
  Given Fixed synthetic fields: {"last_green_phase_s": 30, "link_state": "stale", "location_id": "LOC-01"}.
  When Inject the fixture and inspect raw, SQL, browser and reported state; reset and test the adjacent boundary described by the rule.
  Then stale alert shown; last safe green phase remains 30 s; SQL/browser agree on source event ID and status.
```

## US-05 — Confirm the result of a remote command

As a municipal operator, I want a state report from the device so that I can verify the effect of an accepted command.

Trace `S03-C22` · `S03-R22` · `S03-X22`.

```gherkin
Scenario: AC-11 S03-C22
  Given Authorised operator and synthetic device.
  When Send network command and observe state topic and updated process value.
  Then Command accepted; street lights reports on and street illumination state becomes on.
```

## US-06 — Trace a reading and verify recovery

As a system operator, I want to find where a reading failed so that I can explain what happened and check that service has recovered.

Trace `S03-C21` · `S03-R21` · `S03-X21`.

```gherkin
Scenario: AC-12 S03-C21
  Given Required numeric value is missing.
  When Inject malformed JSON value through simulator.
  Then Rejected; no raw row and no SQL row for event ID.
```

### F-01 · Reliability investigation

Trace `S03-C23` · `S03-R23` · `S03-X23`.

```gherkin
Scenario: AC-13 S03-C23
  Given Clean synthetic run with known event-ID lookup.
  When Publish same event ID twice
  Then Exactly one raw and one SQL record; duplicate recorded without duplicate effect.
```

Inspect: Capture independent MQTT observation, raw/SQL event-ID queries, service status, safe API response and post-recovery query. Reset and rerun: Restore service/write path, clear only this synthetic run, restart from documented seed and rerun the same fixture.

### F-02 · Reliability investigation

Trace `S03-C24` · `S03-R24` · `S03-X24`.

```gherkin
Scenario: AC-14 S03-C24
  Given Clean run; failed and fresh event IDs absent from raw and SQL.
  When Inject one SQL write failure for failed ID, restore writes, query failed ID, then publish fresh post-restore ID.
  Then Failed ID: raw present, SQL absent (missed unless explicit documented replay is run). Fresh ID: one raw and one SQL row. Evidence states whether failed ID was missed or recovered; no implicit retry claim.
```

Inspect: Record independent MQTT observation, raw and SQL queries for both failed and fresh IDs, injected write error, restore action and any explicit replay command. Reset and rerun: Clear only the scoped synthetic run, restore database writes, verify both IDs absent, then run failed-write and fresh-event sequence again.

### F-03 · Reliability investigation

Trace `S03-C25` · `S03-R25` · `S03-X25`.

```gherkin
Scenario: AC-15 S03-C25
  Given Clean synthetic run with known event-ID lookup.
  When Publish invalid numeric field
  Then Rejected with reason; neither raw nor SQL row created.
```

Inspect: Capture independent MQTT observation, raw/SQL event-ID queries, service status, safe API response and post-recovery query. Reset and rerun: Restore service/write path, clear only this synthetic run, restart from documented seed and rerun the same fixture.

### F-04 · Reliability investigation

Trace `S03-C26` · `S03-R26` · `S03-X26`.

```gherkin
Scenario: AC-16 S03-C26
  Given Clean synthetic run with known event-ID lookup.
  When Stop SQL read or inject read failure
  Then API returns safe HTTP 503 without internal details; after restart, same event is readable.
```

Inspect: Capture independent MQTT observation, raw/SQL event-ID queries, service status, safe API response and post-recovery query. Reset and rerun: Restore service/write path, clear only this synthetic run, restart from documented seed and rerun the same fixture.

## US-07 — Measure the time saved on a routine check

As a team lead, I want to compare the manual task with the prototype so that I can judge whether the change saves staff time.

Trace `S03-C30` · `S03-R30` · `S03-X30` · `S03-X31`.

```gherkin
Scenario: AC-17 S03-C30
  Given Fixed synthetic task: LOC-01 AQI 160; LOC-02 AQI 40. Correct answer: LOC-01 requires poor-air warning.
  When Present the identical task to the same role; time manual baseline and implemented prototype from task presentation to correct answer with the same stopwatch procedure.
  Then Record two observed elapsed times in s and their prototype-minus-baseline difference in s; answer is correct in both runs. Before execution, elapsed times and difference are null; annual net/payback remain null without sourced frequency/cost data.
```

## Workstreams

| Workstream | Handoff | Verification |
| --- | --- | --- |
| W1 · Device and gateway | Publish typed telemetry and accept scoped commands | S03-C01, S03-C23 (F-01) |
| W2 · Ingestion and raw storage | Broker event ID into accepted raw row | S03-C02, S03-C24 (F-02) |
| W3 · Processing and SQL | Raw event ID into typed SQL row | S03-C03, S03-C25 (F-03) |
| W4 · Dashboard and control | SQL result to browser and network command to reported effect | S03-C04, S03-C26 (F-04) |
| W5 · Failure and recovery | Orchestrate service boundaries and reset | S03-C20, S03-C30 (shared) |
| W6 · Reproducibility and cost | Two clean runs, comparison and ZIP | S03-C20, S03-C30 (shared) |

## Implementation and evidence

Use synthetic data and QoS 1 UTF-8 JSON over `128-354/s03/{run_id}`. Observe independently; separate telemetry, command and reported state. Document injection, read-only raw and SQL queries, dashboard, permissions, reset and timeouts. See [student guide](STUDENT-GUIDE.md), [rubric](RUBRIC.md), and [fixtures](fixtures/scenario-cases.yml).

For the cost experiment use the same operator, task presentation and stopwatch for baseline and prototype; record measured seconds and prototype minus baseline. Record actual development hours and supported cost inputs in `evidence/cost-benefit.yml`; leave unsupported projections null.
