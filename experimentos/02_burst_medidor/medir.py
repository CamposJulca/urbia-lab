#!/usr/bin/env python3
"""Mini trabajo 02: ¿el desfase al bajar la tasa lo fija el tamaño de ráfaga del medidor?

Hipótesis: al modificarse, el medidor arranca con el cubo lleno (burst_size).
Al bajar la tasa, ese cubo deja pasar el exceso hasta vaciarse, así que
    desfase ≈ burst_kbits / (tasa_ofrecida_kbps − tasa_nueva_kbps).
Con 50 Mb/s ofrecidos y 5 Mb/s nuevos: 1000 kbit → 22 ms, 5000 kbit → 111 ms.

Uso (desde la raíz del repositorio):
    sudo python3 experimentos/02_burst_medidor/medir.py --repeticiones 10
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "src"))

from urbia_lab.ovs import Banco, Cambio, Medidor, medir_cambio
from urbia_lab.progreso import Barra
from urbia_lab.registro import EscritorCSV, guardar_metadatos, ruta_salida

ALTA, BAJA = 20000, 5000  # kbps
RAFAGAS = [None, 500, 1000, 2500, 5000, 10000]  # kbits; None = valor por defecto de OVS


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repeticiones", type=int, default=10)
    ap.add_argument("--tasa-udp", default="50M", help="tasa ofrecida por iperf3")
    ap.add_argument(
        "--rafagas",
        default=",".join("def" if b is None else str(b) for b in RAFAGAS),
        help="lista de burst_size en kbit separados por coma; 'def' = valor por defecto de OVS",
    )
    a = ap.parse_args()
    rafagas = [None if x.strip() == "def" else int(x) for x in a.rafagas.split(",")]

    salida = ruta_salida(AQUI / "datos", "burst")
    guardar_metadatos(salida, vars(a) | {"alta_kbps": ALTA, "baja_kbps": BAJA, "rafagas_kbits": rafagas})
    barra = Barra(2 * a.repeticiones * len(rafagas))
    with EscritorCSV(salida, Cambio.__dataclass_fields__) as w:
        for burst in rafagas:
            # Un banco por ráfaga: OVS puede rechazar cambiar las banderas de un medidor existente.
            with Banco(Medidor(ALTA, burst), tasa_udp=a.tasa_udp) as b:
                for r in range(a.repeticiones):
                    for antes, despues in ((ALTA, BAJA), (BAJA, ALTA)):
                        c = medir_cambio(b, r, Medidor(antes, burst), Medidor(despues, burst))
                        w.fila(c.fila())
                        barra.avanzar(f"burst {burst or 'def'} {antes}->{despues}")
    print(f"Listo: {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
