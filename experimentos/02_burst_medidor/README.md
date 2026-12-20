# 02 · ¿El desfase al bajar la tasa lo fija la ráfaga del medidor?

**Pregunta.** En el mini trabajo 01, bajar la tasa tardó 126 ms y subirla 8 ms. ¿Ese desfase es una propiedad configurable del medidor o un límite del conmutador?

**Hipótesis (registrada antes de medir).** Al modificarse, el medidor arranca con el cubo de tokens lleno, del tamaño `burst_size`. Al bajar la tasa, el cubo deja pasar el exceso hasta vaciarse:

    desfase ≈ burst_size / (tasa_ofrecida − tasa_nueva)

Con 50 Mb/s ofrecidos y 5 Mb/s nuevos, la hipótesis predice:

| burst_size (kbit) | 500 | 1000 | 2500 | 5000 | 10000 |
|---|---|---|---|---|---|
| Desfase predicho (ms) | 11 | 22 | 56 | 111 | 222 |

Si OVS usa por defecto `burst_size = rate`, el desfase de 118 ms medido en 01 coincide con el de 5000 kbit (la nueva tasa).

**Qué la refutaría.** Que el desfase no crezca con `burst_size`, o que no se acerque a la recta predicha.

**Por qué importa.** Si se confirma, el retardo del actuador no es fijo: se reduce eligiendo una ráfaga pequeña, y el lazo podría regular por tasa a ρ = 0,85. Si no se confirma, el retardo es del conmutador y hay que tratarlo como dado.

**Uso.**

```bash
sudo python3 experimentos/02_burst_medidor/medir.py --repeticiones 10   # ~7 min
python3 experimentos/02_burst_medidor/analizar.py experimentos/02_burst_medidor/datos/<archivo>.csv
```

**Resultado (19/12/2026, portátil, OVS 4.0.0, 10 bajadas por ráfaga, `datos/2026-12-19_221010_burst.csv`).** La hipótesis se confirma.

| burst_size (kbit) | 500 | 1000 | 2500 | 5000 | 10000 |
|---|---|---|---|---|---|
| Desfase medido, mediana (ms) | 15,1 | 29,5 | 60,5 | 113,9 | 221,4 |
| Desfase predicho (ms) | 11 | 22 | 56 | 111 | 222 |

- Ajuste lineal: desfase = 0,0215 ms/kbit × burst + 6,9 ms (R² = 0,999). La pendiente predicha es 0,0222 ms/kbit.
- La pendiente equivale a vaciar el cubo a 46,6 Mb/s; el exceso predicho era 45 Mb/s.
- La ordenada en el origen, 6,9 ms, es del orden de la ventana de muestreo (~8 ms, y se exigen dos ventanas seguidas).
- Al subir la tasa no hay desfase: el cambio coincide con la confirmación (mediana 7,3 ms, máximo 15,3 ms).
- La ráfaga por defecto del mini trabajo 01 (118 ms) cae sobre la recta en unos 5000 kbit, es decir, la tasa nueva × 1 s.

**Interpretación.** OVS reinicia el medidor con el cubo lleno cada vez que se modifica. El retardo de actuación al bajar la tasa no es un límite del conmutador: es un parámetro de diseño,

    D_a ≈ t_confirmación + burst_size / (tasa_ofrecida − tasa_nueva).

Depende además de cuánto exceda la carga a la nueva tasa, así que es un retardo que depende del estado.

**Efecto en el lazo** (`sim/lazo`, `make ovs-burst`; banco, τ = 0,3 s, asentamiento tras una ráfaga del 50 %):

| ρ | Tasa, ráfaga 500 (30 ms) | Tasa, por defecto (129 ms) | Ventana, ráfaga 500 | Ventana, por defecto |
|---|---|---|---|---|
| 0,80 | 2,86 s | 3,78 s | 2,59 s | 3,39 s |
| 0,85 | 3,64 s | 4,82 s | 2,62 s | 3,38 s |

Con una ráfaga pequeña, el regulador por ventana a ρ = 0,85 deja 2,4 s al monitor, en vez de 1,6 s. El regulador por tasa sigue sin cumplir a 0,85 (necesita ρ ≤ 0,80).

**Para el anteproyecto (§6.5).** El retardo de instalación de políticas tiene dos partes: la confirmación (~8 ms) y el vaciado del cubo (proporcional a la ráfaga configurada). La segunda se controla con `burst_size`, a costa de tolerar menos picos legítimos de telemetría.
