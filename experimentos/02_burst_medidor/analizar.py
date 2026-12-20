#!/usr/bin/env python3
"""Compara el desfase medido al bajar la tasa con la predicción del cubo lleno.

Uso: python3 experimentos/02_burst_medidor/analizar.py datos/<archivo>.csv
Requiere: pip install pandas matplotlib
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

OFRECIDA_KBPS = 50000


def resumen(df: pd.DataFrame) -> pd.DataFrame:
    baja = df[df.rate_despues_kbps < df.rate_antes_kbps].copy()
    baja["desfase_ms"] = baja.t_cambio_real_ms - baja.t_confirmacion_ms
    baja["burst"] = baja.burst_kbits.fillna(-1).astype(int)
    r = baja.groupby("burst").desfase_ms.agg(["count", "median", "min", "max"])
    r["prediccion_ms"] = [1000 * b / (OFRECIDA_KBPS - 5000) if b > 0 else float("nan") for b in r.index]
    return r


def main(path: str) -> None:
    df = pd.read_csv(path)
    r = resumen(df)
    print(r.round(1).to_string())
    fig, ax = plt.subplots(figsize=(4, 3))
    con = r[r.index > 0]
    ax.plot(con.index, con["median"], "o", label="medido (mediana)")
    ax.plot(con.index, con.prediccion_ms, "-", label="cubo lleno")
    ax.set_xlabel("burst_size (kbit)")
    ax.set_ylabel("desfase al bajar (ms)")
    ax.legend(frameon=False)
    fig.tight_layout()
    out = Path(path).with_suffix(".png")
    fig.savefig(out, dpi=200)
    print(f"Figura: {out}")


if __name__ == "__main__":
    main(sys.argv[1])
