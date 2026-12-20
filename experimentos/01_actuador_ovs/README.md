# 01 · Retardo de actuación de un medidor OVS

**Pregunta.** Cuando el regulador ordena cambiar la tasa de un medidor OpenFlow, ¿cuánto tarda en cambiar de verdad el tráfico, comparado con lo que tarda en llegar la confirmación?

**Método.** Banco aislado (`urbia_lab.ovs.Banco`) con un flujo UDP de 50 Mb/s que pasa por un medidor con banda de descarte. La tasa del medidor se alterna entre 20 y 5 Mb/s. Se registran dos tiempos:
- confirmación: cuando termina `ovs-ofctl mod-meter`;
- cambio real: primer par de ventanas (~8 ms) cuya tasa cruza el punto medio entre las tasas medidas antes y después.

**Resultado** (19/12/2026, portátil, OVS 4.0.0, 30 repeticiones por sentido, `datos/2026-12-19_portatil_ovs4.csv`):

| Cambio | Confirmación (mediana) | Cambio real (mediana) | Rango del cambio real |
|---|---|---|---|
| Subir 5 → 20 Mb/s | 8,4 ms | 8,4 ms | 7,8–17,8 ms |
| Bajar 20 → 5 Mb/s | 8,4 ms | 126 ms | 119–129 ms |

Al bajar la tasa, el tráfico sigue pasando unos 118 ms después de la confirmación. Es el mismo patrón que Kuźniar et al. (2018) reportan en conmutadores físicos: la confirmación llega antes que el cambio. La causa se estudia en el mini trabajo 02.

**Efecto en el anteproyecto.** Con 129 ms de retardo de actuador, solo el regulador por ventana asienta a tiempo a ρ = 0,85 (ver `sim/lazo`).

**Notas.** Una primera corrida quedó descartada: iperf3 rechaza `-t` mayor a 86 400 s y no pasó tráfico. El banco ahora comprueba que haya tráfico antes de medir.
