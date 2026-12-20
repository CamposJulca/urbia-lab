"""Medición del retardo de actuación de un medidor OpenFlow.

Se distinguen dos tiempos, contados desde que se lanza la orden:

* confirmación: cuando termina ``ovs-ofctl mod-meter``;
* cambio real: cuando la tasa recibida cruza el punto medio entre la tasa
  medida antes y la medida después, en dos ventanas seguidas.

Kuźniar et al. (2018) mostraron que en conmutadores físicos la confirmación
puede llegar antes que el cambio en el plano de datos.
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass

from .banco import Banco, Medidor

Serie = Sequence[tuple[float, float]]  # (segundos desde la orden, kbps)


def instante_cruce(
    serie: Serie, tasa_antes: float, tasa_despues: float, consecutivas: int = 2
) -> float | None:
    """Primer instante en que la serie cruza el punto medio y se queda del otro lado.

    Devuelve None si no cruza. Función pura: se prueba sin banco.
    """
    if consecutivas < 1:
        raise ValueError("consecutivas debe ser >= 1")
    medio = (tasa_antes + tasa_despues) / 2
    baja = tasa_despues < tasa_antes

    def cruzo(kbps: float) -> bool:
        return kbps <= medio if baja else kbps >= medio

    for i in range(len(serie) - consecutivas + 1):
        if all(cruzo(serie[i + j][1]) for j in range(consecutivas)):
            return serie[i][0]
    return None


def media_cola(serie: Serie, desde_s: float) -> float:
    """Tasa media de la serie a partir de un instante (la tasa ya asentada)."""
    cola = [k for t, k in serie if t > desde_s]
    if not cola:
        raise ValueError("La serie no llega a ese instante.")
    return sum(cola) / len(cola)


@dataclass
class Cambio:
    rep: int
    rate_antes_kbps: int
    rate_despues_kbps: int
    burst_kbits: int | None
    medida_antes_kbps: float
    medida_despues_kbps: float
    t_confirmacion_ms: float | None
    t_cambio_real_ms: float | None

    def fila(self) -> dict:
        d = asdict(self)
        for k in ("medida_antes_kbps", "medida_despues_kbps"):
            d[k] = round(d[k])
        for k in ("t_confirmacion_ms", "t_cambio_real_ms"):
            d[k] = "" if d[k] is None else round(d[k], 2)
        d["burst_kbits"] = "" if d["burst_kbits"] is None else d["burst_kbits"]
        return d


def medir_cambio(
    banco: Banco,
    rep: int,
    antes: Medidor,
    despues: Medidor,
    espera_s: float = 1.0,
    duracion_s: float = 2.0,
    ventana_s: float = 0.005,
) -> Cambio:
    """Fija ``antes``, espera a que asiente, ordena ``despues`` y registra la tasa."""
    banco.fijar_medidor(antes)
    time.sleep(espera_s)
    r_antes = banco.tasa_kbps(0.5)

    serie: list[tuple[float, float]] = []
    b_prev = banco.rx_bytes()
    t_prev = t_orden = time.perf_counter()
    proc = banco.orden_medidor(despues)
    t_conf = None
    while time.perf_counter() - t_orden < duracion_s:
        time.sleep(ventana_s)
        b, t = banco.rx_bytes(), time.perf_counter()
        serie.append((t - t_orden, (b - b_prev) * 8 / 1000 / (t - t_prev)))
        b_prev, t_prev = b, t
        if t_conf is None and proc.poll() is not None:
            t_conf = t - t_orden
    proc.wait()

    r_despues = media_cola(serie, desde_s=duracion_s * 0.75)
    t_real = instante_cruce(serie, r_antes, r_despues)
    return Cambio(
        rep,
        antes.rate_kbps,
        despues.rate_kbps,
        despues.burst_kbits,
        r_antes,
        r_despues,
        None if t_conf is None else 1000 * t_conf,
        None if t_real is None else 1000 * t_real,
    )
