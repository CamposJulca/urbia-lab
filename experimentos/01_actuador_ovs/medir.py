#!/usr/bin/env python3
"""Mini trabajo 01: retardo de actuación de un medidor OVS al subir y bajar la tasa.

Uso (desde la raíz del repositorio):
    sudo python3 experimentos/01_actuador_ovs/medir.py --repeticiones 30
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


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repeticiones", type=int, default=30)
    ap.add_argument("--tasa-udp", default="50M", help="tasa ofrecida por iperf3")
    a = ap.parse_args()

    salida = ruta_salida(AQUI / "datos", "actuador")
    guardar_metadatos(salida, vars(a) | {"alta_kbps": ALTA, "baja_kbps": BAJA})
    barra = Barra(2 * a.repeticiones)
    with (
        Banco(Medidor(ALTA), tasa_udp=a.tasa_udp) as b,
        EscritorCSV(salida, Cambio.__dataclass_fields__) as w,
    ):
        for r in range(a.repeticiones):
            for antes, despues in ((ALTA, BAJA), (BAJA, ALTA)):
                c = medir_cambio(b, r, Medidor(antes), Medidor(despues))
                w.fila(c.fila())
                barra.avanzar(f"{antes}->{despues}: {c.t_cambio_real_ms or '-'} ms")
    print(f"Listo: {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
