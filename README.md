# Hexapode — 6 pattes × 3 servos (PCA9685)

Projet Python pour piloter un hexapode avec **3 moteurs par patte** (coxa, femur, tibia) via **PCA9685** (1 ou 2 cartes I2C).

## Prérequis

- **Raspberry Pi** (ou autre SBC avec I2C) pour le pilotage réel
- **1 ou 2 PCA9685** (2 cartes nécessaires pour 18 servos : adresses 0x40 et 0x41)
- **Python 3.7+**

## Installation

```bash
cd Hexapode
pip install -r requirements.txt
```

- **Si l’installation échoue** (souvent à cause de `pygame` sur Python 3.13+ ou Windows) : installez uniquement les dépendances PCA9685 puis pygame à part :
  ```bash
  pip install adafruit-circuitpython-pca9685 Adafruit-Blinka
  pip install pygame
  ```
  Si `pygame` ne s’installe pas (compilation), utilisez **Python 3.11 ou 3.12** pour la télécommande, ou lancez sans télécommande (Bluetooth uniquement sur le Pi).

Sur Raspberry Pi, activer I2C : `sudo raspi-config` → Interface Options → I2C → Enable.

## Câblage

- **Raspberry Pi** : 3.3V, GND, SDA (GPIO2), SCL (GPIO3) vers les PCA9685
- **Alimentation servos** : 5–6 V externe (3–5 A recommandé) sur le bloc vis des PCA9685, **pas** depuis le Pi
- **Deuxième PCA9685** : cavalier A0 soudé pour adresse 0x41

Voir [docs/SCHEMA_LOGIQUE.md](docs/SCHEMA_LOGIQUE.md) pour le schéma détaillé et le mapping des canaux.

## Calibration des servos

1. Lancer le script de calibration :
   ```bash
   python calibrate.py
   ```
2. Sélectionner un canal (0–17) avec `n <canal>` (ex. `n 0` = coxa patte 0).
3. Envoyer un pulse en µs avec `p <pulse_us>` (ex. `p 1500` = milieu). Ajuster jusqu’à la position “neutre” souhaitée.
4. Définir l’offset si besoin : `o <degrés>` (ex. `o 5`).
5. **Tester les limites** : `test_limites`. **Tester une patte** : `test_patte 0` (ou 1-5). Si la patte bouge sans forcer, c'est bon. Ajuster min/max avec `min_us`, `max_us`, `min_deg`, `max_deg`.
6. Définir angles : `neutral_deg 0`, `min_deg`, `max_deg` selon la mécanique.
7. Sauvegarder : `s`. Quitter : `q`.

La calibration est enregistrée dans **calibration.json** à la racine du projet.

## Test rapide

```bash
python main.py
```

- Sans matériel I2C (ex. sur PC) : le script tourne en **mode dummy** (affichage des commandes, pas de mouvement).
- Avec Raspberry Pi et PCA9685 branchés : l’hexapode exécute séquence test, marche avant/arrière et rotation.

## Mouvements

- **Marche avant** : `robot.marche_avant(n_pas=2)`
- **Marche arrière** : `robot.marche_arriere(n_pas=2)`
- **Rotation** : `robot.rotation(sens_droite=True, n_pas=2)` ou `robot.rotation(sens_droite=False, n_pas=2)`

La démarche est de type **tripode** (deux groupes de 3 pattes alternent transfert et appui). Paramètres dans `config.py` : `STEP_COXA_DEG`, `STEP_PHASE_DURATION_S`, `ROTATION_COXA_DEG`, etc.

## Structure du code

| Fichier | Rôle |
|---------|------|
| `config.py` | Canaux, fréquences, plages d’angles par défaut |
| `pca9685_driver.py` | Pilotage 1 ou 2 PCA9685, angle → pulse avec calibration |
| `leg.py` | Une patte (coxa, femur, tibia) |
| `hexapod.py` | Robot : 6 pattes, repos, marche avant/arrière, rotation, séquence test |
| `calibration.py` | Chargement / sauvegarde de calibration.json |
| `calibrate.py` | Script interactif de calibration |
| `main.py` | Démo : repos + séquence test + marche + rotation |
| `kinematics.py` | Cinématique inverse (IK) : position pied → angles |
| `imu.py` | IMU optionnelle (MPU6050) |
| `remote.py` | Télécommande clavier + manette |
| `bluetooth_controller.py` | Serveur Bluetooth SPP |
| `main_control.py` | Boucle : IK + télécommande + Bluetooth + IMU |

**Marche fluide IK** : `robot.marche_avant_ik()`, `robot.marche_arriere_ik()`, `robot.rotation_ik(sens_droite=True)`. **Contrôle** : `python main_control.py` — WASD / flèches, manette, Bluetooth (avancer, reculer, gauche, droite, stop). IMU optionnelle : MPU6050, roll/pitch.

## Un seul PCA9685 (16 canaux)

Avec une seule carte, seules **5 pattes** sont utilisées (canaux 0–14). Dans `config.py`, vous pouvez réduire `NUM_LEGS` à 5 pour désactiver la patte 5.
