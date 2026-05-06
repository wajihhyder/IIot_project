import json
import sqlite3
import paho.mqtt.client as mqtt
from datetime import datetime

BROKER = "127.0.0.1"
SENSOR_TOPIC = "iiot/plant/sensors"
ACT_TOPIC    = "iiot/plant/actuators"
CMD_TOPIC    = "iiot/plant/pump_cmd"

db = sqlite3.connect("iot.db", check_same_thread=False)
cur = db.cursor()

def ensure_schema():
    cur.execute("""
    CREATE TABLE IF NOT EXISTS readings(
      ts TEXT, moisture INT, temp INT, humidity INT, light INT, pump INT, mode TEXT
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS watering_log(
      start_ts TEXT, end_ts TEXT, trigger TEXT
    )
    """)
    cur.execute("""
    CREATE TABLE IF NOT EXISTS anomalies(
      ts TEXT, type TEXT, detail TEXT, value INT
    )
    """)
    db.commit()

ensure_schema()

pump_state = 0
manual_override = False
session_start = None
session_trigger = None
last_reading = None
no_rise_count = 0

def log_start(trigger):
    global session_start, session_trigger
    session_start = datetime.now()
    session_trigger = trigger

def log_end():
    global session_start, session_trigger
    if session_start:
        cur.execute(
            "INSERT INTO watering_log VALUES (?,?,?)",
            (session_start.isoformat(), datetime.now().isoformat(), session_trigger or "auto")
        )
        db.commit()
        session_start = None
        session_trigger = None

def log_anomaly(a_type, detail, value):
    cur.execute("INSERT INTO anomalies VALUES (?,?,?,?)",
                (datetime.now().isoformat(), a_type, detail, value))
    db.commit()

def detect_anomalies(curr, prev):
    global no_rise_count
    if prev:
        if prev["moisture"] - curr["moisture"] >= 20:
            log_anomaly("moisture_drop", "Moisture dropped too fast", curr["moisture"])
        if curr["temp"] - prev["temp"] >= 8:
            log_anomaly("temp_spike", "Temperature spiked too fast", curr["temp"])
        if prev["humidity"] - curr["humidity"] >= 15:
            log_anomaly("humidity_drop", "Humidity dropped too fast", curr["humidity"])

def dynamic_thresholds(temp, humidity, light):
    on_th = 30
    off_th = 70
    if temp > 32 and light > 650 and humidity < 40:
        on_th = 40
        off_th = 75
    elif temp > 30 and humidity < 45:
        on_th = 35
        off_th = 72
    return on_th, off_th

def on_message(client, userdata, msg):
    global pump_state, manual_override, last_reading, no_rise_count

    if msg.topic == CMD_TOPIC:
        cmd = msg.payload.decode().strip().lower()
        if cmd == "on":
            manual_override = True
            if pump_state == 0:
                pump_state = 1
                log_start("manual")
        elif cmd == "off":
            if pump_state == 1:
                pump_state = 0
                log_end()
            manual_override = False

        client.publish(ACT_TOPIC, json.dumps({"pump": pump_state, "mode": "manual" if manual_override else "auto"}))
        return

    data = json.loads(msg.payload.decode())
    moisture = data["moisture"]
    temp = data["temp"]
    humidity = data["humidity"]
    light = data["light"]

    if not manual_override:
        on_th, off_th = dynamic_thresholds(temp, humidity, light)
        if moisture < on_th and pump_state == 0:
            pump_state = 1
            log_start("auto")
        elif moisture >= off_th and pump_state == 1:
            pump_state = 0
            log_end()

    # Extra anomaly logic
    if pump_state == 1 and moisture >= 90:
        log_anomaly("overwatering", "Pump running with very high moisture", moisture)

    if pump_state == 1 and last_reading:
        if moisture <= last_reading["moisture"]:
            no_rise_count += 1
        else:
            no_rise_count = 0
        if no_rise_count >= 3:
            log_anomaly("pump_ineffective", "Pump on but moisture not increasing", moisture)
            no_rise_count = 0

    detect_anomalies({"moisture": moisture, "temp": temp, "humidity": humidity}, last_reading)
    last_reading = {"moisture": moisture, "temp": temp, "humidity": humidity}

    mode = "manual" if manual_override else "auto"
    client.publish(ACT_TOPIC, json.dumps({"pump": pump_state, "mode": mode}))

    cur.execute("INSERT INTO readings VALUES (?,?,?,?,?,?,?)",
                (datetime.now().isoformat(), moisture, temp, humidity, light, pump_state, mode))
    db.commit()

    print("EDGE:", data, "PUMP:", pump_state, "MODE:", mode)

client = mqtt.Client()
client.connect(BROKER, 1883, 60)
client.subscribe([(SENSOR_TOPIC, 0), (CMD_TOPIC, 0)])
client.on_message = on_message

print("Gateway running...")
client.loop_forever()
