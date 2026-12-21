"""Reguladores integrales del lazo de telemetría, iguales a los de ``sim/lazo/lazo.c``.

Todas las tasas son fracciones de la capacidad del enlace; los retardos, en segundos.

* Por tasa:    x es la tasa;               r = x.
* Por ventana: x son los mensajes en vuelo; r = x / (T0 + d).

En cada muestra del sensor:  x ← x − k·Ts·e·escala,  con recorte (antiwindup), y el error es

* lineal: e = d/d_ref − 1   (el de la simulación; acotado por abajo en −1, sin cota por arriba)
* log:    e = ln(d/d_ref)   (simétrico; cerca de d_ref coincide con el lineal)
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Regulador:
    tipo: str  # "tasa" o "ventana"
    k: float
    d_ref: float
    t0: float = 0.05
    ts: float = 0.1
    req: float = 0.2  # tasa de equilibrio de la telemetría
    r_min: float = 0.001
    r_max: float = 1.0
    d_max: float = 1.6  # buffer, para el tope de la ventana
    error: str = "lineal"  # "lineal" o "log"
    d_min: float = 0.0005  # piso de d para el error logarítmico (s)

    def __post_init__(self) -> None:
        if self.tipo not in ("tasa", "ventana"):
            raise ValueError("tipo debe ser 'tasa' o 'ventana'")
        if self.error not in ("lineal", "log"):
            raise ValueError("error debe ser 'lineal' o 'log'")
        self.x = self.equilibrio()

    def equilibrio(self) -> float:
        return self.req if self.tipo == "tasa" else self.req * (self.t0 + self.d_ref)

    def _escala(self) -> float:
        return self.equilibrio()

    def _limites(self) -> tuple[float, float]:
        if self.tipo == "tasa":
            return self.r_min, self.r_max
        return self.r_min * (self.t0 + self.d_ref), self.r_max * (self.t0 + self.d_max)

    def paso(self, d_medido: float) -> float:
        """Actualiza el estado con una muestra del retardo y devuelve el nuevo x."""
        if self.error == "lineal":
            e = d_medido / self.d_ref - 1
        else:
            e = math.log(max(d_medido, self.d_min) / self.d_ref)
        self.x -= self.k * self.ts * e * self._escala()
        lo, hi = self._limites()
        self.x = min(max(self.x, lo), hi)
        return self.x

    def tasa(self, d_actual: float) -> float:
        """Tasa que se ordena al actuador, como fracción de la capacidad."""
        r = self.x if self.tipo == "tasa" else self.x / (self.t0 + d_actual)
        return min(max(r, self.r_min), self.r_max)

    def perturbar(self, factor: float) -> None:
        """Multiplica el estado (la ráfaga de telemetría de la simulación es factor = 1,5)."""
        self.x *= factor
