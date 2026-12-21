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

## Resultado (20/12/2026, `datos/2026-12-20_201556_lazo.csv`)

| Regulador | k | Filtro | d/d_ref banco (modelo) | r en su mínimo, banco (modelo) | r medio |
|---|---|---|---|---|---|
| Tasa | 1 | — | 1,31 (1,06) | 13 % (1 %) | 0,121 |
| Tasa | 2 | — | 1,51 (1,32) | 20 % (8 %) | 0,124 |
| Tasa | 4 | — | 1,92 (2,24) | 30 % (25 %) | 0,146 |
| Ventana | 1 | — | 1,28 (1,05) | 10 % (1 %) | 0,115 |
| Ventana | 2 | — | 1,38 (1,11) | 18 % (2 %) | 0,128 |
| Ventana | 4 | — | 1,81 (1,31) | 32 % (10 %) | 0,140 |
| Tasa | 2 | 0,3 | 1,67 (1,26) | 29 % (17 %) | 0,116 |
| Ventana | 2 | 0,3 | 1,25 (1,07) | 17 % (2 %) | 0,101 |

![Ganancia frente a desempeño, banco y modelo](ganancia_ruido_banco_modelo.png)

**Contraste con las predicciones.**
- **Se cumple la tendencia.** Bajar k acerca el lazo a la referencia y reduce la saturación, de forma monótona, en los dos reguladores. Entre k = 4 y k = 1 el retardo medio pasa de 1,9 a 1,3 veces d_ref, y el tiempo en el mínimo de 30 % a 10–13 %.
- **En parte.** Con k = 1 el lazo ya no está en el ciclo límite del 04, pero no llega a la referencia: queda en 1,3 veces d_ref, con 10–13 % de saturación, frente al 1 % del modelo. El banco es más difícil que el modelo con el mismo ruido medido.
- **Refutada:** "con k = 4 el de ventana resiste y el de tasa no". En el banco los dos se comportan igual: 1,81 y 1,92 veces d_ref, 32 % y 30 % de saturación. La ventaja de la ventana que muestran la simulación determinista y el modelo con ruido no aparece en el banco.
- **Se cumple:** el filtro exponencial no cambia la conclusión. Ayuda un poco a la ventana (1,25) y empeora la tasa (1,67).

**Lectura.**
- La ganancia utilizable la fija el ruido del sensor, no el margen de estabilidad determinista. Aun con k = 0,07–0,1 de la crítica, el integrador satura contra su mínimo el 10 % del tiempo y el retardo medio queda 30 % por encima de la referencia.
- La tasa media se queda en 0,12, por debajo de la de equilibrio (0,2), aunque el retardo supera la referencia. El punto de operación real del banco no es el del modelo, y la saturación en el mínimo sesga la media del retardo hacia arriba.
- **Para la recomendación del regulador:** la preferencia por la ventana venía de la simulación determinista. En el banco no se sostiene. No se debe presentar la ventana como necesaria hasta tener evidencia del banco que la respalde.

**Siguiente paso.**
- Medir la curva d(ρ) real del banco para fijar d_ref en un punto alcanzable.
- Dar al sensor más acuses por muestra (Ts mayor o más telemetría).
- Probar un integrador que no acumule mientras está saturado (integración condicional).
