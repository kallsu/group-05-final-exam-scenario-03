CREATE TABLE IF NOT EXISTS city_raw (
 run_id TEXT NOT NULL, event_id TEXT NOT NULL, location TEXT NOT NULL,
 seen_at TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY (run_id,event_id)
);
CREATE TABLE IF NOT EXISTS city_readings (
 run_id TEXT NOT NULL, event_id TEXT NOT NULL, location TEXT NOT NULL, metric TEXT NOT NULL,
 value DOUBLE PRECISION, unit TEXT NOT NULL, status TEXT NOT NULL, observed_at TEXT NOT NULL,
 seen_at TEXT NOT NULL, PRIMARY KEY (run_id,event_id),
 FOREIGN KEY (run_id,event_id) REFERENCES city_raw(run_id,event_id)
);
CREATE INDEX IF NOT EXISTS city_reading_lookup ON city_readings(run_id,location,metric,seen_at);
CREATE TABLE IF NOT EXISTS city_commands (
 run_id TEXT NOT NULL, event_id TEXT NOT NULL, location TEXT NOT NULL, action TEXT NOT NULL,
 status TEXT NOT NULL, reported_state TEXT, effect TEXT, issued_at TEXT NOT NULL,
 PRIMARY KEY (run_id,event_id)
);
CREATE TABLE IF NOT EXISTS city_trace (
 run_id TEXT NOT NULL, event_id TEXT NOT NULL, stage TEXT NOT NULL, detail TEXT NOT NULL, at_time TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS city_trace_lookup ON city_trace(run_id,event_id);
CREATE TABLE IF NOT EXISTS city_faults (
 run_id TEXT NOT NULL, kind TEXT NOT NULL, target TEXT NOT NULL, PRIMARY KEY(run_id,kind)
);
