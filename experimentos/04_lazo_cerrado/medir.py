#!/usr/bin/env python3
"""Mini trabajo 04: el lazo cerrado de telemetría sobre el banco OVS real.

Montaje: cuello tbf a 1 Mb/s (5 ms de servicio por paquete de 625 B), fondo de Poisson a ρ = 0,65,
telemetría regulada (equilibrio 0,2 → ρ total 0,85) recortada por el medidor de OVS, acuses por un
camino de retorno con 50 ms fijos (T0). El sensor es el RTT de la propia telemetría.

Para cada regulador (tasa, ventana) se prueban dos ganancias: la mitad de la crítica que predice la
simulación con los parámetros medidos (estable) y 1,5 veces la crítica (inestable). Cada 20 s el
estado del regulador se multiplica por 1,5 (ráfaga de telemetría).

Uso (desde la raíz del repositorio):
    sudo python3 experimentos/04_lazo_cerrado/medir.py          # ~9 min
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SRC = AQUI.parents[1] / "src"
sys.path.insert(0, str(SRC))

from urbia_lab.ovs.banco import IP2, NS1, NS2, PUENTE, Banco, Medidor
from urbia_lab.registro import EscritorCSV, guardar_metadatos, ruta_salida

CAPACIDAD_KBIT = 1000
SERVICIO_S = 0.005
RHO_FONDO = 0.65
PUERTO = 5000
T0_MS = 50
D_REF_S = 0.012
# Ganancias críticas a ρ = 0,85 de sim/lazo con los parámetros medidos:
#   ./lazo -s 0.0025 -b 1.6 -t 0.28 -a OVS_banco04=0.03   (τ del mini trabajo 03, actuador del 02)
K_CRITICA = {"tasa": 9.78, "ventana": 13.46}
CONFIGURACIONES = [("tasa", 0.5), ("ventana", 0.5), ("tasa", 1.5), ("ventana", 1.5)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--duracion", type=float, default=120, help="s por configuración")
    a = ap.parse_args()

    salida = ruta_salida(AQUI / "datos", "lazo")
    guardar_metadatos(
        salida,
        vars(a)
        | {
            "capacidad_kbit": CAPACIDAD_KBIT,
            "rho_fondo": RHO_FONDO,
            "t0_ms": T0_MS,
            "d_ref_s": D_REF_S,
            "k_critica": K_CRITICA,
            "configuraciones": CONFIGURACIONES,
        },
    )
    env = dict(os.environ, PYTHONPATH=str(SRC))
    total = len(CONFIGURACIONES) * a.duracion + 10
    procesos: list[subprocess.Popen] = []
    columnas = ["regulador", "k_relativa", "k", "t_s", "acuses", "d_ms", "x", "r_ordenada", "perturbacion"]
    with (
        Banco(Medidor(int(0.2 * CAPACIDAD_KBIT), 20), iperf=False, puerto_medido=PUERTO) as b,
        EscritorCSV(salida, columnas) as w,
    ):
        try:
            b.limitar_enlace(CAPACIDAD_KBIT)
            b.retardar_retorno(T0_MS)
            procesos.append(
                subprocess.Popen(
                    [
                        "ip",
                        "netns",
                        "exec",
                        NS2,
                        sys.executable,
                        "-m",
                        "urbia_lab.telemetria",
                        "eco",
                        "--puerto",
                        str(PUERTO),
                    ],
                    env=env,
                )
            )
            pps_fondo = RHO_FONDO / SERVICIO_S
            procesos.append(
                subprocess.Popen(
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
                        "--puerto",
                        "9",
                        "--pps0",
                        str(pps_fondo),
                        "--pps1",
                        str(pps_fondo),
                        "--periodo",
                        str(2 * total),
                        "--ciclos",
                        "1",
                    ],
                    env=env,
                    stdout=subprocess.DEVNULL,
                )
            )
            time.sleep(5)
            for i, (tipo, rel) in enumerate(CONFIGURACIONES, 1):
                k = rel * K_CRITICA[tipo]
                print(
                    f"[{i}/{len(CONFIGURACIONES)}] regulador por {tipo}, k = {k:.2f} "
                    f"({rel} × crítica), {a.duracion:.0f} s...",
                    file=sys.stderr,
                )
                r = subprocess.run(
                    [
                        "ip",
                        "netns",
                        "exec",
                        NS1,
                        sys.executable,
                        "-m",
                        "urbia_lab.telemetria",
                        "emisor",
                        "--destino",
                        IP2,
                        "--puerto",
                        str(PUERTO),
                        "--puente",
                        PUENTE,
                        "--regulador",
                        tipo,
                        "--k",
                        str(k),
                        "--d-ref",
                        str(D_REF_S),
                        "--t0",
                        str(T0_MS / 1000),
                        "--capacidad-kbit",
                        str(CAPACIDAD_KBIT),
                        "--duracion",
                        str(a.duracion),
                    ],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                for fila in csv.DictReader(io.StringIO(r.stdout)):
                    w.fila({"regulador": tipo, "k_relativa": rel, "k": round(k, 3), **fila})
                time.sleep(3)  # deja vaciar la cola entre configuraciones
        finally:
            for p in procesos:
                p.terminate()
            for p in procesos:
                try:
                    p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    p.kill()
    print(f"Listo: {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
