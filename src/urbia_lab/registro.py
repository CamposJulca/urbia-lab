"""Escritura de resultados con metadatos, para que cada corrida sea trazable."""

from __future__ import annotations

import csv
import json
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


def ruta_salida(carpeta: Path, prefijo: str) -> Path:
    carpeta.mkdir(parents=True, exist_ok=True)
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
    csv_path.with_suffix(".json").write_text(json.dumps(meta, indent=2, ensure_ascii=False))


class EscritorCSV:
    """Escribe filas y vacía el búfer tras cada una (se ve el avance con wc -l)."""

    def __init__(self, path: Path, columnas: Iterable[str]) -> None:
        self._f = path.open("w", newline="")
        self._w = csv.DictWriter(self._f, fieldnames=list(columnas))
        self._w.writeheader()

    def fila(self, d: dict) -> None:
        self._w.writerow(d)
        self._f.flush()

    def cerrar(self) -> None:
        self._f.close()

    def __enter__(self) -> EscritorCSV:
        return self

    def __exit__(self, *exc) -> None:
        self.cerrar()
