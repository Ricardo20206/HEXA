# -*- coding: utf-8 -*-
"""
Cinématique inverse (IK) pour une patte 3R : coxa, femur, tibia.
Repère patte : origine = articulation coxa ; X avant, Y gauche, Z bas (mm).
"""

import math
from config import (
    NUM_LEGS,
    LEG_COXA_MM,
    LEG_FEMUR_MM,
    LEG_TIBIA_MM,
    BODY_LEG_OFFSETS_MM,
)


def leg_ik(x_mm: float, y_mm: float, z_mm: float):
    """
    Inverse kinematics : position du pied (x, y, z) en mm dans le repère patte
    (origine = coxa, X avant, Y gauche, Z bas) -> angles (coxa_deg, femur_deg, tibia_deg).
    Retourne None si la cible est hors portée.
    """
    L2 = LEG_FEMUR_MM
    L3 = LEG_TIBIA_MM
    r = math.sqrt(x_mm * x_mm + y_mm * y_mm)
    d_sq = r * r + z_mm * z_mm
    d = math.sqrt(d_sq)
    if d > L2 + L3 or d < abs(L2 - L3):
        return None
    cos_tibia = (d_sq - L2 * L2 - L3 * L3) / (2 * L2 * L3)
    cos_tibia = max(-1.0, min(1.0, cos_tibia))
    tibia_rad = math.acos(cos_tibia)
    # Solution "elbow down"
    k1 = L2 + L3 * math.cos(tibia_rad)
    k2 = L3 * math.sin(tibia_rad)
    femur_rad = math.atan2(z_mm, r) - math.atan2(k2, k1)
    coxa_rad = math.atan2(y_mm, x_mm)
    coxa_deg = math.degrees(coxa_rad)
    femur_deg = math.degrees(femur_rad)
    tibia_deg = math.degrees(tibia_rad)
    return (coxa_deg, femur_deg, tibia_deg)


def body_to_leg_frame(leg_index: int, x_body: float, y_body: float, z_body: float):
    """
    Convertit une position (x_body, y_body, z_body) dans le repère corps (X avant, Y gauche, Z bas)
    en position dans le repère de la patte leg_index (origine = coxa de cette patte).
    """
    if leg_index < 0 or leg_index >= NUM_LEGS:
        return (x_body, y_body, z_body)
    ox, oy = BODY_LEG_OFFSETS_MM[leg_index]
    # Origine patte = position coxa = (ox, oy, 0) en corps
    x_leg = x_body - ox
    y_leg = y_body - oy
    z_leg = z_body
    return (x_leg, y_leg, z_leg)


# Décalage avant du pied par rapport au montage (mm) pour une stance stable
STANCE_FORWARD_MM = 20.0


def default_stance_foot_body(leg_index: int, stride_mm: float = 0):
    """
    Position du pied au repos (stance) dans le repère corps pour la patte leg_index.
    stride_mm = 0 : position neutre ; >0 décalage avant, <0 arrière (pour phase de marche).
    """
    ox, oy = BODY_LEG_OFFSETS_MM[leg_index]
    z_default = LEG_FEMUR_MM * 0.4 + LEG_TIBIA_MM * 0.6
    return (ox + STANCE_FORWARD_MM + stride_mm, oy, z_default)
