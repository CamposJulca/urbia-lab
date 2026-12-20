"""Sonda de retardo con ping (ICMP) y su lectura."""

from __future__ import annotations

import os
import re
import signal
import subprocess
from pathlib import Path
from typing import IO

_LINEA = re.compile(r"^\[(?P<epoca>\d+\.\d+)\].*?(?:time|tiempo)=(?P<rtt>\d+(?:[.,]\d+)?) ms")

# ping está traducido (p. ej. "tiempo=" en español); se fuerza la salida en inglés.
_ENTORNO_C = dict(os.environ, LC_ALL="C", LANG="C")


def leer_linea_ping(linea: str) -> tuple[float, float] | None:
    """Devuelve (época en s, RTT en ms) de una línea de ``ping -D``, o None si no es una respuesta."""
    m = _LINEA.match(linea.strip())
    if m is None:
        return None
    return float(m["epoca"]), float(m["rtt"].replace(",", "."))


class Sonda:
    """ping -D en un espacio de red, con la salida a un archivo.

    Se escribe a archivo y no a una tubería: una tubería que no se lee durante minutos
    se llena (64 KiB) y ping se bloquea.
    """

    def __init__(self, netns: str, destino: str, intervalo_s: float, archivo: Path) -> None:
        self.archivo = archivo
        self._f: IO[str] = archivo.open("w")
        self._p = subprocess.Popen(
            ["ip", "netns", "exec", netns, "ping", "-D", "-n", "-i", f"{intervalo_s}", destino],
            stdout=self._f,
            stderr=subprocess.STDOUT,
            text=True,
            env=_ENTORNO_C,
        )

    def detener(self) -> list[tuple[float, float]]:
        self._p.send_signal(signal.SIGINT)  # ping vacía su salida al recibir SIGINT
        try:
            self._p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self._p.kill()
        self._f.close()
        from .registro import devolver_al_usuario

        devolver_al_usuario(self.archivo)
        lineas = self.archivo.read_text().splitlines()
        return [r for r in map(leer_linea_ping, lineas) if r is not None]


def comprobar_sonda(netns: str, destino: str, archivo: Path) -> None:
    """Corre ping un segundo y falla con un mensaje claro si sus líneas no se pueden leer."""
    import time

    s = Sonda(netns, destino, 0.1, archivo)
    time.sleep(1.2)
    leidas = s.detener()
    if not leidas:
        muestra = archivo.read_text().splitlines()[:3]
        raise RuntimeError(f"La sonda no produjo líneas legibles. Primeras líneas de ping: {muestra}")
