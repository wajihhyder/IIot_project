import time
import json
import math
import random
import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
TOPIC = "iiot/plant/sensor/temphum"

client = mqtt.Client()
client.connect(BROKER, 1883, 60)

t = 0
while True:
    temp = int(27 + 6 * math.sin(t / 30) + random.randint(-1, 1))
    humidity = int(60 + 18 * math.cos(t / 40) + random.randint(-2, 2))

    payload = {"temp": temp, "humidity": humidity}
    client.publish(TOPIC, json.dumps(payload))
    print("TEMP/HUM:", payload)

    t += 1
    time.sleep(2)
