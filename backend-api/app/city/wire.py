"""QoS 1 network transport. The observer is always a separate client."""
import json
import os
import time
import uuid
from threading import Event
from . import settings

def connect(role,subscriptions=(),handler=None):
    import paho.mqtt.client as mqtt
    ready=Event()
    run=settings.run_id()
    client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id=f"s03-{run}-{role}",protocol=mqtt.MQTTv311)
    def on_connect(c,userdata,flags,reason,props):
        if reason.is_failure: return
        if subscriptions:c.subscribe([(p,1) for p in subscriptions])
        else:ready.set()
    def subscribed(c,userdata,mid,reason,props):
        if not any(r.is_failure for r in reason):ready.set()
    def message(c,userdata,msg):
        if msg.retain or len(msg.payload)>16384:return
        try:
            event=json.loads(msg.payload.decode("utf-8"),parse_constant=lambda _:(_ for _ in ()).throw(ValueError("number")))
            if not isinstance(event,dict):return
            if handler:handler(msg.topic,event)
        except Exception as exc: print("city message not processed:",type(exc).__name__,flush=True)
    client.on_connect=on_connect;client.on_subscribe=subscribed;client.on_message=message
    client.connect(settings.host(),int(os.environ.get("CITY_MQTT_PORT","1883")),keepalive=35)
    client.loop_start()
    if not ready.wait(12):
        client.disconnect();client.loop_stop();raise TimeoutError("broker not ready")
    return client

def send(client,path,doc,wait=True):
    result=client.publish(path,json.dumps(doc,allow_nan=False,ensure_ascii=False).encode("utf-8"),qos=1,retain=False)
    if wait:
        result.wait_for_publish(timeout=6)
        if not result.is_published():raise TimeoutError("no broker acknowledgement")
    elif result.rc!=0:raise OSError("state publication not queued")

def publish_command(run,loc,msg):
    client=connect("api-"+uuid.uuid4().hex[:8])
    try:send(client,settings.topic(run,"command",loc),msg)
    finally:client.disconnect();client.loop_stop()
