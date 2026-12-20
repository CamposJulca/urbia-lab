"""Sonda de retardo con ping (ICMP) y su lectura."""

from __future__ import annotations

import re
import subprocess

_LINEA = re.compile(r"^\[(?P<epoca>\d+\.\d+)\].*?time=(?P<rtt>[\d.]+) ms")


def leer_linea_ping(linea: str) -> tuple[float, float] | None:
    """Devuelve (época en s, RTT en ms) de una línea de ``ping -D``, o None si no es una respuesta."""
    m = _LINEA.match(linea.strip())
    if m is None:
        return None
    return float(m["epoca"]), float(m["rtt"])


def lanzar_ping(netns: str, destino: str, intervalo_s: float, duracion_s: float) -> subprocess.Popen:
    """Lanza ping con marcas de tiempo de época dentro de un espacio de red (requiere root)."""
    return subprocess.Popen(
        [
            "ip",
            "netns",
            "exec",
            netns,
            "ping",
            "-D",
            "-n",
            "-i",
            f"{intervalo_s}",
            "-w",
            f"{duracion_s:.0f}",
            destino,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
