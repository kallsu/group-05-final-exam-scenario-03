"""Air-quality rules for the two simulated junctions."""
from ..model import metric_value

KEY = "air"
FIELD = "air_quality_index"
UNIT = "AQI"
WARNING_AQI = 150
ACTIVE = "poor air"
ACTION = "show poor-air warning"
REPORT = "warning"
EFFECT_KEY = "display"
EFFECT = "warning"


def matches(event):
    """Accept the sensor-field form and the named field used by the rule fixture."""
    return event.get("sensor_field") == FIELD or FIELD in event


def read(event):
    value = metric_value(event, FIELD, UNIT)
    status = ACTIVE if value >= WARNING_AQI else "normal"
    return value, status


def apply(location):
    """Update only this simulated display when the device accepts the command."""
    location[EFFECT_KEY] = EFFECT