# -*- coding: utf-8 -*-
"""
Module IMU optionnel (MPU6050) : accéléromètre + gyroscope.
Fournit orientation (roll, pitch) par fusion simple ou données brutes.
"""

import math

_imu_instance = None


def _try_mpu6050():
    """Essaie d'initialiser un MPU6050 (lib mpu6050-raspberrypi)."""
    try:
        from mpu6050 import mpu6050
        return mpu6050(0x68)
    except (ImportError, OSError, Exception):
        return None


def _try_adafruit_mpu():
    """Essaie Adafruit MPU6050 (CircuitPython)."""
    try:
        import board
        import adafruit_mpu6050
        i2c = board.I2C()
        return adafruit_mpu6050.MPU6050(i2c)
    except (ImportError, NotImplementedError, Exception):
        return None


def init_imu():
    """Initialise l'IMU si disponible. Retourne True si OK."""
    global _imu_instance
    if _imu_instance is not None:
        return True
    _imu_instance = _try_mpu6050()
    if _imu_instance is not None:
        return True
    _imu_instance = _try_adafruit_mpu()
    return _imu_instance is not None


def get_accel_gyro():
    """
    Retourne (accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z) ou None.
    Accélération en g, gyro en deg/s.
    """
    global _imu_instance
    if _imu_instance is None and not init_imu():
        return None
    try:
        if hasattr(_imu_instance, "get_accel_data") and hasattr(_imu_instance, "get_gyro_data"):
            a = _imu_instance.get_accel_data()
            g = _imu_instance.get_gyro_data()
            return (a["x"], a["y"], a["z"], g["x"], g["y"], g["z"])
        if hasattr(_imu_instance, "acceleration") and hasattr(_imu_instance, "gyro"):
            a = _imu_instance.acceleration
            g = _imu_instance.gyro
            return (a[0] / 9.81, a[1] / 9.81, a[2] / 9.81, math.degrees(g[0]), math.degrees(g[1]), math.degrees(g[2]))
    except (OSError, RuntimeError):
        pass
    return None


def get_roll_pitch():
    """
    Retourne (roll_deg, pitch_deg) à partir de l'accéléromètre (inclinaison).
    roll = rotation autour de X (avant-arrière), pitch = autour de Y (gauche-droite).
    Retourne None si pas d'IMU.
    """
    data = get_accel_gyro()
    if data is None:
        return None
    ax, ay, az = data[0], data[1], data[2]
    roll = math.degrees(math.atan2(ay, math.sqrt(ax * ax + az * az)))
    pitch = math.degrees(math.atan2(-ax, math.sqrt(ay * ay + az * az)))
    return (roll, pitch)


def is_available():
    """True si un IMU est détecté."""
    return _imu_instance is not None or init_imu()
