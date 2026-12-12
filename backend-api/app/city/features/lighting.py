from ..model import metric_value

KEY = "lighting"
UNIT = "lux"
ACTION = "turn lights on"
REPORT = "on"
EFFECT_KEY = "street_lights"
EFFECT = "on"
ACTIVE = "dark"


def matches(event):
    return (
        event.get("sensor_field") == "ambient_light"
        or "ambient_light_lux" in event
    )


def read(event):
    value = metric_value(event, "ambient_light_lux", UNIT)
    return value, ACTIVE if value < 50 else "normal"


def apply(location):
    location[EFFECT_KEY] = EFFECT
