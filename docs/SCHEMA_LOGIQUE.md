# Schéma logique — Hexapode 6 pattes × 3 servos

## 1. Vue d'ensemble

```
                    AVANT
              Patte 0    Patte 1
                 \        /
                  \      /
                   \    /
                    \  /
              --------  --------   Corps
                    /  \
                   /    \
                  /      \
                 /        \
              Patte 5    Patte 2
                    ARRIÈRE
              Patte 4    Patte 3
```

- **6 pattes** : numérotées 0 à 5 (0–1 avant, 2–3 milieu, 4–5 arrière).
- **3 servos par patte** :
  - **Coxa** (hanche) : rotation gauche/droite
  - **Femur** (cuisse) : levée avant/arrière
  - **Tibia** (tibia) : genou, pliage

## 2. Numérotation des servos (canaux PCA9685)

Un PCA9685 a **16 canaux**. Pour **18 servos** il faut **2 × PCA9685** (adresses I2C 0x40 et 0x41).

| Patte | Coxa (hanche) | Femur (cuisse) | Tibia (genou) |
|-------|----------------|----------------|---------------|
| 0     | Canal 0        | Canal 1        | Canal 2       |
| 1     | Canal 3        | Canal 4        | Canal 5       |
| 2     | Canal 6        | Canal 7        | Canal 8       |
| 3     | Canal 9        | Canal 10       | Canal 11      |
| 4     | Canal 12       | Canal 13       | Canal 14      |
| 5     | Canal 15 (PCA1) | Canal 16 (PCA2) | Canal 17 (PCA2) |

- **PCA9685 #1** (0x40) : canaux 0–15 → pattes 0 à 4 + coxa patte 5  
- **PCA9685 #2** (0x41) : canaux 0–1 → femur et tibia patte 5  

*(Dans le code, un seul “canal logique” 0–17 est utilisé ; le driver gère les deux cartes.)*

## 3. Convention des angles (en degrés)

- **0°** = position “neutre” (définie à la calibration).
- Angles **positifs** / **négatifs** selon l’axe de chaque servo (coxa, femur, tibia), cohérents avec la marche.

Exemple pour une patte type :
- Coxa : -45° à +45° (rotation)
- Femur : -30° à +60° (levée)
- Tibia : -90° à +30° (pliage)

Les valeurs réelles dépendent du montage mécanique et de la calibration.

## 4. Câblage PCA9685

```
Raspberry Pi (ou autre SBC)          PCA9685 #1 (0x40)        PCA9685 #2 (0x41)
-----------------------------        -----------------        -----------------
3.3V  ---------------------------->  VCC                     VCC
GND   ---------------------------->  GND                     GND
GPIO2 (SDA) ---------------------->  SDA  -----------------> SDA
GPIO3 (SCL) ---------------------->  SCL  -----------------> SCL

Alimentation servos (5–6 V, 3–5 A recommandé) :
  Alim externe 5V+ ----> V+ des deux PCA9685 (bloc vis)
  Alim externe GND ----> GND des deux PCA9685 (bloc vis)
  NE PAS alimenter les servos depuis le Raspberry.
```

- **Adresse PCA9685 #2** : souder le cavalier **A0** pour obtenir 0x41 (A1, A2, A3, A4 = non soudés pour 0x40 sur la première carte).

## 5. Flux logiciel

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Script / Main  │────>│  Hexapod         │────>│  Leg (×6)       │
│  (commandes)    │     │  (coordination)  │     │  3 angles/patte │
└─────────────────┘     └────────┬─────────┘     └────────┬────────┘
                                 │                        │
                                 v                        v
                        ┌────────────────────────────────────────┐
                        │  PCA9685Driver                         │
                        │  - Calibration (angle -> pulse µs)      │
                        │  - 2 cartes I2C 0x40, 0x41             │
                        └────────────────────────────────────────┘
```

## 6. Fichiers du projet

| Fichier | Rôle |
|---------|------|
| `config.py` | Mapping canaux, fréquences, plages par défaut |
| `pca9685_driver.py` | Pilotage PCA9685 (1 ou 2 cartes), pulse en µs |
| `leg.py` | Une patte : coxa, femur, tibia ; set_angles() |
| `hexapod.py` | Robot : 6 pattes, commandes groupe (repos, avancer, etc.) |
| `calibration.py` | Chargement / sauvegarde des offsets et plages par servo |
| `calibrate.py` | Script interactif de calibration (un servo à la fois) |
| `main.py` | Démo : init, calibration, séquence de test |

---

## 7. Méthode de calibration des servos

1. **Objectif** : Pour chaque servo, trouver l’angle neutre, l’angle min et l’angle max (et les pulse µs), puis tester les limites et tester une patte (sans forcer).
2. **Outils** : Script `calibrate.py` (mode interactif).
3. **Procédure** : Lancer `python calibrate.py`. Pour chaque canal : `n <0-17>`, puis `p <pulse_us>` pour régler la position, `o <degrés>` pour l’offset, `min`/`max` pour les bornes. Sauvegarder avec `s`.
4. La calibration est enregistrée dans `calibration.json` et chargée au démarrage du robot.

---

*Ce schéma reste valable si vous n’avez qu’un seul PCA9685 : utilisez alors 5 pattes complètes (canaux 0–14) et désactivez la patte 5 dans la config.*
