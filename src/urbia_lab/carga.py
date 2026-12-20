"""Generador de carga UDP con llegadas de Poisson y tasa en onda cuadrada.

Se ejecuta dentro del espacio de red del emisor:

    ip netns exec urbia_h1 python3 -m urbia_lab.carga --destino 10.99.0.2 \
        --pps0 100 --pps1 175 --periodo 4 --ciclos 150 --carga-util 583

Cada ciclo dura ``periodo``: la primera mitad a ``pps0`` y la segunda a ``pps1``.
Así, una sola corrida contiene muchos escalones de subida (y de bajada) que se
promedian. Las llegadas de Poisson hacen que se forme cola aunque la utilización
sea menor que 1; con tráfico de tasa constante la cola sería casi nula.
Al terminar imprime una línea JSON con el instante real de inicio (época).
"""

from __future__ import annotations

import argparse
import json
import random
import socket
import sys
import time


def tasa_en(t: float, pps0: float, pps1: float, periodo: float) -> float:
    """Tasa programada en el instante t (s desde el inicio)."""
    return pps0 if (t % periodo) < periodo / 2 else pps1


def enviar(
    destino: str,
    puerto: int,
    pps0: float,
    pps1: float,
    periodo: float,
    ciclos: int,
    carga_util: int,
    semilla: int | None,
) -> dict:
    rng = random.Random(semilla)
    datos = b"\x00" * carga_util
    duracion = periodo * ciclos
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    t0_epoca, t0 = time.time(), time.perf_counter()
    proximo = 0.0
    enviados = [0, 0]
    mitad_s = periodo / 2
    subidas_epoca: list[float] = []
    ultima_mitad = 0
    while True:
        # Proceso de Poisson no homogéneo, constante a tramos: la tasa vale en el instante actual.
        proximo += rng.expovariate(tasa_en(proximo, pps0, pps1, periodo))
        if proximo >= duracion:
            break
        espera = t0 + proximo - time.perf_counter()
        if espera > 0:
            time.sleep(espera)
        # Marca cada subida con el reloj de pared de ese momento (el mismo que usa ping -D).
        # Así un ajuste del reloj del sistema durante la corrida no desalinea sonda y carga.
        mitad_actual = int(proximo // mitad_s)
        for k in range(ultima_mitad + 1, mitad_actual + 1):
            if k % 2 == 1:
                atraso = time.perf_counter() - (t0 + k * mitad_s)
                subidas_epoca.append(time.time() - atraso)
        ultima_mitad = mitad_actual
        s.sendto(datos, (destino, puerto))
        enviados[(proximo % periodo) >= periodo / 2] += 1
    s.close()
    mitad = duracion / 2
    return {
        "t_inicio_epoca": t0_epoca,
        "periodo_s": periodo,
        "ciclos": ciclos,
        "pps_real_bajo": enviados[0] / mitad,
        "pps_real_alto": enviados[1] / mitad,
        "subidas_epoca": subidas_epoca,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--destino", required=True)
    ap.add_argument("--puerto", type=int, default=9)
    ap.add_argument("--pps0", type=float, required=True, help="paquetes/s en la primera mitad de cada ciclo")
    ap.add_argument("--pps1", type=float, required=True, help="paquetes/s en la segunda mitad")
    ap.add_argument("--periodo", type=float, required=True, help="s por ciclo")
    ap.add_argument("--ciclos", type=int, required=True)
    ap.add_argument("--carga-util", type=int, default=583, help="bytes de datos UDP por paquete")
    ap.add_argument("--semilla", type=int, default=None)
    a = ap.parse_args(argv)
    if a.periodo <= 0 or a.ciclos < 1:
        ap.error("se necesita periodo > 0 y ciclos >= 1")
    r = enviar(a.destino, a.puerto, a.pps0, a.pps1, a.periodo, a.ciclos, a.carga_util, a.semilla)
    print(json.dumps(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
