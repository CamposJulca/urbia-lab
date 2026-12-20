#!/usr/bin/env python3
"""Ajusta un primer orden a la respuesta media al escalón de subida.

    d(t) = d0 + K·(1 − exp(−t/τ)),   0 ≤ t ≤ ventana

d0 es la media de los 2 s previos a la subida. Cada ciclo de la onda cuadrada es
una repetición; se descarta el primero (transitorio). El IC95 de τ sale de
remuestrear ciclos completos (bootstrap por ciclo). Acepta varias corridas y las
combina como un solo conjunto de ciclos.

Uso:
    python3 experimentos/03_tau_planta/analizar.py A.csv [B.csv ...] [--ventana 2] [--figura f.png]
Requiere: pip install ".[analisis]"
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

BIN_S = 0.05


def cargar(rutas: list[str]) -> pd.DataFrame:
    partes = []
    for i, r in enumerate(rutas):
        df = pd.read_csv(r)
        df = df[df.ciclo > 0].copy()
        df["ciclo"] = df.ciclo + 100_000 * i  # ciclos distintos entre corridas
        partes.append(df)
    return pd.concat(partes, ignore_index=True)


def respuesta_media(df: pd.DataFrame) -> pd.DataFrame:
    b = (df.t_desde_subida_s // BIN_S) * BIN_S + BIN_S / 2
    return df.assign(bin=b).groupby("bin").rtt_ms.mean().reset_index()


def ajustar(media: pd.DataFrame, ventana_s: float) -> tuple[float, float, float]:
    """Devuelve (d0 en ms, K en ms, τ en s)."""
    t, y = media["bin"].to_numpy(), media["rtt_ms"].to_numpy()
    d0 = y[(t < 0) & (t >= -2)].mean()
    m = (t >= 0) & (t <= ventana_s)

    def f(tt, k, tau):
        return d0 + k * (1 - np.exp(-tt / tau))

    (k, tau), _ = curve_fit(
        f, t[m], y[m], p0=[y[m][-5:].mean() - d0, 0.2], bounds=([0, 1e-3], [np.inf, 20]), maxfev=20000
    )
    return d0, k, tau


def resumen(df: pd.DataFrame, ventana_s: float = 2.0, n_boot: int = 300, semilla: int = 0) -> dict:
    d0, k, tau = ajustar(respuesta_media(df), ventana_s)
    rng = np.random.default_rng(semilla)
    grupos = {c: g for c, g in df.groupby("ciclo")}
    ciclos = np.array(list(grupos))
    taus = [
        ajustar(respuesta_media(pd.concat([grupos[c] for c in rng.choice(ciclos, len(ciclos))])), ventana_s)[
            2
        ]
        for _ in range(n_boot)
    ]
    lo, hi = np.percentile(taus, [2.5, 97.5])
    return {"ciclos": len(ciclos), "d0_ms": d0, "K_ms": k, "tau_s": tau, "tau_ic95": (lo, hi)}


def figura(df: pd.DataFrame, r: dict, ventana_s: float, ruta: Path) -> None:
    import matplotlib.pyplot as plt

    m = respuesta_media(df)
    fig, ax = plt.subplots(figsize=(4, 2.8))
    ax.plot(m["bin"], m.rtt_ms, ".", ms=3, color="#1f5fa8", label="media por bin de 50 ms")
    t = np.linspace(0, ventana_s, 200)
    ax.plot(
        t,
        r["d0_ms"] + r["K_ms"] * (1 - np.exp(-t / r["tau_s"])),
        "-",
        color="#c2620a",
        label=f"primer orden, τ = {r['tau_s']:.2f} s",
    )
    ax.axvline(0, color="#999999", lw=0.8)
    ax.set_xlabel("Tiempo desde la subida de carga (s)")
    ax.set_ylabel("Retardo de la sonda (ms)")
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(ruta, dpi=200)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", nargs="+")
    ap.add_argument("--ventana", type=float, default=2.0, help="s tras la subida que entran al ajuste")
    ap.add_argument("--figura", type=Path, default=None)
    a = ap.parse_args()
    df = cargar(a.csv)
    r = resumen(df, a.ventana)
    print(
        f"ciclos {r['ciclos']}  d0 {r['d0_ms']:.2f} ms  K {r['K_ms']:.2f} ms  "
        f"τ {r['tau_s']:.3f} s  IC95 [{r['tau_ic95'][0]:.3f}, {r['tau_ic95'][1]:.3f}] s"
    )
    if a.figura:
        figura(df, r, a.ventana, a.figura)
        print(f"Figura: {a.figura}")


if __name__ == "__main__":
    main()
