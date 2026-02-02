# -*- coding: utf-8 -*-
"""
Hexapode : 6 pattes, coordination et commandes de base.
Marche avant/arrière, rotation (démarche tripode).
Marche fluide avec IK (cinématique inverse) et rotation sur place IK.
"""

import time
import math
from config import (
    NUM_LEGS,
    TRIPOD_A,
    TRIPOD_B,
    LEFT_LEGS,
    RIGHT_LEGS,
    STEP_COXA_DEG,
    STEP_LIFT_FEMUR_DEG,
    STEP_LIFT_TIBIA_DEG,
    STANCE_FEMUR_DEG,
    STANCE_TIBIA_DEG,
    STEP_PHASE_DURATION_S,
    STEP_INTERPOLATIONS,
    ROTATION_COXA_DEG,
    ROTATION_PHASE_DURATION_S,
    ROTATION_INTERPOLATIONS,
    IK_STRIDE_MM,
    IK_STEP_HEIGHT_MM,
    IK_CYCLE_TIME_S,
    IK_INTERP_PER_CYCLE,
    IK_ROTATION_RADIUS_MM,
    BODY_LEG_OFFSETS_MM,
)
from leg import Leg
from pca9685_driver import PCA9685Driver
from kinematics import leg_ik, body_to_leg_frame, default_stance_foot_body


