# -*- coding: utf-8 -*-
"""
Script interactif de calibration des servos.
Objectifs : trouver l'angle neutre, l'angle min et l'angle max pour chaque servo ;
tester les limites (le servo ne doit pas forcer) ; tester une patte complète.
"""

import time
from config import JOINT_NAMES, NUM_LEGS, NUM_JOINTS_PER_LEG
from calibration import load_calibration, save_calibration, default_calibration, channel_to_leg_joint
from pca9685_driver import PCA9685Driver


def _ensure_cal(cal, ch):
    while len(cal) <= ch:
        cal.append(default_calibration()[0].copy())
    return cal[ch]


def _print_help():
    print("  n <0-17>        : sélectionner un canal (patte.articulation)")
    print("  p <pulse_us>    : envoyer un pulse direct en µs (ex: p 1500)")
    print("  a <angle_deg>   : envoyer un angle en degrés (utilise la calibration)")
    print("  neutral <deg>   : définir l'angle NEUTRE du canal courant")
    print("  min_deg <deg>   : définir l'angle MIN du canal courant")
    print("  max_deg <deg>   : définir l'angle MAX du canal courant")
    print("  neutral_us <us> : définir le pulse µs correspondant au neutre")
    print("  min_us <us>     : définir le pulse µs au minimum mécanique")
    print("  max_us <us>     : définir le pulse µs au maximum mécanique")
    print("  test_limites    : envoie min -> max -> neutre sur le canal courant (vérifier que ça ne force pas)")
    print("  test_patte <0-5>: envoie neutre puis min->max->neutre sur chaque articulation de la patte")
    print("  ?               : afficher la calibration du canal courant")
    print("  s               : sauvegarder calibration.json")
    print("  q               : quitter")


def run_test_limites(driver, cal, channel, duree=1.2):
    """Envoie min_deg, puis max_deg, puis neutral_deg sur le canal. Observer si le servo force."""
    c = _ensure_cal(cal, channel)
    min_d = c.get("min_deg", -90)
    max_d = c.get("max_deg", 90)
    neu_d = c.get("neutral_deg", 0)
    print(f"  Canal {channel}: min={min_d}° -> max={max_d}° -> neutre={neu_d}° (attendre {duree}s à chaque position)")
    driver.set_angle(channel, min_d)
    time.sleep(duree)
    driver.set_angle(channel, max_d)
    time.sleep(duree)
    driver.set_angle(channel, neu_d)
    time.sleep(duree)
    print("  Si le servo a bougé sans forcer (sans vibration, sans blocage), c'est bon.")


def run_test_patte(driver, cal, leg_index, duree=1.0):
    """Met la patte au neutre, puis pour chaque articulation : min -> max -> neutre. Vérifier que la patte bouge sans forcer."""
    if leg_index < 0 or leg_index >= NUM_LEGS:
        print("  Patte invalide. Utiliser test_patte 0 à 5.")
        return
    base = leg_index * NUM_JOINTS_PER_LEG
    print(f"  Patte {leg_index}: coxa={base}, femur={base+1}, tibia={base+2}")
    # Tous au neutre
    for j in range(3):
        ch = base + j
        c = _ensure_cal(cal, ch)
        driver.set_angle(ch, c.get("neutral_deg", 0))
    time.sleep(duree)
    # Chaque articulation: min -> max -> neutre
    for j, name in enumerate(JOINT_NAMES):
        ch = base + j
        c = _ensure_cal(cal, ch)
        min_d = c.get("min_deg", -90)
        max_d = c.get("max_deg", 90)
        neu_d = c.get("neutral_deg", 0)
        print(f"  {name}: min={min_d}° -> max={max_d}° -> neutre={neu_d}°")
        driver.set_angle(ch, min_d)
        time.sleep(duree)
        driver.set_angle(ch, max_d)
        time.sleep(duree)
        driver.set_angle(ch, neu_d)
        time.sleep(duree)
    print("  Si la patte a bougé sans forcer, c'est parfait.")


