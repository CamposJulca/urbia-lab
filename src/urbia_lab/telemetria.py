"""Telemetría regulada en lazo cerrado sobre el banco OVS.

Dos procesos, cada uno en su espacio de red:

* ``eco``    (h2): devuelve a su origen los 16 primeros bytes de cada mensaje (número y marca de envío).
* ``emisor`` (h1): envía mensajes de 625 B con llegadas de Poisson a una tasa ofrecida alta; el medidor 1
  de OVS los recorta a la tasa que ordena el regulador. Los acuses dan el RTT de cada mensaje: el sensor
  observa a través del mismo transporte que el regulador modifica. Cada Ts calcula
  d = media (o mediana) del RTT de la ventana − T0, da un paso del regulador y ordena la nueva tasa al medidor
  con ``ovs-ofctl mod-meter`` (el actuador real).

Cada ``perturbar_cada`` s multiplica el estado del regulador por ``factor`` (ráfaga de telemetría).
Escribe una fila por paso de control en un CSV.
"""

from __future__ import annotations

import argparse
import csv
import random
import socket
import statistics
import struct
import subprocess
import sys
import threading
import time

from .regulador import Regulador

CAB = struct.Struct("!Qd")  # número de mensaje, marca de envío (perf_counter del emisor)


def eco(puerto: int) -> None:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("0.0.0.0", puerto))
    while True:
        datos, origen = s.recvfrom(2048)
        s.sendto(datos[: CAB.size], origen)


def _orden_medidor(puente: str, kbit: int, burst_kbit: int) -> None:
    spec = f"meter=1,kbps,burst,band=type=drop,rate={kbit},burst_size={burst_kbit}"
    subprocess.Popen(
        ["ovs-ofctl", "-O", "OpenFlow13", "mod-meter", puente, spec],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def emisor(a: argparse.Namespace) -> None:
    reg = Regulador(a.regulador, a.k, a.d_ref, t0=a.t0, ts=a.ts, req=a.req, error=a.error)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(0.05)
    relleno = b"\x00" * (a.carga_util - CAB.size)
    rtts: list[float] = []
    cerrojo = threading.Lock()
    fin = time.perf_counter() + a.duracion

    def enviar() -> None:
        rng = random.Random(a.semilla)
        n, proximo, t0 = 0, 0.0, time.perf_counter()
        while time.perf_counter() < fin:
            proximo += rng.expovariate(a.pps_ofrecidos)
            espera = t0 + proximo - time.perf_counter()
            if espera > 0:
                time.sleep(espera)
            s.sendto(CAB.pack(n, time.perf_counter()) + relleno, (a.destino, a.puerto))
            n += 1

    def recibir() -> None:
        while time.perf_counter() < fin + 1:
            try:
                datos, _ = s.recvfrom(64)
            except TimeoutError:
                continue
            _, marca = CAB.unpack(datos[: CAB.size])
            with cerrojo:
                rtts.append(time.perf_counter() - marca)

    hilos = [threading.Thread(target=enviar, daemon=True), threading.Thread(target=recibir, daemon=True)]
    for h in hilos:
        h.start()

    w = csv.writer(sys.stdout)
    w.writerow(["t_s", "acuses", "d_ms", "x", "r_ordenada", "perturbacion"])
    t_ini = time.perf_counter()
    proximo_paso = t_ini + a.ts
    proxima_perturbacion = t_ini + a.perturbar_cada
    d = a.d_ref
    filtrado = a.d_ref
    while time.perf_counter() < fin:
        time.sleep(max(proximo_paso - time.perf_counter(), 0))
        proximo_paso += a.ts
        with cerrojo:
            muestra, rtts[:] = list(rtts), []
        perturbado = 0
        if muestra:
            valor = statistics.median(muestra) if a.sensor == "mediana" else statistics.fmean(muestra)
            d = max(valor - a.t0, 0.0)
            filtrado = a.ewma * d + (1 - a.ewma) * filtrado  # ewma = 1: sin filtro
            reg.paso(filtrado)
        if time.perf_counter() >= proxima_perturbacion:
            reg.perturbar(a.factor)
            proxima_perturbacion += a.perturbar_cada
            perturbado = 1
        r = reg.tasa(d)
        _orden_medidor(a.puente, max(int(r * a.capacidad_kbit), 1), a.burst_kbit)
        w.writerow(
            [
                round(time.perf_counter() - t_ini, 3),
                len(muestra),
                round(1000 * d, 3),
                round(reg.x, 5),
                round(r, 4),
                perturbado,
            ]
        )
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="modo", required=True)
    e = sub.add_parser("eco")
    e.add_argument("--puerto", type=int, default=5000)
    m = sub.add_parser("emisor")
    m.add_argument("--destino", required=True)
    m.add_argument("--puerto", type=int, default=5000)
    m.add_argument("--puente", default="br-prueba")
    m.add_argument("--regulador", choices=["tasa", "ventana"], required=True)
    m.add_argument("--k", type=float, required=True)
    m.add_argument("--d-ref", type=float, required=True, help="s")
    m.add_argument("--t0", type=float, default=0.05, help="RTT base en s")
    m.add_argument("--ts", type=float, default=0.1)
    m.add_argument("--req", type=float, default=0.2)
    m.add_argument("--capacidad-kbit", type=int, default=1000)
    m.add_argument("--burst-kbit", type=int, default=20)
    m.add_argument("--pps-ofrecidos", type=float, default=100)
    m.add_argument("--carga-util", type=int, default=583)
    m.add_argument("--duracion", type=float, default=120)
    m.add_argument("--perturbar-cada", type=float, default=20)
    m.add_argument("--factor", type=float, default=1.5)
    m.add_argument("--semilla", type=int, default=2026)
    m.add_argument(
        "--sensor",
        choices=["media", "mediana"],
        default="media",
        help="cómo se resume el RTT de los acuses de cada Ts",
    )
    m.add_argument("--error", choices=["lineal", "log"], default="lineal")
    m.add_argument(
        "--ewma", type=float, default=1.0, help="peso de la muestra nueva en el filtro (1 = sin filtro)"
    )
    a = ap.parse_args(argv)
    if a.modo == "eco":
        eco(a.puerto)
    else:
        emisor(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