class Hexapod:
    """Robot hexapode avec 6 pattes de 3 servos."""

    def __init__(self, calibration_map=None):
        self.driver = PCA9685Driver(calibration_map=calibration_map)
        self.legs = [Leg(i, self.driver) for i in range(NUM_LEGS)]

    def set_leg_angles(self, leg_index: int, coxa_deg: float, femur_deg: float, tibia_deg: float):
        """Pose une patte aux angles donnés."""
        if 0 <= leg_index < NUM_LEGS:
            self.legs[leg_index].set_angles(coxa_deg, femur_deg, tibia_deg)

    def set_all_angles(self, coxa_deg: float, femur_deg: float, tibia_deg: float):
        """Pose toutes les pattes à la même position (ex. repos)."""
        for leg in self.legs:
            leg.set_angles(coxa_deg, femur_deg, tibia_deg)

    def repose(self):
        """Position de repos : pattes sous le corps, légèrement pliées."""
        self.set_all_angles(0.0, STANCE_FEMUR_DEG, STANCE_TIBIA_DEG)

    def leve_patte(self, leg_index: int, hauteur=1.0):
        """Lève une patte (pour démonstration). hauteur 0..1."""
        if leg_index < 0 or leg_index >= NUM_LEGS:
            return
        femur = STANCE_FEMUR_DEG + 40.0 * hauteur
        tibia = STANCE_TIBIA_DEG - 30.0 * hauteur
        self.set_leg_angles(leg_index, 0.0, femur, tibia)

    def pose_patte(self, leg_index: int):
        """Remet une patte en position repos."""
        self.set_leg_angles(leg_index, 0.0, STANCE_FEMUR_DEG, STANCE_TIBIA_DEG)

    def set_leg_foot_position(self, leg_index: int, x_body_mm: float, y_body_mm: float, z_body_mm: float):
        """Pose une patte à la position (x, y, z) dans le repère corps (mm) via IK."""
        if leg_index < 0 or leg_index >= NUM_LEGS:
            return False
        x_leg, y_leg, z_leg = body_to_leg_frame(leg_index, x_body_mm, y_body_mm, z_body_mm)
        angles = leg_ik(x_leg, y_leg, z_leg)
        if angles is None:
            return False
        self.set_leg_angles(leg_index, angles[0], angles[1], angles[2])
        return True

    def repose_ik(self):
        """Position de repos en IK : toutes les pattes en stance par défaut."""
        for i in range(NUM_LEGS):
            x, y, z = default_stance_foot_body(i, 0)
            self.set_leg_foot_position(i, x, y, z)

    def _ik_gait_phase(self, t_s: float, leg_index: int, cycle_s: float, tripod_b_offset: float = 0.5):
        """Phase 0..1 pour la patte à l'instant t (tripode : B décalé de 0.5)."""
        if leg_index in TRIPOD_B:
            phase = (t_s / cycle_s + tripod_b_offset) % 1.0
        else:
            phase = (t_s / cycle_s) % 1.0
        return phase

    def _foot_pos_forward(self, leg_index: int, phase: float, stride_mm: float, step_height_mm: float):
        """Position (x_body, y_body, z_body) du pied pour la marche avant (phase 0=stance début, 0.5=stance fin, 0.5-1=swing)."""
        x, y, z = default_stance_foot_body(leg_index, 0)
        half = stride_mm / 2
        if phase < 0.5:
            # Stance : pied va de l'arrière vers l'avant (corps avance)
            u = phase / 0.5
            x_foot = x - half + stride_mm * u
            z_foot = z
        else:
            # Swing : pied lève et va de l'avant vers l'arrière
            u = (phase - 0.5) / 0.5
            x_foot = x + half - stride_mm * u
            z_foot = z + step_height_mm * math.sin(math.pi * u)
        return (x_foot, y, z_foot)

    def _foot_pos_rotation(self, leg_index: int, phase: float, radius_mm: float, step_height_mm: float, turn_right: bool):
        """Position du pied pour rotation sur place : arc latéral."""
        x, y, z = default_stance_foot_body(leg_index, 0)
        sign = -1 if turn_right else 1
        if leg_index in RIGHT_LEGS:
            sign = -sign
        if phase < 0.5:
            u = phase / 0.5
            angle = sign * (math.pi * 0.25 * (1 - 2 * u))
        else:
            u = (phase - 0.5) / 0.5
            angle = sign * (math.pi * 0.25 * (2 * u - 1))
            z = z + step_height_mm * math.sin(math.pi * u)
        dx = radius_mm * math.cos(angle)
        dy = radius_mm * math.sin(angle)
        if leg_index in RIGHT_LEGS:
            dy = -dy
        return (x + dx, y + dy, z)

    def marche_avant_ik(self, n_cycles: float = 1, stride_mm: float = None, step_height_mm: float = None, cycle_s: float = None):
        """Marche avant fluide avec IK (trajectoire pied, tripode)."""
        stride_mm = stride_mm if stride_mm is not None else IK_STRIDE_MM
        step_height_mm = step_height_mm if step_height_mm is not None else IK_STEP_HEIGHT_MM
        cycle_s = cycle_s if cycle_s is not None else IK_CYCLE_TIME_S
        n = max(0.25, float(n_cycles))
        steps = max(4, int(IK_INTERP_PER_CYCLE * n))
        dt = (cycle_s * n) / steps
        for k in range(steps):
            t = k * dt
            for i in range(NUM_LEGS):
                phase = self._ik_gait_phase(t, i, cycle_s)
                xb, yb, zb = self._foot_pos_forward(i, phase, stride_mm, step_height_mm)
                self.set_leg_foot_position(i, xb, yb, zb)
            time.sleep(dt)

    def marche_arriere_ik(self, n_cycles: float = 1, stride_mm: float = None, step_height_mm: float = None, cycle_s: float = None):
        """Marche arrière fluide avec IK (inverse de l'avant)."""
        stride_mm = stride_mm if stride_mm is not None else IK_STRIDE_MM
        step_height_mm = step_height_mm if step_height_mm is not None else IK_STEP_HEIGHT_MM
        cycle_s = cycle_s if cycle_s is not None else IK_CYCLE_TIME_S
        n = max(0.25, float(n_cycles))
        steps = max(4, int(IK_INTERP_PER_CYCLE * n))
        dt = (cycle_s * n) / steps
        for k in range(steps):
            t = k * dt
            for i in range(NUM_LEGS):
                phase = (1.0 - self._ik_gait_phase(t, i, cycle_s)) % 1.0
                xb, yb, zb = self._foot_pos_forward(i, phase, stride_mm, step_height_mm)
                self.set_leg_foot_position(i, xb, yb, zb)
            time.sleep(dt)

    def rotation_ik(self, sens_droite: bool = True, n_cycles: float = 1, radius_mm: float = None, cycle_s: float = None):
        """Rotation sur place fluide avec IK."""
        radius_mm = radius_mm if radius_mm is not None else IK_ROTATION_RADIUS_MM
        step_height_mm = IK_STEP_HEIGHT_MM
        cycle_s = cycle_s if cycle_s is not None else IK_CYCLE_TIME_S
        n = max(0.25, float(n_cycles))
        steps = max(4, int(IK_INTERP_PER_CYCLE * n))
        dt = (cycle_s * n) / steps
        for k in range(steps):
            t = k * dt
            for i in range(NUM_LEGS):
                phase = self._ik_gait_phase(t, i, cycle_s)
                xb, yb, zb = self._foot_pos_rotation(i, phase, radius_mm, step_height_mm, turn_right=sens_droite)
                self.set_leg_foot_position(i, xb, yb, zb)
            time.sleep(dt)

    def _interpolate_legs(self, leg_indices, poses_start, poses_end, steps, duration):
        """Interpole les pattes de poses_start vers poses_end sur steps pas, sur duration secondes."""
        dt = duration / steps if steps else 0
        for k in range(1, steps + 1):
            t = k / steps
            for i, idx in enumerate(leg_indices):
                c0, f0, t0 = poses_start[i]
                c1, f1, t1 = poses_end[i]
                self.set_leg_angles(
                    idx,
                    c0 + (c1 - c0) * t,
                    f0 + (f1 - f0) * t,
                    t0 + (t1 - t0) * t,
                )
            if dt > 0:
                time.sleep(dt)

    def _get_forward_back_poses(self, forward=True):
        """Retourne (coxa_avant, coxa_arriere) en degrés pour la marche (toutes pattes pareil)."""
        if forward:
            return STEP_COXA_DEG, -STEP_COXA_DEG
        return -STEP_COXA_DEG, STEP_COXA_DEG

    def _get_rotation_poses(self, turn_right=True):
        """Retourne pour chaque patte (coxa_forward, coxa_back) pour la rotation."""
        # Rotation droite : pattes droites reculent (forward=-, back=+), pattes gauches avancent (forward=+, back=-)
        right_fwd = -ROTATION_COXA_DEG if turn_right else ROTATION_COXA_DEG
        right_back = ROTATION_COXA_DEG if turn_right else -ROTATION_COXA_DEG
        left_fwd = ROTATION_COXA_DEG if turn_right else -ROTATION_COXA_DEG
        left_back = -ROTATION_COXA_DEG if turn_right else ROTATION_COXA_DEG
        poses = {}
        for i in RIGHT_LEGS:
            poses[i] = (right_fwd, right_back)
        for i in LEFT_LEGS:
            poses[i] = (left_fwd, left_back)
        return poses

    def marche_avant(self, n_pas=1):
        """
        Marche avant : démarche tripode, n_pas cycles complets.
        Un cycle = tripod A transfert (arrière→avant) + tripod B transfert (arrière→avant).
        """
        coxa_fwd, coxa_back = self._get_forward_back_poses(forward=True)
        stance = (STANCE_FEMUR_DEG, STANCE_TIBIA_DEG)
        lift = (STEP_LIFT_FEMUR_DEG, STEP_LIFT_TIBIA_DEG)
        n = max(1, int(n_pas))
        for _ in range(n):
            # Phase 1 : A en transfert (arrière→avant, avec levée), B en appui (avant→arrière)
            poses_a_start = [(coxa_back, stance[0], stance[1]) for _ in TRIPOD_A]
            poses_a_lift = [(coxa_back, lift[0], lift[1]) for _ in TRIPOD_A]
            poses_a_end = [(coxa_fwd, stance[0], stance[1]) for _ in TRIPOD_A]
            poses_b_start = [(coxa_fwd, stance[0], stance[1]) for _ in TRIPOD_B]
            poses_b_end = [(coxa_back, stance[0], stance[1]) for _ in TRIPOD_B]
            # A : poser → lever → avancer → poser
            self._interpolate_legs(TRIPOD_A, poses_a_start, poses_a_lift, STEP_INTERPOLATIONS, STEP_PHASE_DURATION_S / 4)
            self._interpolate_legs(TRIPOD_A, poses_a_lift, poses_a_end, STEP_INTERPOLATIONS, STEP_PHASE_DURATION_S / 2)
            self._interpolate_legs(TRIPOD_A, poses_a_end, poses_a_end, 1, STEP_PHASE_DURATION_S / 4)
            # B : appui avant→arrière
            self._interpolate_legs(TRIPOD_B, poses_b_start, poses_b_end, STEP_INTERPOLATIONS, STEP_PHASE_DURATION_S)
            # Phase 2 : B en transfert, A en appui
            poses_b_start = [(coxa_back, stance[0], stance[1]) for _ in TRIPOD_B]
            poses_b_lift = [(coxa_back, lift[0], lift[1]) for _ in TRIPOD_B]
            poses_b_end = [(coxa_fwd, stance[0], stance[1]) for _ in TRIPOD_B]
            poses_a_start = [(coxa_fwd, stance[0], stance[1]) for _ in TRIPOD_A]
            poses_a_end = [(coxa_back, stance[0], stance[1]) for _ in TRIPOD_A]
            self._interpolate_legs(TRIPOD_B, poses_b_start, poses_b_lift, STEP_INTERPOLATIONS, STEP_PHASE_DURATION_S / 4)
            self._interpolate_legs(TRIPOD_B, poses_b_lift, poses_b_end, STEP_INTERPOLATIONS, STEP_PHASE_DURATION_S / 2)
            self._interpolate_legs(TRIPOD_B, poses_b_end, poses_b_end, 1, STEP_PHASE_DURATION_S / 4)
            self._interpolate_legs(TRIPOD_A, poses_a_start, poses_a_end, STEP_INTERPOLATIONS, STEP_PHASE_DURATION_S)

    def marche_arriere(self, n_pas=1):
        """Marche arrière : même principe que marche_avant, sens inverse."""
        coxa_fwd, coxa_back = self._get_forward_back_poses(forward=False)
        stance = (STANCE_FEMUR_DEG, STANCE_TIBIA_DEG)
        lift = (STEP_LIFT_FEMUR_DEG, STEP_LIFT_TIBIA_DEG)
        n = max(1, int(n_pas))
        for _ in range(n):
            # Phase 1 : A transfert back→fwd (en fait arrière→avant = recul), B appui fwd→back
            poses_a_start = [(coxa_fwd, stance[0], stance[1]) for _ in TRIPOD_A]
            poses_a_lift = [(coxa_fwd, lift[0], lift[1]) for _ in TRIPOD_A]
            poses_a_end = [(coxa_back, stance[0], stance[1]) for _ in TRIPOD_A]
            poses_b_start = [(coxa_back, stance[0], stance[1]) for _ in TRIPOD_B]
            poses_b_end = [(coxa_fwd, stance[0], stance[1]) for _ in TRIPOD_B]
            self._interpolate_legs(TRIPOD_A, poses_a_start, poses_a_lift, STEP_INTERPOLATIONS, STEP_PHASE_DURATION_S / 4)
            self._interpolate_legs(TRIPOD_A, poses_a_lift, poses_a_end, STEP_INTERPOLATIONS, STEP_PHASE_DURATION_S / 2)
            self._interpolate_legs(TRIPOD_A, poses_a_end, poses_a_end, 1, STEP_PHASE_DURATION_S / 4)
            self._interpolate_legs(TRIPOD_B, poses_b_start, poses_b_end, STEP_INTERPOLATIONS, STEP_PHASE_DURATION_S)
            # Phase 2 : B transfert, A appui
            poses_b_start = [(coxa_fwd, stance[0], stance[1]) for _ in TRIPOD_B]
            poses_b_lift = [(coxa_fwd, lift[0], lift[1]) for _ in TRIPOD_B]
            poses_b_end = [(coxa_back, stance[0], stance[1]) for _ in TRIPOD_B]
            poses_a_start = [(coxa_back, stance[0], stance[1]) for _ in TRIPOD_A]
            poses_a_end = [(coxa_fwd, stance[0], stance[1]) for _ in TRIPOD_A]
            self._interpolate_legs(TRIPOD_B, poses_b_start, poses_b_lift, STEP_INTERPOLATIONS, STEP_PHASE_DURATION_S / 4)
            self._interpolate_legs(TRIPOD_B, poses_b_lift, poses_b_end, STEP_INTERPOLATIONS, STEP_PHASE_DURATION_S / 2)
            self._interpolate_legs(TRIPOD_B, poses_b_end, poses_b_end, 1, STEP_PHASE_DURATION_S / 4)
            self._interpolate_legs(TRIPOD_A, poses_a_start, poses_a_end, STEP_INTERPOLATIONS, STEP_PHASE_DURATION_S)

    def rotation(self, sens_droite=True, n_pas=1):
        """
        Rotation sur place. sens_droite=True = tourner à droite (horaire).
        Même tripode : pattes droites et gauches avec coxa opposés.
        """
        rot = self._get_rotation_poses(turn_right=sens_droite)
        stance = (STANCE_FEMUR_DEG, STANCE_TIBIA_DEG)
        lift = (STEP_LIFT_FEMUR_DEG, STEP_LIFT_TIBIA_DEG)
        n = max(1, int(n_pas))
        for _ in range(n):
            # Phase 1 : A transfert, B appui
            poses_a_start = [(rot[i][1], stance[0], stance[1]) for i in TRIPOD_A]
            poses_a_lift = [(rot[i][1], lift[0], lift[1]) for i in TRIPOD_A]
            poses_a_end = [(rot[i][0], stance[0], stance[1]) for i in TRIPOD_A]
            poses_b_start = [(rot[i][0], stance[0], stance[1]) for i in TRIPOD_B]
            poses_b_end = [(rot[i][1], stance[0], stance[1]) for i in TRIPOD_B]
            self._interpolate_legs(TRIPOD_A, poses_a_start, poses_a_lift, ROTATION_INTERPOLATIONS, ROTATION_PHASE_DURATION_S / 4)
            self._interpolate_legs(TRIPOD_A, poses_a_lift, poses_a_end, ROTATION_INTERPOLATIONS, ROTATION_PHASE_DURATION_S / 2)
            self._interpolate_legs(TRIPOD_A, poses_a_end, poses_a_end, 1, ROTATION_PHASE_DURATION_S / 4)
            self._interpolate_legs(TRIPOD_B, poses_b_start, poses_b_end, ROTATION_INTERPOLATIONS, ROTATION_PHASE_DURATION_S)
            # Phase 2 : B transfert, A appui
            poses_b_start = [(rot[i][1], stance[0], stance[1]) for i in TRIPOD_B]
            poses_b_lift = [(rot[i][1], lift[0], lift[1]) for i in TRIPOD_B]
            poses_b_end = [(rot[i][0], stance[0], stance[1]) for i in TRIPOD_B]
            poses_a_start = [(rot[i][0], stance[0], stance[1]) for i in TRIPOD_A]
            poses_a_end = [(rot[i][1], stance[0], stance[1]) for i in TRIPOD_A]
            self._interpolate_legs(TRIPOD_B, poses_b_start, poses_b_lift, ROTATION_INTERPOLATIONS, ROTATION_PHASE_DURATION_S / 4)
            self._interpolate_legs(TRIPOD_B, poses_b_lift, poses_b_end, ROTATION_INTERPOLATIONS, ROTATION_PHASE_DURATION_S / 2)
            self._interpolate_legs(TRIPOD_B, poses_b_end, poses_b_end, 1, ROTATION_PHASE_DURATION_S / 4)
            self._interpolate_legs(TRIPOD_A, poses_a_start, poses_a_end, ROTATION_INTERPOLATIONS, ROTATION_PHASE_DURATION_S)

    def sequence_test(self, duree_pose=0.5):
        """Séquence de test : lever chaque patte à tour de rôle."""
        self.repose()
        time.sleep(duree_pose)
        for i in range(NUM_LEGS):
            self.leve_patte(i, 0.8)
            time.sleep(duree_pose)
            self.pose_patte(i)
            time.sleep(duree_pose)
        self.repose()

    @property
    def is_dummy(self):
        return self.driver.is_dummy
