"""Escritura de resultados con metadatos, para que cada corrida sea trazable."""

from __future__ import annotations

import csv
import json
import os
import platform
import subprocess
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path


def _version(cmd: list[str]) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=False).stdout
        return out.splitlines()[0].strip() if out else "desconocida"
    except (OSError, subprocess.SubprocessError):
        return "desconocida"


def devolver_al_usuario(*rutas: Path) -> None:
    """Bajo sudo, deja los archivos a nombre de quien lanzó el guion y no de root.

    Así git puede moverlos o borrarlos después sin permisos especiales.
    """
    uid, gid = os.environ.get("SUDO_UID"), os.environ.get("SUDO_GID")
    if os.geteuid() != 0 or uid is None or gid is None:
        return
    for r in rutas:
        if r.exists():
            os.chown(r, int(uid), int(gid))


def ruta_salida(carpeta: Path, prefijo: str) -> Path:
    carpeta.mkdir(parents=True, exist_ok=True)
    devolver_al_usuario(carpeta)
    sello = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    return carpeta / f"{sello}_{prefijo}.csv"


def guardar_metadatos(csv_path: Path, parametros: dict) -> None:
    meta = {
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "kernel": platform.release(),
        "python": platform.python_version(),
        "ovs": _version(["ovs-vsctl", "--version"]),
        "iperf3": _version(["iperf3", "--version"]),
        "parametros": parametros,
    }
    meta_path = csv_path.with_suffix(".json")
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    devolver_al_usuario(meta_path)


class EscritorCSV:
    """Escribe filas y vacía el búfer tras cada una (se ve el avance con wc -l)."""

    def __init__(self, path: Path, columnas: Iterable[str]) -> None:
        self._path = path
        self._f = path.open("w", newline="")
        self._w = csv.DictWriter(self._f, fieldnames=list(columnas))
        self._w.writeheader()

    def fila(self, d: dict) -> None:
        self._w.writerow(d)
        self._f.flush()

    def cerrar(self) -> None:
        self._f.close()
        devolver_al_usuario(self._path)

    def __enter__(self) -> EscritorCSV:
        return self

    def __exit__(self, *exc) -> None:
        self.cerrar()
