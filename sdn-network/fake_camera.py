#!/usr/bin/env python3
"""
fake_camera.py
--------------------------------------------------------------------
Simulates the camera pipeline (OpenCV + SSD MobileNetV2 + risk
calculator) by publishing metadata packets over MQTT:

    {
      "node_id": "camera_node_01",
      "timestamp": "...",
      "person_count": 3,
      "risk_score": 0.3,
      "risk_level": "LOW",
      "fps": 26.18,
      "latency_sec": 0.038
    }

Publishes to topic "crowd/alerts" every 5 seconds, cycling through
LOW -> MEDIUM -> HIGH -> MEDIUM -> LOW so you can watch the
controller switch routes live.

Usage:
    python3 fake_camera.py
--------------------------------------------------------------------
"""

import json
import time
import random
import datetime

import paho.mqtt.client as mqtt

MQTT_BROKER_HOST = "127.0.0.1"
MQTT_BROKER_PORT = 1883
MQTT_TOPIC = "crowd/alerts"

RISK_PROFILES = {
    "LOW":    {"count": (1, 5),   "score": (0.0, 0.3)},
    "MEDIUM": {"count": (6, 15),  "score": (0.31, 0.6)},
    "HIGH":   {"count": (16, 40), "score": (0.61, 1.0)},
}


def build_packet(node_id, risk_level):
    profile = RISK_PROFILES[risk_level]
    person_count = random.randint(*profile["count"])
    risk_score = round(random.uniform(*profile["score"]), 2)

    return {
        "node_id": node_id,
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "person_count": person_count,
        "risk_score": risk_score,
        "risk_level": risk_level,
        "fps": round(random.uniform(30, 37), 2),
        "latency_sec": round(random.uniform(0.02, 0.05), 3),
    }


def main():
    client = mqtt.Client()
    print(f"Connecting to MQTT broker at {MQTT_BROKER_HOST}:{MQTT_BROKER_PORT} ...")
    client.connect(MQTT_BROKER_HOST, MQTT_BROKER_PORT, keepalive=60)
    client.loop_start()

    cycle = ["LOW", "MEDIUM", "HIGH", "MEDIUM", "LOW"]
    try:
        i = 0
        while True:
            risk_level = cycle[i % len(cycle)]
            packet = build_packet("camera_node_01", risk_level)
            payload = json.dumps(packet)
            client.publish(MQTT_TOPIC, payload)
            print(f"Published: {payload}")
            i += 1
            time.sleep(5)
    except KeyboardInterrupt:
        print("\nStopping fake_camera.py")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
