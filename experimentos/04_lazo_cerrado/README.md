# 04 · El lazo cerrado de telemetría sobre el banco OVS real

**Pregunta.** ¿El lazo regulador + transporte + sensor se comporta en el banco como predice la simulación
(`sim/lazo`), con el actuador (02) y la τ (03) medidos? Es la primera prueba de H2 en lazo cerrado con
el sustrato real y no solo en simulación.

**Montaje** (`urbia_lab.telemetria`, `urbia_lab.regulador`):
- Cuello de botella `tbf` a 1 Mb/s con cola FIFO. Los paquetes son de 625 B, es decir 5 ms de servicio cada uno.
- Fondo de Poisson a ρ = 0,65.
- Telemetría de Poisson ofrecida a ρ = 0,5. El medidor de OVS la recorta a la tasa r que ordena el regulador. El equilibrio es r = 0,2, para un ρ total de 0,85.
- Acuses por el camino de retorno, con 50 ms fijos (`netem`), que hacen de RTT base T0.
- Sensor: cada 0,1 s, d = RTT medio de los acuses − T0. Observa a través del mismo transporte que el regulador modifica.
- Regulador integral, idéntico al de la simulación:
  - por tasa, r = x;
  - por ventana, r = x / (T0 + d), emulada con el medidor: la ventana no se aplica en el emisor.
- Actuador: `ovs-ofctl mod-meter` con ráfaga de 20 kbit.
- Referencia: d_ref = 12 ms. Incluye los 5 ms de servicio del propio mensaje.
- Cada 20 s el estado del regulador se multiplica por 1,5, que es la ráfaga de telemetría de la simulación.

**Configuraciones.** Para cada regulador se prueba la mitad y 1,5 veces la ganancia crítica que predice
`./lazo -s 0.0025 -b 1.6 -t 0.28 -a OVS_banco04=0.03` a ρ = 0,85:

| Regulador | k crítica (sim) | Asentamiento con k = ½ k_crit (sim) |
|---|---|---|
| Tasa | 9,78 | 3,67 s |
| Ventana | 13,46 | 2,07 s |

**Predicciones (registradas antes de medir).**
1. Con ½ k_crit, los dos reguladores son estables: el retardo medio queda dentro de ±20 % de d_ref y no hay una oscilación dominante.
2. Con 1,5 k_crit, aparece una oscilación sostenida con periodo de alrededor de 1,2 s (frecuencia de cruce lineal del lazo por tasa: 5,1 rad/s) y la dispersión del retardo crece claramente.
3. Tras cada ráfaga, el regulador por ventana vuelve a la banda antes que el de tasa.

**Qué las refutaría.**
- Inestabilidad con ½ k_crit, o estabilidad clara con 1,5 k_crit: la simulación no describiría el banco.
- Que el regulador por tasa se recupere igual o más rápido que el de ventana.

**Límites conocidos.**
- El sensor es ruidoso: la cola M/D/1 fluctúa tanto como su media. La comparación es de comportamiento (estable o inestable, periodo, orden de recuperación), no de curvas punto a punto.
- La ventana se emula a través del medidor; no es CoAP CON real.

**Uso.**

```bash
sudo python3 experimentos/04_lazo_cerrado/medir.py        # ~9 min, 4 configuraciones de 2 min
```

**Resultado.** Pendiente.
