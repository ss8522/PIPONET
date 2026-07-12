"""MQTT sensor ingest — IndustryFusion MQTT → HTTP twin API pattern."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone

import httpx
import paho.mqtt.client as mqtt

logger = logging.getLogger(__name__)

BROKER = os.environ.get("MQTT_BROKER", "localhost")
PORT = int(os.environ.get("MQTT_PORT", "1883"))
TOPIC = os.environ.get("MQTT_TOPIC", "pipeline/sensors/#")
API_URL = os.environ.get("API_URL", "http://127.0.0.1:8000")
INFLUX_URL = os.environ.get("INFLUX_URL", "http://localhost:8086")
INFLUX_TOKEN = os.environ.get("INFLUX_TOKEN", "pipeflow-dev-token")
INFLUX_ORG = os.environ.get("INFLUX_ORG", "pipeflow")
INFLUX_BUCKET = os.environ.get("INFLUX_BUCKET", "sensors")


def _write_influx(sensor_id: str, tag: str, value: float, unit: str) -> None:
    try:
        from influxdb_client import InfluxDBClient, Point
        from influxdb_client.client.write_api import SYNCHRONOUS

        with InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG) as client:
            write_api = client.write_api(write_options=SYNCHRONOUS)
            point = (
                Point("sensor")
                .tag("sensor_id", sensor_id)
                .tag("tag", tag)
                .tag("unit", unit)
                .field("value", value)
                .time(datetime.now(timezone.utc))
            )
            write_api.write(bucket=INFLUX_BUCKET, record=point)
    except Exception as exc:
        logger.debug("Influx write skipped: %s", exc)


def on_message(client, userdata, msg):  # noqa: ARG001
    try:
        payload = json.loads(msg.payload.decode())
        sensor_id = payload.get("sensor_id", msg.topic.split("/")[-1])
        tag = payload.get("tag", msg.topic)
        value = float(payload["value"])
        unit = payload.get("unit", "")
        body = {
            "sensor_id": sensor_id,
            "tag": tag,
            "value": value,
            "unit": unit,
            "junction_id": payload.get("junction_id"),
        }
        httpx.post(f"{API_URL}/sensors/reading", json=body, timeout=2.0)
        _write_influx(sensor_id, tag, value, unit)
        logger.info("Forwarded %s = %s %s", sensor_id, value, unit)
    except (json.JSONDecodeError, KeyError, ValueError, httpx.HTTPError) as exc:
        logger.warning("Bad MQTT payload on %s: %s", msg.topic, exc)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_message = on_message
    client.connect(BROKER, PORT, 60)
    client.subscribe(TOPIC)
    logger.info("MQTT bridge subscribed to %s on %s:%d → %s", TOPIC, BROKER, PORT, API_URL)
    client.loop_forever()


if __name__ == "__main__":
    main()
