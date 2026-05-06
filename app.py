from flask import Flask, jsonify, render_template, request
import sqlite3
import json
import paho.mqtt.client as mqtt

app = Flask(__name__)
BROKER = "127.0.0.1"
CMD_TOPIC = "iiot/plant/pump_cmd"
SENSOR_TOPIC = "iiot/plant/sensors"

mqtt_client = mqtt.Client()
mqtt_client.connect(BROKER, 1883, 60)
mqtt_client.loop_start()

def get_db():
    return sqlite3.connect("iot.db")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/charts")
def charts():
    return render_template("charts.html")

@app.route("/api/latest")
def latest():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM readings ORDER BY ts DESC LIMIT 1")
    row = cur.fetchone()
    db.close()
    if not row:
        return jsonify({})
    return jsonify({
        "time": row[0], "moisture": row[1], "temp": row[2],
        "humidity": row[3], "light": row[4], "pump": row[5], "mode": row[6]
    })

@app.route("/api/history")
def history():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM readings ORDER BY ts DESC LIMIT 100")
    rows = cur.fetchall()
    db.close()
    rows.reverse()
    return jsonify([
        {"time": r[0], "moisture": r[1], "temp": r[2],
         "humidity": r[3], "light": r[4], "pump": r[5], "mode": r[6]}
        for r in rows
    ])

@app.route("/api/log")
def log():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM watering_log ORDER BY start_ts DESC LIMIT 20")
    rows = cur.fetchall()
    db.close()
    return jsonify([
        {"start": r[0], "end": r[1], "trigger": r[2]}
        for r in rows
    ])

@app.route("/api/anomalies")
def anomalies():
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT * FROM anomalies ORDER BY ts DESC LIMIT 20")
    rows = cur.fetchall()
    db.close()
    return jsonify([
        {"time": r[0], "type": r[1], "detail": r[2], "value": r[3]}
        for r in rows
    ])

@app.route("/api/pump", methods=["POST"])
def pump():
    body = request.get_json(force=True, silent=True) or {}
    action = body.get("action", "").lower()
    if action not in ("on", "off"):
        return jsonify({"error": "action must be 'on' or 'off'"}), 400
    mqtt_client.publish(CMD_TOPIC, action)
    return jsonify({"status": "ok", "action": action})

@app.route("/api/simulate", methods=["POST"])
def simulate():
    body = request.get_json(force=True, silent=True) or {}
    try:
        payload = {
            "moisture": int(body["moisture"]),
            "temp": int(body["temp"]),
            "humidity": int(body["humidity"]),
            "light": int(body["light"])
        }
    except (KeyError, TypeError, ValueError):
        return jsonify({
            "error": "payload must include moisture, temp, humidity, light integers"
        }), 400

    mqtt_client.publish(SENSOR_TOPIC, json.dumps(payload))
    return jsonify({"status": "ok", "payload": payload})

if __name__ == "__main__":
    app.run(debug=False)
