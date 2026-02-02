# -*- coding: utf-8 -*-
"""
Télécommande : clavier (pygame) et manette (gamepad) optionnelle.
Retourne des commandes : "avancer", "reculer", "gauche", "droite", "stop", None.
"""

import sys

_pygame_initialized = False
_joystick = None


def _init_pygame():
    global _pygame_initialized, _joystick
    if _pygame_initialized:
        return True
    try:
        import pygame
        pygame.init()
        pygame.display.set_mode((1, 1), pygame.NOFRAME)
        if pygame.joystick.get_count() > 0:
            _joystick = pygame.joystick.Joystick(0)
            _joystick.init()
        _pygame_initialized = True
        return True
    except Exception:
        return False


def get_command_keyboard():
    """
    Lit une touche (non bloquant si possible). Retourne "avancer"|"reculer"|"gauche"|"droite"|"stop"|None.
    Utilise pygame pour les flèches et WASD.
    """
    if not _init_pygame():
        return None
    try:
        import pygame
        for e in pygame.event.get():
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_UP, pygame.K_w):
                    return "avancer"
                if e.key in (pygame.K_DOWN, pygame.K_s):
                    return "reculer"
                if e.key in (pygame.K_LEFT, pygame.K_a):
                    return "gauche"
                if e.key in (pygame.K_RIGHT, pygame.K_d):
                    return "droite"
                if e.key in (pygame.K_SPACE, pygame.K_ESCAPE):
                    return "stop"
    except Exception:
        pass
    return None


def get_command_joystick(axis_threshold: float = 0.5):
    """
    Lit la manette (axe gauche ou croix). Retourne "avancer"|"reculer"|"gauche"|"droite"|"stop"|None.
    """
    if not _init_pygame():
        return None
    try:
        import pygame
        if pygame.joystick.get_count() == 0:
            return None
        joy = pygame.joystick.Joystick(0)
        if not joy.get_init():
            joy.init()
        pygame.event.pump()
        # Axe 1 = gauche droite, axe 2 = avant arrière (souvent)
        ax = joy.get_axis(0) if joy.get_numaxes() > 0 else 0
        ay = joy.get_axis(1) if joy.get_numaxes() > 1 else 0
        if ay < -axis_threshold:
            return "avancer"
        if ay > axis_threshold:
            return "reculer"
        if ax < -axis_threshold:
            return "gauche"
        if ax > axis_threshold:
            return "droite"
        # Bouton pour stop
        for i in range(min(joy.get_numbuttons(), 4)):
            if joy.get_button(i):
                return "stop"
    except Exception:
        pass
    return None


def get_command_continuous():
    """
    Retourne la direction actuelle si une touche (ou axe manette) est maintenue.
    Permet une marche continue tant que la touche est enfoncée.
    """
    if not _init_pygame():
        return None
    try:
        import pygame
        pygame.event.pump()
        keys = pygame.key.get_pressed()
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            return "avancer"
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            return "reculer"
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            return "gauche"
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            return "droite"
        if keys[pygame.K_SPACE] or keys[pygame.K_ESCAPE]:
            return "stop"
        cmd = get_command_joystick()
        if cmd is not None:
            return cmd
    except Exception:
        pass
    return None


def get_command(use_joystick: bool = True):
    """
    Combine clavier (événement) et manette : retourne la première commande détectée.
    """
    cmd = get_command_keyboard()
    if cmd is not None:
        return cmd
    if use_joystick:
        cmd = get_command_joystick()
        if cmd is not None:
            return cmd
    return None
