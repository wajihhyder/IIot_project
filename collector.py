import json
import time
import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
OUT_TOPIC = "iiot/plant/sensors"

latest = {"moisture": None, "temp": None, "humidity": None, "light": None}

def on_message(client, userdata, msg):
    global latest
    data = json.loads(msg.payload.decode())

    if "moisture" in data:
        latest["moisture"] = data["moisture"]
    if "temp" in data:
        latest["temp"] = data["temp"]
    if "humidity" in data:
        latest["humidity"] = data["humidity"]
    if "light" in data:
        latest["light"] = data["light"]

client = mqtt.Client()
client.connect(BROKER, 1883, 60)
client.subscribe("iiot/plant/sensor/#")
client.on_message = on_message
client.loop_start()

while True:
    if all(v is not None for v in latest.values()):
        client.publish(OUT_TOPIC, json.dumps(latest))
        print("COLLECTOR ->", latest)
    time.sleep(2)
