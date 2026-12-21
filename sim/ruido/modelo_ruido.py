#!/usr/bin/env python3
"""Lazo de fluido de sim/lazo con un sensor ruidoso, para explicar el mini trabajo 04 y predecir el 05.

Cada muestra del sensor es la media (o la mediana) de ``nack`` acuses, cada uno con ruido lognormal
multiplicativo de media 1 y desviación ``sigma`` en escala log. Con sigma = 1,75 por acuse, la media
de 5 acuses tiene una dispersión log ≈ 1,0, del orden de la medida en el banco (≈ 1,2).

Uso: python3 sim/ruido/modelo_ruido.py
"""

from __future__ import annotations

import numpy as np


def simular(
    reg: str,
    k: float,
    sigma: float,
    alpha: float = 1.0,
    error: str = "lineal",
    sensor: str = "media",
    nack: int = 5,
    duracion: float = 120,
    semilla: int = 0,
    tau: float = 0.28,
    da: float = 0.03,
    t0: float = 0.05,
    ts: float = 0.1,
    s: float = 0.0025,
    rho0: float = 0.85,
    req: float = 0.2,
    dt: float = 0.001,
) -> tuple[float, float]:
    """Devuelve (media del retardo verdadero / d_ref, fracción del tiempo con la tasa en su mínimo)."""
    rng = np.random.default_rng(semilla)

    def dstat(r: float) -> float:
        r = min(r, 0.99)
        return s * r / (1 - r)

    dref = dstat(rho0)
    rbg, weq = rho0 - req, req * (t0 + dref)
    x = req if reg == "tasa" else weq
    lo, hi = (0.001, 1.0) if reg == "tasa" else (0.001 * (t0 + dref), 1.0 * (t0 + 1.6))
    u, d, f = x, dref, dref
    ordenes: list[tuple[float, float]] = []
    muestras: list[tuple[float, float]] = []
    por_muestra = int(ts / dt)
    traza = []
    for i in range(int(duracion / dt)):
        t = i * dt
        while ordenes and ordenes[0][0] <= t:
            u = ordenes.pop(0)[1]
        r = u if reg == "tasa" else u / (t0 + d)
        r = min(max(r, 0.001), 1.0)
        rho = rbg + r
        d += dt * ((dstat(rho) - d) / tau + max(rho - 1, 0))
        d = min(max(d, 0.0), 1.6)
        if i % por_muestra == 0:
            muestras.append((t + d + t0 / 2, d))
        while muestras and muestras[0][0] <= t:
            _, dv = muestras.pop(0)
            obs = dv * np.exp(sigma * rng.standard_normal(nack) - sigma**2 / 2)
            m = np.median(obs) if sensor == "mediana" else obs.mean()
            f = alpha * m + (1 - alpha) * f
            e = f / dref - 1 if error == "lineal" else np.log(max(f, 0.0005) / dref)
            x += -k * ts * e * (req if reg == "tasa" else weq)
            x = min(max(x, lo), hi)
            ordenes.append((t + da, x))
            traza.append((dv, r))
    o = np.array(traza[len(traza) // 5 :])
    return float(o[:, 0].mean() / dref), float((o[:, 1] <= 0.0011).mean())


if __name__ == "__main__":
    print("regulador  k   media+lineal (d/dref, r en mínimo)   filtro 0,3   media+log")
    for reg in ("tasa", "ventana"):
        for k in (1, 2, 4, 8):
            a = simular(reg, k, 1.75, semilla=7)
            b = simular(reg, k, 1.75, alpha=0.3, semilla=7)
            c = simular(reg, k, 1.75, error="log", semilla=7)
            print(
                f"{reg:8s} {k:3d}   {a[0]:.2f}, {a[1]:.2f}                       "
                f"{b[0]:.2f}, {b[1]:.2f}   {c[0]:.2f}, {c[1]:.2f}"
            )
