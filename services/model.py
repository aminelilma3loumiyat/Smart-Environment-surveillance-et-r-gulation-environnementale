"""Règles simples, indépendantes du réseau, testables en débutant."""
import json

ROOMS = {
    "AMPHI": {"name": "Amphithéâtre", "occupancy": "forte", "exposure": "sud", "base": (25.0, 48.0, 650)},
    "BUREAU": {"name": "Bureau", "occupancy": "faible", "exposure": "nord", "base": (21.5, 42.0, 500)},
    "LAB": {"name": "Laboratoire", "occupancy": "moyenne", "exposure": "ouest", "base": (23.0, 52.0, 700)},
}

def parse_measurement(raw, expected_room=None):
    data = json.loads(raw)
    if not isinstance(data, dict): raise ValueError("JSON objet attendu")
    room = data.get("room_id")
    if room not in ROOMS or (expected_room and room != expected_room): raise ValueError("Salle inconnue")
    if not isinstance(data.get("timestamp"), str): raise ValueError("timestamp manquant")
    for key, low, high in (("temperature", -10, 60), ("humidity", 0, 100), ("co2", 250, 10000)):
        value = data.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
            raise ValueError("Mesure invalide: " + key)
    return data

def level(m):
    """Seuils d'exemple; critique prioritaire."""
    if m["co2"] >= 1800 or m["temperature"] >= 35 or m["humidity"] >= 80 or m["humidity"] <= 20: return "critique"
    if m["co2"] >= 1000 or m["temperature"] >= 30 or m["temperature"] <= 17 or m["humidity"] >= 70 or m["humidity"] <= 30: return "attention"
    return "normal"

def ventilation(previous, co2):
    """Hystérésis: active dès 1000 ppm, arrête sous 800 ppm."""
    if co2 >= 1000: return True
    if co2 <= 800: return False
    return bool(previous)
