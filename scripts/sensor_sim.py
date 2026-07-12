"""Publish simulated junction pressure/flow readings to MQTT and/or HTTP API.

Usage:
  # With Mosquitto running (docker compose up -d):
  python scripts/sensor_sim.py

  # Direct to API only (no MQTT):
  python scripts/sensor_sim.py --http-only
"""

from __future__ import annotations

import argparse
import json
import math
import random
import time
from datetime import datetime, timezone

import httpx

JUNCTIONS = [
    {"id": "J1", "label": "Baytown Terminal", "base_pa": 4.5e6},
    {"id": "J2", "label": "Mont Belvieu", "base_pa": 4.1e6},
    {"id": "J3", "label": "Dayton Junction", "base_pa": 3.7e6},
    {"id": "J4", "label": "Liberty Pump", "base_pa": 3.9e6},
    {"id": "J5", "label": "Beaumont Receipt", "base_pa": 3.2e6},
]


def make_reading(junc: dict, t: float, inject_leak: bool) -> dict:
    # Mild diurnal + noise
    wobble = 0.03 * math.sin(t / 17.0 + hash(junc["id"]) % 7) + random.uniform(-0.01, 0.01)
    value = junc["base_pa"] * (1.0 + wobble)

    # Inject a severe pressure collapse at J3 after ~45s for demo
    if inject_leak and junc["id"] == "J3" and t > 45:
        value = 4.5e4  # ~0.45 bar — triggers low-pressure alarm

    return {
        "sensor_id": f"PT-{junc['id']}",
        "tag": f"pressure_{junc['id']}",
        "value": value,
        "unit": "Pa",
        "junction_id": junc["id"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="PipeFlow Nexus sensor simulator")
    parser.add_argument("--api", default="http://127.0.0.1:8000", help="API base URL")
    parser.add_argument("--mqtt-host", default="localhost")
    parser.add_argument("--mqtt-port", type=int, default=1883)
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--http-only", action="store_true")
    parser.add_argument("--leak", action="store_true", help="Inject leak anomaly after 45s")
    args = parser.parse_args()

    mqtt_client = None
    if not args.http_only:
        try:
            import paho.mqtt.client as mqtt

            mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            mqtt_client.connect(args.mqtt_host, args.mqtt_port, 60)
            mqtt_client.loop_start()
            print(f"MQTT connected {args.mqtt_host}:{args.mqtt_port}")
        except Exception as exc:
            print(f"MQTT unavailable ({exc}); falling back to HTTP only")
            mqtt_client = None

    t0 = time.time()
    print(f"Publishing sensors → {args.api} every {args.interval}s (Ctrl+C to stop)")
    try:
        while True:
            t = time.time() - t0
            for junc in JUNCTIONS:
                reading = make_reading(junc, t, inject_leak=args.leak)
                topic = f"pipeline/sensors/{reading['sensor_id']}"

                if mqtt_client:
                    mqtt_client.publish(topic, json.dumps(reading))

                try:
                    httpx.post(f"{args.api}/sensors/reading", json=reading, timeout=2.0)
                except Exception as exc:
                    print(f"API post failed: {exc}")

                print(
                    f"{reading['sensor_id']}: {reading['value']/1e5:.2f} bar "
                    f"({'LEAK' if reading['value'] < junc['base_pa'] * 0.7 else 'ok'})"
                )
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        if mqtt_client:
            mqtt_client.loop_stop()
            mqtt_client.disconnect()


if __name__ == "__main__":
    main()
