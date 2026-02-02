# -*- coding: utf-8 -*-
"""
Chargement et sauvegarde de la calibration des servos.
Pour chaque canal : angle neutre, angle min, angle max (degrés) ;
neutral_us, min_us, max_us (pulse µs) pour la conversion.
"""

import json
import os
from config import CALIBRATION_FILE, CHANNEL_MAP, JOINT_NAMES, NUM_LEGS, NUM_JOINTS_PER_LEG
from config import SERVO_PULSE_MIN_US, SERVO_PULSE_MAX_US, SERVO_PULSE_NEUTRAL_US


def default_calibration():
    """Calibration par défaut : 18 canaux, angles -90/0/90, pulse 500/1500/2500 µs."""
    return [
        {
            "neutral_deg": 0.0,
            "min_deg": -90.0,
            "max_deg": 90.0,
            "neutral_us": SERVO_PULSE_NEUTRAL_US,
            "min_us": SERVO_PULSE_MIN_US,
            "max_us": SERVO_PULSE_MAX_US,
            "offset": 0.0,
        }
        for _ in range(18)
    ]


def get_calibration_path():
    """Chemin du fichier de calibration (à la racine du projet)."""
    base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, CALIBRATION_FILE)


def load_calibration():
    """
    Charge la calibration depuis calibration.json.
    Retourne une liste de 18 dict : neutral_deg, min_deg, max_deg, neutral_us, min_us, max_us, offset.
    """
    path = get_calibration_path()
    if not os.path.isfile(path):
        return default_calibration()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, IOError):
        return default_calibration()
    if isinstance(data, list) and len(data) >= 18:
        return _normalize_calibration_list(data)
    if isinstance(data, dict) and "channels" in data:
        return load_calibration_from_channels(data["channels"])
    return default_calibration()


def _normalize_channel(d, defaults=None):
    """Un seul canal dict -> format complet (neutral_deg, min_deg, max_deg, neutral_us, min_us, max_us, offset)."""
    defaults = defaults or default_calibration()[0]
    return {
        "neutral_deg": d.get("neutral_deg", defaults.get("neutral_deg", 0.0)),
        "min_deg": d.get("min_deg", defaults.get("min_deg", -90.0)),
        "max_deg": d.get("max_deg", defaults.get("max_deg", 90.0)),
        "neutral_us": d.get("neutral_us", defaults.get("neutral_us", SERVO_PULSE_NEUTRAL_US)),
        "min_us": d.get("min_us", defaults.get("min_us", SERVO_PULSE_MIN_US)),
        "max_us": d.get("max_us", defaults.get("max_us", SERVO_PULSE_MAX_US)),
        "offset": d.get("offset", defaults.get("offset", 0.0)),
    }


def _normalize_calibration_list(data):
    """Liste (éventuellement incomplète) -> 18 canaux normalisés."""
    defs = default_calibration()
    out = []
    for i in range(18):
        d = data[i] if i < len(data) else {}
        out.append(_normalize_channel(d, defs[i]))
    return out


def load_calibration_from_channels(channels):
    """Construit la liste 18 à partir d'une liste channels (éventuellement incomplète)."""
    out = default_calibration()
    for i, d in enumerate(channels):
        if i >= 18:
            break
        if isinstance(d, dict):
            out[i] = _normalize_channel(d, out[i])
    return out


def save_calibration(calibration_map):
    """
    Sauvegarde la calibration dans calibration.json.
    Chaque canal : neutral_deg, min_deg, max_deg, neutral_us, min_us, max_us, offset.
    """
    path = get_calibration_path()
    defs = default_calibration()[0]
    channels = []
    for i in range(18):
        c = calibration_map[i] if i < len(calibration_map) else {}
        channels.append({
            "neutral_deg": c.get("neutral_deg", defs["neutral_deg"]),
            "min_deg": c.get("min_deg", defs["min_deg"]),
            "max_deg": c.get("max_deg", defs["max_deg"]),
            "neutral_us": c.get("neutral_us", defs["neutral_us"]),
            "min_us": c.get("min_us", defs["min_us"]),
            "max_us": c.get("max_us", defs["max_us"]),
            "offset": c.get("offset", defs["offset"]),
        })
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"channels": channels}, f, indent=2, ensure_ascii=False)
    return path


def channel_to_leg_joint(channel: int):
    """Canal 0..17 -> (patte 0..5, articulation 0=coxa, 1=femur, 2=tibia)."""
    leg = channel // NUM_JOINTS_PER_LEG
    joint = channel % NUM_JOINTS_PER_LEG
    return leg, JOINT_NAMES[joint]
