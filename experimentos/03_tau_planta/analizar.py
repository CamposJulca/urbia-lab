#!/usr/bin/env python3
"""Ajusta un primer orden a la respuesta media al escalón de subida.

    d(t) = d0 + K·(1 − exp(−t/τ)),   t ≥ 0,   d0 = media antes de la subida

Cada ciclo de la onda cuadrada es una repetición; el intervalo de τ sale de
remuestrear ciclos completos (bootstrap por ciclo). Se descarta el primer ciclo.

Uso: python3 experimentos/03_tau_planta/analizar.py experimentos/03_tau_planta/datos/<archivo>.csv
Requiere: pip install ".[analisis]"
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

BIN_S = 0.05


def respuesta_media(df: pd.DataFrame) -> pd.DataFrame:
    b = (df.t_desde_subida_s // BIN_S) * BIN_S + BIN_S / 2
    return df.assign(bin=b).groupby("bin").rtt_ms.mean().reset_index()


def ajustar(media: pd.DataFrame) -> tuple[float, float, float]:
    """Devuelve (d0, K, τ) en ms, ms y s."""
    t, y = media["bin"].to_numpy(), media["rtt_ms"].to_numpy()
    d0 = y[t < 0].mean()
    m = t >= 0
    cola = y[m][-max(5, m.sum() // 5) :].mean()

    def f(tt, k, tau):
        return d0 + k * (1 - np.exp(-tt / tau))

    (k, tau), _ = curve_fit(
        f, t[m], y[m], p0=[cola - d0, 0.2], bounds=([0, 1e-3], [np.inf, 20]), maxfev=20000
    )
    return d0, k, tau


def resumen(df: pd.DataFrame, n_boot: int = 300, semilla: int = 0) -> dict:
    df = df[df.ciclo > 0]
    d0, k, tau = ajustar(respuesta_media(df))
    rng = np.random.default_rng(semilla)
    grupos = {c: g for c, g in df.groupby("ciclo")}
    ciclos = np.array(list(grupos))
    taus = [
        ajustar(respuesta_media(pd.concat([grupos[c] for c in rng.choice(ciclos, len(ciclos))])))[2]
        for _ in range(n_boot)
    ]
    lo, hi = np.percentile(taus, [2.5, 97.5])
    return {"ciclos": len(ciclos), "d0_ms": d0, "K_ms": k, "tau_s": tau, "tau_ic95": (lo, hi)}


if __name__ == "__main__":
    r = resumen(pd.read_csv(sys.argv[1]))
    print(
        f"ciclos {r['ciclos']}  d0 {r['d0_ms']:.2f} ms  K {r['K_ms']:.2f} ms  "
        f"τ {r['tau_s']:.3f} s  IC95 [{r['tau_ic95'][0]:.3f}, {r['tau_ic95'][1]:.3f}] s"
    )
