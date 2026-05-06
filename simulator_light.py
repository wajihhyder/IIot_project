import time
import json
import math
import random
import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
TOPIC = "iiot/plant/sensor/light"

client = mqtt.Client()
client.connect(BROKER, 1883, 60)

t = 0
while True:
    light = int(450 + 220 * math.sin(t / 20) + random.randint(-15, 15))

    payload = {"light": light}
    client.publish(TOPIC, json.dumps(payload))
    print("LIGHT:", payload)

    t += 1
    time.sleep(2)
