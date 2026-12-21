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

## Resultado (20/12/2026, `datos/2026-12-20_194426_lazo.csv`)

| Regulador | k | d medio (ms) | d / d_ref | CV de d | r medio | Tiempo con r en su mínimo | Periodo dominante |
|---|---|---|---|---|---|---|---|
| Tasa | ½ k_crit | 23,8 | 1,98 | 1,03 | 0,149 | 36 % | 2,7 s |
| Ventana | ½ k_crit | 25,2 | 2,10 | 1,09 | 0,171 | 39 % | 1,4 s |
| Tasa | 1,5 k_crit | 31,1 | 2,59 | 0,93 | 0,213 | 52 % | 1,5 s |
| Ventana | 1,5 k_crit | 32,4 | 2,70 | 0,94 | 0,253 | 53 % | 1,4 s |

![Traza del lazo en el banco](lazo_banco_traza.png)

**Contraste con las predicciones.**
1. **Refutada.** Con ½ k_crit ninguno de los dos reguladores se queda cerca de la referencia. El retardo medio duplica d_ref. La tasa salta entre su mínimo (36–39 % del tiempo) y picos de 0,4–0,6: es un ciclo límite con saturación, no un equilibrio.
2. **En parte.** Con 1,5 k_crit todo empeora: más saturación (52–53 %) y retardo medio 2,6–2,7 veces d_ref. El periodo dominante, 1,4–1,5 s, es cercano al 1,2 s predicho. Pero el regulador por ventana ya oscilaba con ese periodo con ½ k_crit.
3. **No se puede decidir.** Seis ráfagas por configuración no se distinguen del ruido del lazo.

**Lectura.**
- El modelo de fluido supone un sensor exacto, y aquí no lo es. Cada muestra de d sale de unos 5 acuses en 0,1 s, a través de una cola M/D/1 cuya dispersión es del orden de su media: el CV de d es cercano a 1.
- El error e = d/d_ref − 1 está acotado por abajo (−1) pero no por arriba: el 16–27 % de las muestras tiene e > 3. Cada una de esas muestras lleva al integrador contra su mínimo, y la integral deja de forzar que la media de d sea d_ref.
- Resultado: la ganancia que la simulación determinista declara segura produce, en el banco, un ciclo límite ruidoso con saturación.
- Para H2: la región de atracción calculada con un sensor ideal no basta. El ruido de observar a través del mismo transporte cambia el comportamiento del lazo. Es un hallazgo a favor de la tesis, porque el análisis clásico no lo ve, y una advertencia para el diseño del regulador.

**Siguiente paso (mini trabajo 05).**
- Filtrar el sensor: mediana de la ventana o promedio exponencial con constante del orden de τ.
- Usar un error simétrico: e = ln(d/d_ref).
- Barrer k en el banco para encontrar la ganancia crítica real y compararla con la de la simulación.
- Agregar ruido de medición a `sim/lazo` y comprobar si reproduce el ciclo límite.