def main():
    cal = load_calibration()
    driver = PCA9685Driver(calibration_map=cal)
    if driver.is_dummy:
        print("Mode dummy : les valeurs seront affichées mais aucun servo ne bougera.")
        print("Sur Raspberry Pi avec PCA9685 branché, ce script pilotera les servos.\n")

    print("Calibration des 18 servos (6 pattes x 3 articulations).")
    print("Objectif : angle neutre, angle min, angle max par servo ; tester limites et patte.")
    print("Commandes (taper 'h' pour l'aide) :")
    _print_help()
    print()

    current_channel = 0

    def update(ch, key, value):
        _ensure_cal(cal, ch)
        cal[ch][key] = value

    while True:
        try:
            leg, joint = channel_to_leg_joint(current_channel)
            line = input(f"canal {current_channel} (patte {leg} {joint})> ").strip()
        except EOFError:
            break
        if not line:
            continue
        parts = line.split()
        cmd = parts[0].lower()
        if cmd == "q":
            break
        if cmd == "h" or cmd == "help":
            _print_help()
            continue
        if cmd == "s":
            path = save_calibration(cal)
            print("Calibration sauvegardée dans", path)
            continue
        if cmd == "?":
            leg, joint = channel_to_leg_joint(current_channel)
            c = _ensure_cal(cal, current_channel)
            print(f"  canal {current_channel} (patte {leg} {joint}):")
            print(f"    neutre={c.get('neutral_deg', 0)}° (pulse {c.get('neutral_us', 1500)} µs)")
            print(f"    min_deg={c.get('min_deg', -90)}°, max_deg={c.get('max_deg', 90)}°")
            print(f"    min_us={c.get('min_us', 500)}, max_us={c.get('max_us', 2500)}")
            continue
        if cmd == "n" and len(parts) >= 2:
            try:
                current_channel = int(parts[1])
                current_channel = max(0, min(17, current_channel))
                leg, joint = channel_to_leg_joint(current_channel)
                print(f"Canal {current_channel} (patte {leg} {joint})")
            except ValueError:
                print("Usage: n <0-17>")
            continue
        if cmd == "p" and len(parts) >= 2:
            try:
                pulse_us = int(parts[1])
                driver.set_pulse_us(current_channel, pulse_us)
                print(f"Pulse {pulse_us} µs sur canal {current_channel}.")
            except ValueError:
                print("Usage: p <pulse_us>")
            continue
        if cmd == "a" and len(parts) >= 2:
            try:
                angle = float(parts[1])
                driver.set_angle(current_channel, angle)
                print(f"Angle {angle}° sur canal {current_channel}.")
            except ValueError:
                print("Usage: a <angle_deg>")
            continue
        if cmd == "neutral" and len(parts) >= 2:
            try:
                v = float(parts[1])
                update(current_channel, "neutral_deg", v)
                print(f"neutral_deg = {v}°")
            except ValueError:
                print("Usage: neutral <deg>")
            continue
        if cmd == "min_deg" and len(parts) >= 2:
            try:
                v = float(parts[1])
                update(current_channel, "min_deg", v)
                print(f"min_deg = {v}°")
            except ValueError:
                print("Usage: min_deg <deg>")
            continue
        if cmd == "max_deg" and len(parts) >= 2:
            try:
                v = float(parts[1])
                update(current_channel, "max_deg", v)
                print(f"max_deg = {v}°")
            except ValueError:
                print("Usage: max_deg <deg>")
            continue
        if cmd == "neutral_us" and len(parts) >= 2:
            try:
                v = int(parts[1])
                update(current_channel, "neutral_us", v)
                print(f"neutral_us = {v}")
            except ValueError:
                print("Usage: neutral_us <us>")
            continue
        if cmd == "min_us" and len(parts) >= 2:
            try:
                v = int(parts[1])
                update(current_channel, "min_us", v)
                print(f"min_us = {v}")
            except ValueError:
                print("Usage: min_us <us>")
            continue
        if cmd == "max_us" and len(parts) >= 2:
            try:
                v = int(parts[1])
                update(current_channel, "max_us", v)
                print(f"max_us = {v}")
            except ValueError:
                print("Usage: max_us <us>")
            continue
        if cmd == "test_limites":
            run_test_limites(driver, cal, current_channel)
            continue
        if cmd == "test_patte" and len(parts) >= 2:
            try:
                leg = int(parts[1])
                run_test_patte(driver, cal, leg)
            except ValueError:
                print("Usage: test_patte <0-5>")
            continue
        print("Commande inconnue. 'h' pour l'aide.")
    print("Au revoir.")


if __name__ == "__main__":
    main()
