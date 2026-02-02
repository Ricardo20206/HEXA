# -*- coding: utf-8 -*-
"""
Boucle de contrôle : marche fluide IK, rotation sur place, IMU, télécommande (clavier/manette), Bluetooth.
Usage : python main_control.py
Commandes : avancer, reculer, gauche, droite, stop, repose (clavier WASD/flèches, manette, ou Bluetooth).
"""

import time
import sys

from calibration import load_calibration
from hexapod import Hexapod
from remote import get_command, get_command_continuous, _init_pygame
from bluetooth_controller import start_server as bt_start, get_bluetooth_command, is_bluetooth_available
from imu import init_imu, get_roll_pitch, is_available as imu_available


# Durée d'un micro-pas (cycle fractionné) pour réponse fluide
STEP_CYCLE_FRACTION = 0.25
# Afficher l'IMU toutes les N itérations
IMU_PRINT_INTERVAL = 20


def main():
    print("Chargement calibration...")
    cal = load_calibration()
    robot = Hexapod(calibration_map=cal)
    if robot.is_dummy:
        print("Mode dummy (pas de PCA9685). Commandes affichées.\n")

    # Télécommande (clavier / manette)
    if not _init_pygame():
        print("Pygame non disponible : pas de télécommande clavier/manette.")
    else:
        print("Télécommande : flèches ou WASD (avancer/reculer/gauche/droite), Espace/Échap = stop.")

    # Bluetooth
    bt_ok = False
    if is_bluetooth_available():
        try:
            bt_ok = bt_start(port=1)
            if bt_ok:
                print("Bluetooth SPP actif (canal 1). Envoyer: avancer, reculer, gauche, droite, stop, repose")
        except Exception as e:
            print("Bluetooth non démarré:", e)
    else:
        print("Bluetooth non disponible sur cette plateforme.")

    # IMU
    if imu_available():
        print("IMU détectée. Roll/Pitch affichés périodiquement.")
    else:
        print("IMU non détectée (optionnel).")

    print("\nDémarrage boucle de contrôle. Stop = repose(). Quitter avec Ctrl+C.\n")
    robot.repose()
    time.sleep(0.3)

    it = 0
    try:
        while True:
            cmd = get_bluetooth_command()
            if cmd is None:
                cmd = get_command()
            if cmd is None:
                cmd = get_command_continuous()
            if cmd is not None:
                if cmd == "avancer":
                    robot.marche_avant_ik(n_cycles=STEP_CYCLE_FRACTION)
                elif cmd == "reculer":
                    robot.marche_arriere_ik(n_cycles=STEP_CYCLE_FRACTION)
                elif cmd == "gauche":
                    robot.rotation_ik(sens_droite=False, n_cycles=STEP_CYCLE_FRACTION)
                elif cmd == "droite":
                    robot.rotation_ik(sens_droite=True, n_cycles=STEP_CYCLE_FRACTION)
                elif cmd == "stop" or cmd == "repose":
                    robot.repose()
                elif cmd == "marche_ik":
                    robot.marche_avant_ik(n_cycles=1)
                elif cmd == "rotation_d":
                    robot.rotation_ik(sens_droite=True, n_cycles=1)
                elif cmd == "rotation_g":
                    robot.rotation_ik(sens_droite=False, n_cycles=1)
            if imu_available() and it % IMU_PRINT_INTERVAL == 0 and it > 0:
                rp = get_roll_pitch()
                if rp is not None:
                    print(f"  IMU roll={rp[0]:.1f}° pitch={rp[1]:.1f}°")
            it += 1
            time.sleep(0.05)
    except KeyboardInterrupt:
        print("\nArrêt.")
    robot.repose()


if __name__ == "__main__":
    main()
