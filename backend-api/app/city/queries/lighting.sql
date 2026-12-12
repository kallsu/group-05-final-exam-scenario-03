SELECT event_id, location, metric, value, unit, status, observed_at
FROM city_readings
WHERE run_id = ? AND location = ? AND metric = 'lighting'
ORDER BY seen_at DESC, event_id DESC
LIMIT 1
