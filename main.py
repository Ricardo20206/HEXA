# -*- coding: utf-8 -*-
"""
Script principal : démo de l'hexapode.
Charge la calibration, position repos, puis :
- séquence test (lever chaque patte),
- marche avant, marche arrière, rotation gauche/droite.
"""

import time
from calibration import load_calibration
from hexapod import Hexapod


def main():
    print("Hexapode — chargement calibration...")
    cal = load_calibration()
    robot = Hexapod(calibration_map=cal)
    if robot.is_dummy:
        print("Mode dummy : pas de matériel I2C. Les commandes sont affichées.\n")

    print("Position repos...")
    robot.repose()
    time.sleep(1.0)

    print("Séquence test : lever chaque patte à tour de rôle.")
    robot.sequence_test(duree_pose=0.5)
    time.sleep(0.5)

    print("Marche avant (2 pas)...")
    robot.marche_avant(n_pas=2)
    time.sleep(0.5)

    print("Marche arrière (2 pas)...")
    robot.marche_arriere(n_pas=2)
    time.sleep(0.5)

    print("Rotation droite (2 pas)...")
    robot.rotation(sens_droite=True, n_pas=2)
    time.sleep(0.5)

    print("Rotation gauche (2 pas)...")
    robot.rotation(sens_droite=False, n_pas=2)
    time.sleep(0.5)

    print("Fin — position repos.")
    robot.repose()


if __name__ == "__main__":
    main()
