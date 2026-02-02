# -*- coding: utf-8 -*-
"""
Pilotage des PCA9685 (1 ou 2 cartes) pour 18 servos.
Convertit angle (degrés) -> pulse (µs) avec calibration (offset, min/max).
"""

from config import (
    PCA9685_ADDRESSES,
    PCA9685_FREQUENCY_HZ,
    CHANNEL_MAP,
    SERVO_PULSE_MIN_US,
    SERVO_PULSE_MAX_US,
)

# Import du driver matériel ou dummy (Raspberry Pi / Linux avec I2C)
try:
    import board
    from adafruit_pca9685 import PCA9685
    _HARDWARE_AVAILABLE = True
except (ImportError, NotImplementedError):
    _HARDWARE_AVAILABLE = False


class PCA9685Driver:
    """
    Contrôle jusqu'à 18 servos via 1 ou 2 PCA9685.
    calibration_map: liste de dict pour chaque canal 0..17 :
        {"offset": 0, "min_us": 500, "max_us": 2500} (optionnel)
    """

    def __init__(self, calibration_map=None):
        self.calibration_map = calibration_map or [{}] * 18
        # Compléter les 18 entrées
        while len(self.calibration_map) < 18:
            self.calibration_map.append({})
        self._boards = []
        self._dummy = not _HARDWARE_AVAILABLE
        if self._dummy:
            print("[PCA9685] Mode dummy (pas de matériel I2C)")
            return
        self._init_boards()

    def _init_boards(self):
        i2c = board.I2C()
        for addr in PCA9685_ADDRESSES:
            pca = PCA9685(i2c, address=addr)
            pca.frequency = PCA9685_FREQUENCY_HZ
            self._boards.append(pca)

    def _angle_to_pulse_us(self, channel: int, angle_deg: float) -> int:
        """
        Angle logique (degrés) -> pulse µs.
        Utilise neutral_deg, min_deg, max_deg et neutral_us, min_us, max_us.
        Segment [min_deg, neutral_deg] -> [min_us, neutral_us],
        [neutral_deg, max_deg] -> [neutral_us, max_us].
        """
        cal = self.calibration_map[channel] if channel < len(self.calibration_map) else {}
        offset = cal.get("offset", 0)
        angle_deg = angle_deg + offset
        neutral_deg = cal.get("neutral_deg", 0.0)
        min_deg = cal.get("min_deg", -90.0)
        max_deg = cal.get("max_deg", 90.0)
        neutral_us = cal.get("neutral_us", 1500)
        min_us = cal.get("min_us", SERVO_PULSE_MIN_US)
        max_us = cal.get("max_us", SERVO_PULSE_MAX_US)
        angle_deg = max(min_deg, min(max_deg, angle_deg))
        if angle_deg <= neutral_deg and neutral_deg > min_deg:
            t = (angle_deg - min_deg) / (neutral_deg - min_deg)
            pulse = min_us + t * (neutral_us - min_us)
        elif angle_deg > neutral_deg and max_deg > neutral_deg:
            t = (angle_deg - neutral_deg) / (max_deg - neutral_deg)
            pulse = neutral_us + t * (max_us - neutral_us)
        else:
            pulse = neutral_us
        return int(max(min_us, min(max_us, pulse)))

    def set_angle(self, channel: int, angle_deg: float):
        """Pilote le canal logique (0-17) à l'angle donné en degrés."""
        if channel < 0 or channel >= 18:
            return
        pulse_us = self._angle_to_pulse_us(channel, angle_deg)
        self.set_pulse_us(channel, pulse_us)

    def set_pulse_us(self, channel: int, pulse_us: int):
        """Pilote un canal en pulse direct (µs). Utile pour la calibration."""
        if channel < 0 or channel >= 18:
            return
        if self._dummy:
            print(f"  [dummy] canal {channel} -> pulse {pulse_us} µs")
            return
        board_idx, pca_ch = CHANNEL_MAP[channel]
        # API Adafruit : duty_cycle 16 bits (0-65535). À 50 Hz, période = 20 ms = 20000 µs.
        duty = int(65535 * pulse_us / 20000)
        duty = max(0, min(65535, duty))
        self._boards[board_idx].channels[pca_ch].duty_cycle = duty

    def set_angle_rad(self, channel: int, angle_rad: float):
        """Pilote par angle en radians (conversion interne en degrés)."""
        import math
        self.set_angle(channel, math.degrees(angle_rad))

    @property
    def is_dummy(self):
        return self._dummy
