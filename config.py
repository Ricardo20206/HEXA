# -*- coding: utf-8 -*-
"""
Configuration de l'hexapode : canaux PCA9685, plages d'angles, fréquences.
"""

# --- PCA9685 ---
# Un PCA9685 = 16 canaux. 18 servos = 2 cartes (0x40 + 0x41).
PCA9685_ADDRESSES = [0x40, 0x41]
PCA9685_FREQUENCY_HZ = 50  # 50 Hz standard pour servos

# --- Mapping canal logique (0-17) -> (carte_index, canal_pca) ---
# Patte 0: 0,1,2  Patte 1: 3,4,5  ...  Patte 5: 15,16,17 (15 sur carte 0, 16-17 sur carte 1)
def get_channel_map():
    """Retourne une liste de (board_index, channel)."""
    m = []
    for leg in range(6):
        for joint in range(3):
            ch = leg * 3 + joint
            board = 0 if ch < 16 else 1
            pca_ch = ch if ch < 16 else ch - 16
            m.append((board, pca_ch))
    return m

CHANNEL_MAP = get_channel_map()

# Noms des articulations par index (0=coxa, 1=femur, 2=tibia)
JOINT_NAMES = ("coxa", "femur", "tibia")

# --- Plages d'angles par défaut (degrés) : (min, max) ---
# À ajuster selon votre mécanique ; la calibration peut les écraser.
DEFAULT_ANGLE_LIMITS = {
    "coxa": (-45, 45),
    "femur": (-30, 60),
    "tibia": (-90, 30),
}

# --- Plages de pulse en microsecondes (servo standard ~1000–2000 µs) ---
SERVO_PULSE_MIN_US = 500
SERVO_PULSE_MAX_US = 2500
SERVO_PULSE_NEUTRAL_US = 1500

# --- Fichier de calibration (offsets et éventuellement min/max par canal) ---
CALIBRATION_FILE = "calibration.json"

# --- Nombre de pattes et d'articulations ---
NUM_LEGS = 6
NUM_JOINTS_PER_LEG = 3

# --- Marche (démarche tripode) ---
# Tripode A et B : pendant que A est en phase de transfert (pattes en l'air), B est en appui (pousse).
TRIPOD_A = (0, 2, 4)   # pattes 0, 2, 4
TRIPOD_B = (1, 3, 5)   # pattes 1, 3, 5

# Amplitude d'un pas en degrés (coxa) pour marche avant/arrière
STEP_COXA_DEG = 15.0
# Hauteur de levée (femur/tibia) pendant le transfert
STEP_LIFT_FEMUR_DEG = 25.0
STEP_LIFT_TIBIA_DEG = -20.0
# Position repos (femur, tibia) au sol
STANCE_FEMUR_DEG = 20.0
STANCE_TIBIA_DEG = -50.0
# Durée d'une demi-phase (transfert ou appui) en secondes
STEP_PHASE_DURATION_S = 0.4
# Nombre d'interpolations par phase (mouvement plus fluide)
STEP_INTERPOLATIONS = 5

# --- Rotation sur place ---
# Pattes "gauche" et "droite" (vue de dessus, avant = haut).
# Rotation horaire : pattes droites reculent (coxa -), pattes gauches avancent (coxa +).
LEFT_LEGS = (1, 3, 5)
RIGHT_LEGS = (0, 2, 4)
ROTATION_COXA_DEG = 12.0
ROTATION_PHASE_DURATION_S = 0.4
ROTATION_INTERPOLATIONS = 5

# --- Cinématique inverse (IK) ---
# Longueurs des segments en mm (ajuster selon votre châssis)
LEG_COXA_MM = 25.0   # hanche (corps -> articulation coxa)
LEG_FEMUR_MM = 50.0  # cuisse
LEG_TIBIA_MM = 65.0  # tibia
# Position des pattes dans le repère corps (mm) : (x avant, y gauche). Pattes 0,2,4 droite ; 1,3,5 gauche.
BODY_LEG_OFFSETS_MM = [
    (60, -40),   # 0 avant droite
    (60, 40),    # 1 avant gauche
    (0, -50),    # 2 milieu droite
    (0, 50),     # 3 milieu gauche
    (-60, -40),  # 4 arrière droite
    (-60, 40),   # 5 arrière gauche
]
# Marche IK : amplitude du pas (mm), hauteur de levée (mm), durée cycle (s), pas d'interpolation
IK_STRIDE_MM = 30.0
IK_STEP_HEIGHT_MM = 15.0
IK_CYCLE_TIME_S = 0.8
IK_INTERP_PER_CYCLE = 40
# Rotation IK : rayon effectif (mm)
IK_ROTATION_RADIUS_MM = 25.0
