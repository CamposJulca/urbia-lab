#!/usr/bin/env python3
"""Mini trabajo 03: constante de tiempo τ de la planta de transporte.

Cuello de botella: tbf a 1 Mb/s con cola FIFO en la salida hacia h2. Carga: llegadas
de Poisson de paquetes de 625 B en la capa de enlace (5 ms de servicio), así que la
utilización ρ equivale a ρ·200 paquetes/s. La tasa alterna entre ρ0 y ρ1 en onda
cuadrada; cada subida es un escalón y se promedian todos. Una sonda ping cada 50 ms
mide el retardo.

Uso (desde la raíz del repositorio):
    sudo python3 experimentos/03_tau_planta/medir.py            # ~10 min
"""

from __future__ import annotations

import argparse
import bisect
import json
import os
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SRC = AQUI.parents[1] / "src"
sys.path.insert(0, str(SRC))

from urbia_lab.ovs.banco import IP2, NS1, Banco
from urbia_lab.registro import EscritorCSV, guardar_metadatos, ruta_salida
from urbia_lab.sonda import Sonda, comprobar_sonda

CAPACIDAD_KBIT = 1000
CARGA_UTIL = 583  # + 8 UDP + 20 IP + 14 Ethernet = 625 B = 5000 bit = 5 ms a 1 Mb/s
SERVICIO_S = 0.005
BYTES_CARGA = 625
BYTES_SONDA = 98  # eco ICMP de 56 B de datos + 8 ICMP + 20 IP + 14 Ethernet


def medir(rho0: float, rho1: float, periodo: float, ciclos: int, intervalo: float, w, crudo: Path) -> dict:
    duracion = periodo * ciclos
    comprobar_sonda(NS1, IP2, crudo)
    sonda = Sonda(NS1, IP2, intervalo, crudo)
    time.sleep(0.5)
    env = dict(os.environ, PYTHONPATH=str(SRC))
    print(
        f"Midiendo {duracion / 60:.1f} min (ρ {rho0} ↔ {rho1}, {ciclos} ciclos de {periodo} s)...",
        file=sys.stderr,
    )
    carga = subprocess.Popen(
        [
            "ip",
            "netns",
            "exec",
            NS1,
            sys.executable,
            "-m",
            "urbia_lab.carga",
            "--destino",
            IP2,
            "--pps0",
            str(rho0 / SERVICIO_S),
            "--pps1",
            str(rho1 / SERVICIO_S),
            "--periodo",
            str(periodo),
            "--ciclos",
            str(ciclos),
            "--carga-util",
            str(CARGA_UTIL),
            "--semilla",
            "2026",
        ],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    t_ini = time.monotonic()
    while carga.poll() is None:
        frac = min((time.monotonic() - t_ini) / duracion, 1.0)
        llenas = int(40 * frac)
        sys.stderr.write(
            f"\r[{'#' * llenas}{'.' * (40 - llenas)}] {100 * frac:5.1f} %  "
            f"quedan ~{max(duracion - (time.monotonic() - t_ini), 0):4.0f} s "
        )
        sys.stderr.flush()
        time.sleep(1.0)
    sys.stderr.write("\n")
    out, err = carga.communicate()
    if carga.returncode != 0:
        raise RuntimeError(f"El generador de carga falló: {err.strip()}")
    info = json.loads(out.strip().splitlines()[-1])
    lecturas = sonda.detener()

    mitad = periodo / 2
    subidas = info.pop("subidas_epoca")
    n = 0
    for epoca, rtt in lecturas:
        # Ciclo = la subida más cercana; t relativo a ella, dentro de [-mitad, mitad).
        c = bisect.bisect_left(subidas, epoca - mitad)
        if c >= len(subidas):
            continue
        t_rel = epoca - subidas[c]
        if not -mitad <= t_rel < mitad:
            continue
        w.fila({"ciclo": c, "t_desde_subida_s": round(t_rel, 4), "rtt_ms": rtt})
        n += 1
    info["subidas_marcadas"] = len(subidas)
    # La sonda también ocupa el enlace: cada eco ICMP son 98 B en la capa de enlace.
    sonda_kbit = n / (periodo * ciclos) * BYTES_SONDA * 8 / 1000
    carga_kbit = [p * BYTES_CARGA * 8 / 1000 for p in (info["pps_real_bajo"], info["pps_real_alto"])]
    return info | {
        "sondas": n,
        "sondas_por_s": n / (periodo * ciclos),
        "rho_efectivo_bajo": (carga_kbit[0] + sonda_kbit) / CAPACIDAD_KBIT,
        "rho_efectivo_alto": (carga_kbit[1] + sonda_kbit) / CAPACIDAD_KBIT,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rho0", type=float, default=0.5)
    ap.add_argument("--rho1", type=float, default=0.875)
    ap.add_argument("--periodo", type=float, default=8.0, help="s por ciclo; cada mitad debe durar > 5τ")
    ap.add_argument("--ciclos", type=int, default=75)
    ap.add_argument(
        "--sonda-intervalo",
        type=float,
        default=0.05,
        help="s entre sondas; cada sonda carga el enlace (a 0,01 s, unos 4 puntos de ρ)",
    )
    a = ap.parse_args()

    salida = ruta_salida(AQUI / "datos", f"tau_rho{a.rho1}")
    params = vars(a) | {
        "capacidad_kbit": CAPACIDAD_KBIT,
        "carga_util_bytes": CARGA_UTIL,
        "servicio_s": SERVICIO_S,
    }
    with (
        Banco(medidor_inicial=None, iperf=False) as b,
        EscritorCSV(salida, ["ciclo", "t_desde_subida_s", "rtt_ms"]) as w,
    ):
        b.limitar_enlace(CAPACIDAD_KBIT)
        info = medir(
            a.rho0, a.rho1, a.periodo, a.ciclos, a.sonda_intervalo, w, salida.with_suffix(".ping.txt")
        )
    guardar_metadatos(salida, params | {"corrida": info})
    if info["sondas"] == 0:
        raise RuntimeError("No se registró ninguna sonda: revisa el archivo .ping.txt")
    print(
        f"Listo: {salida}  ({info['sondas']} sondas; ρ efectivo {info['rho_efectivo_bajo']:.3f} / "
        f"{info['rho_efectivo_alto']:.3f}, sonda incluida)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
