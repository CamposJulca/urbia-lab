# Simulación del lazo cerrado

Modelo de fluido del lazo de regulación de telemetría, en C (`lazo.c`).

- **Planta:** retardo de cola con retraso de primer orden τ hacia `S·ρ/(1−ρ)`, acotado al buffer B.
- **Sensor:** muestrea cada 0,1 s; la muestra llega tras el propio retardo de cola, en orden FIFO (Briat et al. 2010).
- **Reguladores:** integral con saturación y antiwindup.
  - Por tasa: `r = x`.
  - Por ventana: `r = x/(T0 + d)`.
- **Actuador:** el comando se aplica con un retardo `Da`.

Para cada regulador, utilización ρ ∈ [0,5; 0,95], τ ∈ {0,1; 0,2; 0,3} s y actuador, el programa calcula:
- la ganancia crítica, por bisección;
- la mayor ráfaga recuperable (región de atracción);
- el tiempo de asentamiento tras una ráfaga del 50 %.

```bash
make lazo
./lazo -s 0.0016 -b 0.2 -a A_medidor=0.001 -a OVS_medido_129ms=0.129 > salida.csv
make lazo_dt05   # misma simulación con paso de 0,5 ms, para comprobar convergencia
./lazo -t 0.15,0.3,0.45,0.6 ...   # otras constantes de tiempo de la planta
```

`resultados/` guarda los barridos usados en el informe del 19/12/2026. La integración continua comprueba que `barrido_ovs_banco.csv` se reproduce bit a bit.

**Calibración y límites.** La escala del banco (S = 1,6 ms) se calibró al nivel de cola medido en lazo abierto, unos 11 ms a ρ = 0,875. Su pendiente local supera la ganancia medida, así que el modelo es conservador. El escenario de enlace lento (S = 0,16 s, B = 20 s) es supuesto, no medido.
