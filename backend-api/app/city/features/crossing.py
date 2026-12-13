from ..model import metric_value

KEY = 'crossing'
UNIT = 'persons/min'
ACTION = 'extend crossing phase'
REPORT = 'crossing_30_s'
EFFECT_KEY = 'crossing_s'
EFFECT = 30
ACTIVE = 'busy'

def matches(event):
    return event.get("sensor_field")=='pedestrian_count' or 'pedestrian_count_persons_min' in event

def read(event):
    value=metric_value(event,'pedestrian_count_persons_min',UNIT)
    return value, ACTIVE if value > 15 else "normal"

def apply(location):
    location[EFFECT_KEY]=EFFECT
