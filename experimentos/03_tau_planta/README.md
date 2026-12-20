# 03 · Constante de tiempo τ de la planta de transporte

**Pregunta.** ¿Cuánto tarda el retardo de cola en responder a un aumento de carga? El informe de lazo abierto dejó τ entre 0,1 y 0,3 s, con un factor 2,3 entre estimadores, y todo el barrido de `sim/lazo` usa el peor caso.

**Montaje.**
- Cuello de botella `tbf` a 1 Mb/s, con cola FIFO, en la salida hacia h2.
- Carga: llegadas de Poisson de paquetes de 625 B, es decir 5 ms de servicio cada uno.
- La utilización alterna entre ρ0 = 0,5 y ρ1 = 0,875 en onda cuadrada: 150 ciclos de 4 s.
- Cada subida es un escalón, y se promedian todos.
- Una sonda ping cada 10 ms mide el retardo.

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

**Resultado.** Pendiente.
