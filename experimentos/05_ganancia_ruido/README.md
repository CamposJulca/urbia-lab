# 05 · Ganancia utilizable del lazo con un sensor ruidoso

**Pregunta.** En el 04, la ganancia que la simulación determinista declaraba segura (½ k_crit) produjo
en el banco un ciclo límite con saturación. ¿Hasta qué ganancia funciona de verdad el lazo, y sirve de
algo filtrar el sensor?

**Explicación previa (modelo, `sim/ruido/modelo_ruido.py`).** Es el mismo lazo de fluido de `sim/lazo`, con un sensor que promedia 5 acuses, cada uno con ruido lognormal de media 1 (σ = 1,75 en escala log). Con ese ruido, cada muestra tiene una dispersión log cercana a 1,0; en el banco se midió unos 1,2.

| Configuración | Modelo | Banco (04) |
|---|---|---|
| Tasa, ½ k_crit | d/d_ref ≈ 2,6; r en su mínimo el 30 % del tiempo | 2,0; 36 % |
| Ventana, ½ k_crit | d/d_ref ≈ 1,6; r en su mínimo el 20 % | 2,1; 39 % |

El modelo reproduce el ciclo límite: la causa es el ruido del sensor, no algo propio del banco. En el banco el regulador por ventana sale peor que en el modelo.

**Lo que el modelo dice de las "soluciones".**
- *Error logarítmico*: regula la media geométrica de las muestras, que con ruido es muy inferior a la media, así que el retardo verdadero queda en 1,8–4 × d_ref. Se descarta. Queda en el código como opción.
- *Mediana de los acuses*: mismo sesgo. Se descarta.
- *Filtro exponencial*: casi no cambia nada.
- *Bajar la ganancia*: es lo que funciona. El lazo queda cerca de la referencia con k ≤ 2, del orden de 0,15–0,2 de la ganancia crítica determinista.

**Barrido en el banco** (montaje del 04, sensor = media de los acuses, error lineal, 90 s por configuración).

**Predicción (registrada antes de medir, con el modelo):**

| Regulador | k | d/d_ref | r en su mínimo |
|---|---|---|---|
| Tasa | 1 | 1,06 | 1 % |
| Tasa | 2 | 1,32 | 8 % |
| Tasa | 4 | 2,24 | 25 % |
| Ventana | 1 | 1,05 | 1 % |
| Ventana | 2 | 1,11 | 2 % |
| Ventana | 4 | 1,31 | 10 % |
| Tasa, filtro 0,3 | 2 | 1,26 | 17 % |
| Ventana, filtro 0,3 | 2 | 1,07 | 2 % |

Lo que esperamos ver:
- Con k = 1 y k = 2, los dos reguladores quedan cerca de la referencia (d/d_ref ≤ 1,35), con poca saturación.
- Con k = 4, el de tasa ya entra en ciclo límite (d/d_ref > 2) y el de ventana todavía no.
- El filtro no cambia la conclusión.

**Qué la refutaría.**
- Que siga habiendo ciclo límite con k = 1. El ruido no sería la única causa.
- Que el regulador por tasa resista igual o mejor que el de ventana.

**Uso.**

```bash
sudo python3 experimentos/05_ganancia_ruido/medir.py      # ~13 min, 8 configuraciones de 90 s
python3 sim/ruido/modelo_ruido.py                         # predicciones del modelo
```

**Resultado.** Pendiente.
