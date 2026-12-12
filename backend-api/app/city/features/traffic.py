from ..model import metric_value

KEY = 'traffic'
UNIT = 'vehicles/min'
ACTION = 'extend green phase'
REPORT = 'green_45_s'
EFFECT_KEY = 'green_phase_s'
EFFECT = 45
ACTIVE = 'heavy'

def matches(event):
    return event.get("sensor_field")=='traffic_count' or 'traffic_count_vehicles_min' in event

def read(event):
    value=metric_value(event,'traffic_count_vehicles_min',UNIT)
    return value, ACTIVE if value > 60 else "normal"

def apply(location):
    location[EFFECT_KEY]=EFFECT
