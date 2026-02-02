# -*- coding: utf-8 -*-
"""
Contrôle Bluetooth (SPP / RFCOMM) : serveur qui écoute les commandes.
Commandes texte : avancer, reculer, gauche, droite, stop, repose, marche_ik, rotation_d, rotation_g.
"""

import socket
import threading

# Commandes reconnues (minuscules)
COMMANDS = {"avancer", "reculer", "gauche", "droite", "stop", "repose", "marche_ik", "rotation_d", "rotation_g"}

_listener_socket = None
_client_socket = None
_last_command = None
_lock = threading.Lock()


def _parse_line(line: str):
    """Retourne une commande reconnue ou None."""
    line = line.strip().lower()
    if not line:
        return None
    if line in COMMANDS:
        return line
    # Alias
    if line in ("f", "forward", "avant"):
        return "avancer"
    if line in ("b", "back", "arriere"):
        return "reculer"
    if line in ("l", "left"):
        return "gauche"
    if line in ("r", "right"):
        return "droite"
    if line in ("s", "q"):
        return "stop"
    return None


def start_server(port: int = 1):
    """
    Démarre le serveur Bluetooth RFCOMM sur le canal port (1 = canal SPP standard).
    À appeler une fois. Les connexions entrantes sont acceptées en arrière-plan.
    """
    global _listener_socket
    try:
        _listener_socket = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
        _listener_socket.bind(("", port))
        _listener_socket.listen(1)
        th = threading.Thread(target=_accept_loop, daemon=True)
        th.start()
        return True
    except (OSError, AttributeError):
        # AF_BLUETOOTH peut être absent (Windows, ou Bluetooth désactivé)
        return False


def _accept_loop():
    """Boucle d'acceptation des clients Bluetooth."""
    global _listener_socket, _client_socket
    while _listener_socket:
        try:
            client, _ = _listener_socket.accept()
            with _lock:
                if _client_socket:
                    try:
                        _client_socket.close()
                    except Exception:
                        pass
                _client_socket = client
            _read_loop(client)
        except (OSError, Exception):
            break


def _read_loop(client):
    """Lit les lignes du client et met à jour _last_command."""
    global _client_socket, _last_command
    try:
        buf = b""
        while True:
            data = client.recv(128)
            if not data:
                break
            buf += data
            while b"\n" in buf or b"\r" in buf:
                line, _, buf = buf.partition(b"\n")
                if b"\r" in line:
                    line = line.split(b"\r")[0]
                cmd = _parse_line(line.decode("utf-8", errors="ignore"))
                if cmd is not None:
                    with _lock:
                        _last_command = cmd
    except Exception:
        pass
    with _lock:
        if _client_socket is client:
            _client_socket = None
    try:
        client.close()
    except Exception:
        pass


def get_bluetooth_command():
    """
    Retourne la dernière commande reçue par Bluetooth et la consomme (une seule fois).
    Retourne None si aucune commande en attente.
    """
    global _last_command
    with _lock:
        cmd = _last_command
        _last_command = None
        return cmd


def is_bluetooth_available():
    """True si le socket Bluetooth est disponible sur cette plateforme."""
    try:
        socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
        return True
    except (AttributeError, OSError):
        return False
