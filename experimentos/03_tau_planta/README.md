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

**Resultado (corrida 2).** Pendiente.
