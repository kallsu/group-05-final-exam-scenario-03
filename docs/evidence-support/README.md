# Group 5 · Smart City evidence

Extract the ZIP into the project folder that contains `group.yml`. Merge its `evidence/` and `docs/` folders with the existing ones. Use this tested project revision as the source for checking implementation references.

**Tested revision** · `db020146d4bf09721fe2e85b470368e28dfba6a1` · 13 December 2026.

## Shared records

- [Group answers](../../evidence/group-answer.yml) cover all seven user stories.
- [Debugging](../../evidence/debugging.yml) records F-01 through F-04 and the live rerun results.
- [Cost and benefit](../../evidence/cost-benefit.yml) records the paired stopwatch experiment. The team’s actual development hours are the outstanding cost input. Record the hours and their source in `one_time_cost.source` when available. Monetary projections also require cost and task-frequency records.

## Stopwatch result

| Manual SQL lookup | Dashboard lookup | Dashboard minus manual |
| ---: | ---: | ---: |
| 53.95 s | 38.68 s | -15.27 s |

The same participant answered LOC-01 in both trials. The dashboard time includes four earlier LOC-02 answers. [Original stopwatch export](live/AC-17/c29b6bac-74f7-4441-bff6-7c19d6779d09/Charlie-stopwatch-run.json) · [Matching SQL, dashboard and broker observations](cases/AC-17.md).

## Acceptance checks

The external MQTT and PostgreSQL recorder completed 26 technical runs across nine cases. AC-17 adds one paired human experiment. The 17 local replay files each contain two passes. Each case below identifies which environment supplied its evidence. [Live run index](live/run-index.json).

| Case | Evidence | Observed result |
| --- | --- | --- |
| [AC-01 · Phone reading](cases/AC-01.md) | External MQTT and PostgreSQL | One 40 lux reading at LOC-01 produced one raw and one processed row. The phone dashboard showed the matching source ID s03-trace-01. |
| [AC-02 · Turn street lights on](cases/AC-02.md) | Local SQLite simulation | An authorised operator turned on the street lights at 40 lux. The simulated device reported on and the dashboard confirmed the action. |
| [AC-03 · Extend the green phase](cases/AC-03.md) | Local SQLite simulation | At 80 vehicles/min, the operator extended the green phase. The signal reported green_45_s. |
| [AC-04 · Extend the crossing](cases/AC-04.md) | Local SQLite simulation | At 20 people/min, the operator extended the crossing. The device reported crossing_30_s. |
| [AC-05 · Lighting threshold](cases/AC-05.md) | Local SQLite simulation | Lighting stayed off at 50 lux. Fresh runs at 49 and 40 lux turned it on. |
| [AC-06 · Traffic threshold](cases/AC-06.md) | External MQTT and PostgreSQL | The green phase stayed at 30 s for 60 vehicles/min. It changed to 45 s at 61 and at 80 vehicles/min. |
| [AC-07 · Crossing threshold](cases/AC-07.md) | External MQTT and PostgreSQL | The crossing stayed at 15 s for 15 people/min. It changed to 30 s at 16 and at 20 people/min. |
| [AC-08 · Show the poor-air warning](cases/AC-08.md) | Local SQLite simulation | At 160 AQI, an authorised operator issued the warning and the simulated display reported warning. |
| [AC-09 · AQI threshold](cases/AC-09.md) | Local SQLite simulation | The display stayed clear at 149 AQI. It reported warning at 150 and 160 AQI. |
| [AC-10 · Stale link and last safe phase](cases/AC-10.md) | Local SQLite simulation | A stale link retained the last safe green phase of 30 s. A new control request received HTTP 409 in the local simulation. |
| [AC-11 · Command feedback](cases/AC-11.md) | External MQTT and PostgreSQL | The independent observer captured the command and its matching report. The command record for s03-command-01 showed confirmed, with the street lights on. |
| [AC-12 · Reject malformed readings](cases/AC-12.md) | External MQTT and PostgreSQL | Both the course malformed input and the crossing-specific input missing its numeric value were rejected. PostgreSQL contained zero raw and zero processed rows for each. |
| [AC-13 · Ignore duplicate delivery](cases/AC-13.md) | External MQTT and PostgreSQL | Two deliveries of s03-failure-01 left one raw row, one processed row and a duplicate trace. |
| [AC-14 · Recover from a failed write](cases/AC-14.md) | External MQTT and PostgreSQL | The failed s03-failure-02 remained raw-only after writes resumed. A fresh post-restore event produced one raw and one processed row. |
| [AC-15 · Reject invalid numeric input](cases/AC-15.md) | External MQTT and PostgreSQL | The supplied invalid value and a crossing-specific invalid number were rejected with a reason. Each produced zero raw and zero processed rows. |
| [AC-16 · Read outage and recovery](cases/AC-16.md) | External MQTT and PostgreSQL | The API returned 200, then 503 during the scoped read failure, then 200 for the same event after recovery. The phone browser showed the error and the recovered reading. |
| [AC-17 · Compare task times](cases/AC-17.md) | Participant stopwatch and live stack | The same participant identified LOC-01 in 53.95 s using the manual SQL lookup and 38.68 s using the dashboard. Dashboard minus manual was -15.27 s. |

## Screenshots and test output

The live folders include 37 original PNGs and the corresponding browser metadata. Each case links to its screenshots. The separate local capture set contains 12 original JPGs. The HTML galleries embed the images so they also display in the course-generated archive.

- [Local dashboard screenshots](dashboard-captures.html) and [capture metadata](capture-index.json).
- [Python city tests](python-city-tests.txt) recorded 23 passes and one stack-dependent skip. [Frontend city tests](node-city-tests.txt) recorded eight passes.
- [Local replay index](checks-index.json) and [local collection details](provenance.json).
- Each live run includes its MQTT observer and action log as UTF-8 JSON Lines in files ending in `.jsonl.txt`. PostgreSQL results, HTTP responses and browser metadata are separate JSON files.

GitHub Actions adds the official run, runtime and test YAML records after the submission pull request merges. The shared records here refer to the tested revision above.
