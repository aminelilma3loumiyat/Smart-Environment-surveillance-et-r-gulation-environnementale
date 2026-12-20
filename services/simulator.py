"""Capteur et actionneur virtuels pour une salle."""
import argparse
import json
import os
import random
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

from model import ROOMS

parser = argparse.ArgumentParser()
parser.add_argument("--room", default="LAB")
parser.add_argument("--degrade", action="store_true")
parser.add_argument("--once", action="store_true")
args = parser.parse_args()

room = args.room
room_config = ROOMS[room]
client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id=f"sim-{room.lower()}",
)
client.username_pw_set(
    os.getenv("MQTT_USER", "smart"),
    os.getenv("MQTT_PASSWORD", "smartpass"),
)
client.will_set(
    f"rooms/{room}/state",
    json.dumps({"room_id": room, "online": False}),
    qos=1,
    retain=True,
)

ventilation_on = False


def on_message(mqtt_client, userdata, message):
    """Appliquer une commande et publier l'état exécuté."""
    global ventilation_on
    try:
        command = json.loads(message.payload.decode("utf-8"))
        if command.get("mode") not in {"auto", "manual"}:
            raise ValueError("Mode inconnu")
        ventilation_on = bool(command.get("ventilation", False))
        state = {
            "room_id": room,
            "online": True,
            "ventilation": ventilation_on,
            "mode": command["mode"],
            "reported_at": datetime.now(timezone.utc).isoformat(),
        }
        mqtt_client.publish(
            f"rooms/{room}/state", json.dumps(state), qos=1, retain=True
        )
    except (ValueError, TypeError, json.JSONDecodeError) as error:
        print(f"Commande invalide ignorée : {error}", flush=True)


client.on_message = on_message
while True:
    try:
        client.connect("broker", 1883, 60)
        break
    except OSError:
        print("Broker indisponible, nouvel essai", flush=True)
        time.sleep(2)

client.subscribe(f"rooms/{room}/commands", qos=1)
client.loop_start()
client.publish(
    f"rooms/{room}/state",
    json.dumps({
        "room_id": room,
        "online": True,
        "ventilation": False,
        "mode": "auto",
    }),
    qos=1,
    retain=True,
)

base_temperature, base_humidity, base_co2 = room_config["base"]
co2_value = float(base_co2)
tick = 0
try:
    while True:
        temperature = base_temperature + random.uniform(-1.0, 1.0)
        humidity = base_humidity + random.uniform(-3.0, 3.0)

        # LAB degrades au démarrage, puis la ventilation évacue le CO2.
        if args.degrade and tick < 15:
            co2_value += 220
        elif ventilation_on:
            co2_value -= 180
        else:
            co2_value -= 5

        co2 = int(max(350, co2_value + random.uniform(-20, 20)))
        measurement = {
            "room_id": room,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "temperature": round(temperature, 1),
            "humidity": round(max(5, min(95, humidity)), 1),
            "co2": co2,
        }
        client.publish(
            f"rooms/{room}/telemetry", json.dumps(measurement), qos=1
        )
        print(measurement, flush=True)
        tick += 1
        if args.once:
            break
        time.sleep(5)
finally:
    if args.once:
        client.publish(
            f"rooms/{room}/state",
            json.dumps({"room_id": room, "online": False}),
            qos=1,
            retain=True,
        )
    client.disconnect()
    client.loop_stop()
