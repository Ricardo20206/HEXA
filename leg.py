# -*- coding: utf-8 -*-
"""
Représentation d'une patte : 3 servos (coxa, femur, tibia).
"""

from config import (
    NUM_JOINTS_PER_LEG,
    JOINT_NAMES,
    DEFAULT_ANGLE_LIMITS,
)


class Leg:
    """Une patte avec 3 articulations (coxa, femur, tibia)."""

    def __init__(self, leg_index: int, driver):
        """
        leg_index: 0..5
        driver: instance de PCA9685Driver
        """
        self.leg_index = leg_index
        self.driver = driver
        self.base_channel = leg_index * NUM_JOINTS_PER_LEG
        self._limits = dict(DEFAULT_ANGLE_LIMITS)

    def _channel(self, joint_index: int) -> int:
        return self.base_channel + joint_index

    def _clamp(self, joint_name: str, angle_deg: float) -> float:
        low, high = self._limits.get(joint_name, (-90, 90))
        return max(low, min(high, angle_deg))

    def set_angle(self, joint_index: int, angle_deg: float):
        """Pilote une articulation (0=coxa, 1=femur, 2=tibia)."""
        name = JOINT_NAMES[joint_index]
        angle_deg = self._clamp(name, angle_deg)
        ch = self._channel(joint_index)
        self.driver.set_angle(ch, angle_deg)

    def set_angles(self, coxa_deg: float, femur_deg: float, tibia_deg: float):
        """Pilote les 3 articulations en une fois."""
        self.set_angle(0, coxa_deg)
        self.set_angle(1, femur_deg)
        self.set_angle(2, tibia_deg)

    def set_pose(self, pose: dict):
        """Pose = {"coxa": x, "femur": y, "tibia": z}."""
        for i, name in enumerate(JOINT_NAMES):
            if name in pose:
                self.set_angle(i, pose[name])

    def set_limits(self, joint_name: str, min_deg: float, max_deg: float):
        """Ajuste les limites d'angle pour une articulation."""
        self._limits[joint_name] = (min_deg, max_deg)
