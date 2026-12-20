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

**Resultado.** Pendiente.
