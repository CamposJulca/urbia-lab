# 03 · Constante de tiempo τ de la planta de transporte

**Pregunta.** ¿Cuánto tarda el retardo de cola en responder a un aumento de carga? El informe de lazo abierto dejó τ entre 0,1 y 0,3 s, con un factor 2,3 entre estimadores, y todo el barrido de `sim/lazo` usa el peor caso.

**Montaje.**
- Cuello de botella `tbf` a 1 Mb/s, con cola FIFO, en la salida hacia h2.
- Carga: llegadas de Poisson de paquetes de 625 B, es decir 5 ms de servicio cada uno.
- La utilización alterna entre ρ0 = 0,5 y ρ1 = 0,875 en onda cuadrada: 75 ciclos de 8 s (desde la corrida 2).
- Cada subida es un escalón, y se promedian todos.
- Una sonda ping cada 50 ms mide el retardo (cada 10 ms en la corrida 1).

**Por qué una onda cuadrada y no un solo escalón.** La cola fluctúa mucho alrededor de su media. Con 12 escalones sueltos, el intervalo de τ en simulación iba de 0,05 a 1,6 s. Con 150 ciclos queda en torno a [0,08; 0,31] s.

**Predicción (registrada antes de medir).** Es una simulación M/D/1 con el mismo montaje (Lindley, 1500 ciclos):

| Magnitud | Predicción |
|---|---|
| d0 (retardo de cola a ρ = 0,5) | ≈ 2,9 ms, más el RTT base |
| K (aumento al pasar a ρ = 0,875) | ≈ 14 ms |
| τ | ≈ 0,15 s |

Con 150 ciclos, la simulación da un IC95 de τ de unos [0,08; 0,31] s.

τ crece rápido con ρ: con el mismo montaje, la simulación da unos 0,06 s a ρ1 = 0,75 y unos 0,5 s a ρ1 = 0,95. La planta no es lineal e invariante, porque su constante de tiempo depende del estado. Para medirlo a otra utilización: `--rho1 0.95 --periodo 8 --ciclos 75`.

**Qué la refutaría.** Que la respuesta media no tenga forma de primer orden, o que τ quede claramente fuera de 0,05–0,5 s.

**Uso.**

```bash
sudo python3 experimentos/03_tau_planta/medir.py        # ~10 min, con barra de progreso
python3 experimentos/03_tau_planta/analizar.py experimentos/03_tau_planta/datos/<archivo>.csv
```

**Nota.** Este banco no es el del informe de lazo abierto: aquí la escala de tiempo la fija el servicio de 5 ms. Lo que se contrasta es el método y la dependencia de τ con ρ, no el número del otro banco.

**Corrida 1 (19/12/2026, 150 ciclos de 4 s, sonda cada 10 ms, `datos/2026-12-19_225619_tau_rho0.875.csv`): no concluyente.**

- Fase baja: retardo medio de 2,67 ms; la predicción M/D/1 es 2,5 ms. Coincide.
- Fase alta: el retardo sube a unos 13–18 ms en los primeros 0,2–0,6 s. Esa parte rápida concuerda con τ ≈ 0,15 s.
- Después sigue subiendo despacio hasta unos 22 ms al final de la mitad de 2 s, por encima de los 17,5 ms que predice M/D/1.
- Un primer orden ajustado a toda la subida da τ = 0,68 s, con IC95 [0,35; 2,45] s. Es demasiado ancho para servir: la respuesta no termina de asentar en 2 s.
- Diagnóstico probable: la sonda cargaba el enlace. Unos 65 ecos/s de 98 B son unos 51 kbit/s, el 5 % de 1 Mb/s. Eso sube la utilización real de la fase alta a cerca de 0,92, y a esa utilización τ es mucho mayor.
- Para la corrida 2: sonda cada 50 ms (≈ 1,6 % del enlace), mitades de 4 s y ρ efectivo, sonda incluida, en el `.json`.
- Solo llegaron unas 65 sondas/s de las 100 programadas, por igual en ambas fases, así que no son pérdidas en la cola.
- Fe de erratas: la corrida del 19/12 a las 22:43 no registró sondas. `ping` escribía en español y llenaba la tubería; ya está corregido.

**Corrida 2 (20/12/2026, 75 ciclos de 8 s, sonda cada 50 ms, `datos/2026-12-20_083627_tau_rho0.875.csv`).**

- Con menos carga de sonda desaparece la subida lenta de la corrida 1. El retardo llega a una meseta de unos 12–15 ms entre 0,5 y 1 s después de la subida.
- Fase baja: 1,37 ms. Fase alta: 14,0 ms de media. Ambas quedan por debajo de M/D/1 (2,5 y 17,5 ms), probablemente porque el generador en Python sale algo menos aleatorio que un Poisson ideal.
- τ, con IC95 por remuestreo de ciclos, según la ventana de ajuste:

