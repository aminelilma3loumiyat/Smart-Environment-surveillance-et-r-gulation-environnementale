"""Passerelle edge: validation, filtrage, alertes, stockage et commandes."""
import json
import os
import time
from collections import deque
from datetime import datetime, timezone

import mysql.connector
import paho.mqtt.client as mqtt

from model import ROOMS, level, parse_measurement, ventilation

DATABASE = {
    "host": "db",
    "database": os.environ["MYSQL_DATABASE"],
    "user": os.environ["MYSQL_USER"],
    "password": os.environ["MYSQL_PASSWORD"],
}


def connect_database():
    """Réessayer tant que MySQL n'est pas encore prêt."""
    while True:
        try:
            return mysql.connector.connect(**DATABASE)
        except mysql.connector.Error as error:
            print(f"Base indisponible, nouvel essai : {error}", flush=True)
            time.sleep(3)


def create_tables():
    """Créer les tables de mesures, d'événements et d'états rapportés."""
    statements = [
        """CREATE TABLE IF NOT EXISTS measurements (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            room_id VARCHAR(20), ts VARCHAR(40),
            temperature FLOAT, humidity FLOAT, co2 INT,
            level VARCHAR(20), ventilation BOOLEAN,
            INDEX(room_id, ts)
        )""",
        """CREATE TABLE IF NOT EXISTS events (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            room_id VARCHAR(20), ts VARCHAR(40),
            kind VARCHAR(30), level VARCHAR(20), message VARCHAR(255)
        )""",
        """CREATE TABLE IF NOT EXISTS room_states (
            room_id VARCHAR(20) PRIMARY KEY,
            ventilation BOOLEAN, mode VARCHAR(20),
            online BOOLEAN, reported_at VARCHAR(40)
        )""",
    ]
    connection = connect_database()
    cursor = connection.cursor()
    for statement in statements:
        cursor.execute(statement)
    connection.commit()
    cursor.close()
    connection.close()


def store_measurement(measurement, current_level, changed_level, alert_text):
    """Enregistrer une mesure; ventilation est remplie au retour de l'actionneur."""
    connection = connect_database()
    cursor = connection.cursor()
    cursor.execute(
        """INSERT INTO measurements
        (room_id, ts, temperature, humidity, co2, level, ventilation)
        VALUES (%s, %s, %s, %s, %s, %s, NULL)""",
        (
            measurement["room_id"], measurement["timestamp"],
            measurement["temperature"], measurement["humidity"],
            measurement["co2"], current_level,
        ),
    )
    if changed_level:
        cursor.execute(
            """INSERT INTO events(room_id, ts, kind, level, message)
            VALUES (%s, %s, %s, %s, %s)""",
            (measurement["room_id"], measurement["timestamp"],
             "alerte", current_level, alert_text),
        )
    connection.commit()
    cursor.close()
    connection.close()


def store_reported_state(room, state):
    """Persister le retour réel de l'actionneur et l'associer à la dernière mesure."""
    connection = connect_database()
    cursor = connection.cursor()
    reported_at = state.get("reported_at") or datetime.now(timezone.utc).isoformat()
    ventilation_on = bool(state.get("ventilation", False))
    cursor.execute(
        """REPLACE INTO room_states
        (room_id, ventilation, mode, online, reported_at)
        VALUES (%s, %s, %s, %s, %s)""",
        (room, ventilation_on, state.get("mode", "auto"),
         bool(state.get("online", True)), reported_at),
    )
    cursor.execute(
        "SELECT id FROM measurements WHERE room_id=%s ORDER BY id DESC LIMIT 1",
        (room,),
    )
    latest = cursor.fetchone()
    if latest:
        cursor.execute(
            "UPDATE measurements SET ventilation=%s WHERE id=%s",
            (ventilation_on, latest[0]),
        )
    connection.commit()
    cursor.close()
    connection.close()


def main():
    """Démarrer la boucle MQTT de la passerelle."""
    create_tables()
    history = {room: deque(maxlen=3) for room in ROOMS}
    current_levels = {room: None for room in ROOMS}
    ventilation_states = {room: False for room in ROOMS}
    manual_modes = {room: None for room in ROOMS}

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="edge-gateway")
    client.username_pw_set(os.getenv("MQTT_USER"), os.getenv("MQTT_PASSWORD"))

    def on_connect(mqtt_client, userdata, flags, reason_code, properties):
        print(f"MQTT connecté : {reason_code}", flush=True)
        mqtt_client.subscribe("rooms/+/telemetry", qos=1)
        mqtt_client.subscribe("rooms/+/state", qos=1)
        mqtt_client.subscribe("rooms/+/commands", qos=1)

    def on_message(mqtt_client, userdata, message):
        try:
            parts = message.topic.split("/")
            if len(parts) != 3 or parts[0] != "rooms" or parts[1] not in ROOMS:
                raise ValueError("Topic inconnu")
            room = parts[1]
            kind = parts[2]
            payload = json.loads(message.payload.decode("utf-8"))

            if kind == "state":
                if not isinstance(payload, dict) or payload.get("room_id") != room:
                    raise ValueError("État rapporté invalide")
                store_reported_state(room, payload)
                ventilation_states[room] = bool(payload.get("ventilation", False))
                manual_modes[room] = (
                    "manual" if payload.get("mode") == "manual" else None
                )
                return

            if kind == "commands":
                if not isinstance(payload, dict):
                    raise ValueError("Commande invalide")
                manual_modes[room] = (
                    None if payload.get("mode") == "auto" else "manual"
                )
                return

            measurement = parse_measurement(message.payload.decode("utf-8"), room)
            history[room].append(measurement)
            if len(history[room]) < 3:
                return

            averages = {
                key: sum(sample[key] for sample in history[room]) / 3
                for key in ("temperature", "humidity", "co2")
            }
            filtered = {**measurement, **averages}
            new_level = level(filtered)
            previous_level = current_levels[room]
            changed_level = previous_level != new_level and (
                previous_level is not None or new_level != "normal"
            )

            if manual_modes[room] is None:
                ventilation_states[room] = ventilation(
                    ventilation_states[room], filtered["co2"]
                )

            alert_text = ""
            if changed_level:
                alert_text = (
                    f"{ROOMS[room]['name']}: niveau {new_level}; "
                    f"CO2={int(filtered['co2'])} ppm, "
                    f"T={filtered['temperature']:.1f} C, "
                    f"humidité={filtered['humidity']:.1f}%"
                )
                alert = {
                    "room_id": room,
                    "timestamp": measurement["timestamp"],
                    "level": new_level,
                    "message": alert_text,
                }
                mqtt_client.publish(
                    f"rooms/{room}/alerts", json.dumps(alert), qos=1
                )
                print(alert_text, flush=True)

            current_levels[room] = new_level
            store_measurement(
                measurement, new_level, changed_level, alert_text
            )
            command = {
                "mode": manual_modes[room] or "auto",
                "ventilation": ventilation_states[room],
            }
            mqtt_client.publish(
                f"rooms/{room}/commands", json.dumps(command), qos=1
            )
        except Exception as error:
            # Un message incorrect est signalé et ignoré; le service continue.
            print(f"Message ignoré sans arrêter la passerelle : {error}", flush=True)

    client.on_connect = on_connect
    client.on_message = on_message
    while True:
        try:
            client.connect("broker", 1883, 60)
            client.loop_forever()
        except Exception as error:
            print(f"Broker indisponible, nouvel essai : {error}", flush=True)
            time.sleep(3)


if __name__ == "__main__":
    main()
