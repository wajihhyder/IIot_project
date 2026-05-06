import time
import json
import random
import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
TOPIC = "iiot/plant/sensor/moisture"

client = mqtt.Client()
client.connect(BROKER, 1883, 60)

soil = 55

while True:
    soil += random.uniform(-2.0, 2.0)
    soil = max(0, min(100, soil))

    payload = {"moisture": int(soil)}
    client.publish(TOPIC, json.dumps(payload))
    print("MOISTURE:", payload)

    time.sleep(2)