| Ventana de ajuste tras la subida | K (ms) | τ (s) | IC95 de τ (s) |
|---|---|---|---|
| 0–1 s | 12,4 | 0,28 | 0,15–0,61 |
| 0–2 s | 13,4 | 0,35 | 0,16–1,25 |
| 0–4 s | 14,2 | 0,44 | 0,15–2,48 |

- La cota inferior es estable (τ ≥ 0,15 s), pero la superior no. Unas pocas excursiones grandes de la cola (3 de 74 ciclos pasan de 150 ms) dominan la media al final de la mitad alta.
- Lectura: τ está entre 0,15 y 0,6 s; la estimación central es 0,3–0,45 s. Es compatible con el rango 0,1–0,3 s del informe de lazo abierto, pero el peor caso de 0,3 s que usaba el barrido no es conservador.
- Para acotar la cota superior hacen falta más ciclos (unos 300) o un estimador robusto (mediana por bin).

**Efecto en el lazo** (`sim/lazo`, `make tau-medido`; asentamiento tras una ráfaga del 50 %, regulador por ventana):

| ρ | τ = 0,3 s, ráfaga 500 | τ = 0,45 s, ráfaga 500 | τ = 0,45 s, ráfaga por defecto |
|---|---|---|---|
| 0,80 | 2,59 s | 3,22 s | 4,21 s |
| 0,85 | 2,62 s | 3,76 s | 4,17 s |

- Si τ ≈ 0,45 s, ρ_max = 0,85 ya no deja 1,5 s al monitor: hace falta ρ_max = 0,80 con ráfaga pequeña.
- Si τ ≈ 0,3 s, ρ_max = 0,85 se sostiene.
- La decisión sobre ρ_max depende de cerrar τ.

**Corrida 3 (20/12/2026, 300 ciclos de 8 s, `datos/2026-12-20_090005_tau_rho0.875.csv`): inválida por desalineación.**

- Desde más o menos el ciclo 50 (unos 7 minutos), la subida del retardo aparece cerca de 1 s más tarde de lo que marca el guion, y se mantiene así hasta el final.
- En los ciclos 1–50 la subida empieza en el primer segundo, como en la corrida 2.
- Al mezclar ciclos alineados y desalineados, el ajuste no tiene sentido (τ > 2 s), así que la corrida no se usa para estimar τ.
- Causa probable, sin confirmar: el reloj del sistema se ajustó durante la corrida (sincronización NTP). La carga se programaba con un reloj monotónico y la sonda se fechaba con el reloj de pared, a partir de un único instante de inicio.
- Corrección: el generador marca cada subida con el reloj de pared en ese mismo momento (`subidas_epoca`), y cada sonda se alinea con la subida más cercana. Un ajuste del reloj afecta igual a la sonda y a las marcas.

**Corrida 4 (20/12/2026, 150 ciclos de 8 s, con alineación por subida marcada, `datos/2026-12-20_095141_tau_rho0.875.csv`).** La alineación se mantiene estable en los 150 ciclos.

## Resultado

Se combinan las corridas 2 y 4 (223 subidas). Ajuste entre 0 y 2 s:

```
python3 experimentos/03_tau_planta/analizar.py datos/2026-12-20_083627_tau_rho0.875.csv \
        datos/2026-12-20_095141_tau_rho0.875.csv --figura tau.png
```

| Corridas | Ciclos | K (ms) | τ (s) | IC95 de τ (s) |
|---|---|---|---|---|
| 4 | 149 | 12,8 | 0,27 | 0,17–0,47 |
| 2 + 4 | 223 | 13,2 | **0,28** | **0,18–0,44** |

- τ ≈ 0,28 s es la constante de tiempo dominante del banco a ρ = 0,875. La predicción M/D/1 era 0,15 s: el banco responde algo más lento, pero dentro del mismo orden de magnitud.
- Más allá de 2 s, el retardo sigue subiendo lentamente (13 → 15–16 ms a los 3 s). Puede haber un segundo modo lento de la cola; el ajuste de 0 a 2 s captura el modo rápido dominante.
- El valor central coincide con el peor caso que se venía usando en la simulación (0,3 s). La cota superior (0,44 s) es la que decide ρ_max.

**Efecto en ρ_max** (regulador por ventana, ráfaga 500, `make tau-medido`): con τ = 0,3 s, a ρ = 0,85 el lazo asienta en 2,62 s y deja 2,4 s al monitor. Con τ = 0,45 s, asienta en 3,76 s y no cumple. Propuesta:
- ρ_max = 0,85 con el valor central de τ;
- ρ_max = 0,80 si se exige cumplir en todo el IC95.
