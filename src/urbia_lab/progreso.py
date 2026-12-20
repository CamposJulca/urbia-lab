"""Barra de progreso mínima para la terminal (sin dependencias)."""

from __future__ import annotations

import sys
import time


class Barra:
    def __init__(self, total: int, ancho: int = 40) -> None:
        self.total, self.ancho, self.n = total, ancho, 0
        self.t0 = time.monotonic()

    def avanzar(self, texto: str = "") -> None:
        self.n += 1
        frac = self.n / self.total
        llenas = int(frac * self.ancho)
        trans = time.monotonic() - self.t0
        resta = trans / self.n * (self.total - self.n)
        sys.stderr.write(
            f"\r[{'#' * llenas}{'.' * (self.ancho - llenas)}] "
            f"{self.n}/{self.total}  quedan ~{resta:4.0f} s  {texto:<30}"
        )
        sys.stderr.flush()
        if self.n >= self.total:
            sys.stderr.write("\n")
