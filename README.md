# urbia-lab

Código de apoyo del proyecto doctoral **UrbIA** (Doctorado en Ingeniería, Universidad Nacional de Colombia): un banco SDN mínimo sobre Open vSwitch, una simulación del lazo de regulación de telemetría y una serie de *mini trabajos*. Cada mini trabajo responde una sola pregunta del anteproyecto.

> El banco se monta completo dentro de la máquina: espacios de red y un puente OVS, sin interfaces físicas. No se corre sobre equipos de redes institucionales. El repositorio no contiene datos de terceros.

## Estructura

```
src/urbia_lab/          paquete Python (sin dependencias externas)
  ovs/banco.py          monta y desmonta el banco OVS (gestor de contexto)
  ovs/medicion.py       medición de confirmación vs. cambio real de un medidor
  registro.py           CSV + metadatos (versiones de kernel, OVS, iperf3)
  progreso.py           barra de progreso en la terminal
  carga.py              generador UDP de Poisson con tasa en onda cuadrada
  sonda.py              sonda ping y lectura de sus líneas
  regulador.py          reguladores integrales por tasa y por ventana (iguales a sim/lazo)
  telemetria.py         emisor regulado con acuses (sensor) y eco, para el lazo cerrado
sim/lazo/               simulación en C del lazo cerrado (dos reguladores, varios actuadores)
sim/ruido/              el mismo lazo con sensor ruidoso (Python), para el 04 y el 05
experimentos/NN_*/      un mini trabajo por carpeta: guion, datos y README con el resultado
tests/                  pruebas de las funciones puras (pytest)
```

## Mini trabajos

| # | Pregunta | Estado |
|---|---|---|
| 01 | ¿Cuánto tarda de verdad un medidor OVS en cambiar la tasa? | Hecho (19/12/2026): subir 8,4 ms, bajar 126 ms |
| 02 | ¿Ese desfase al bajar lo fija el tamaño de ráfaga del medidor? | Hecho (19/12/2026): sí, desfase ≈ ráfaga / exceso de carga (R² = 0,999) |
| 03 | ¿Cuánto vale la constante de tiempo τ de la planta? | Hecho (20/12/2026): τ = 0,28 s, IC95 0,18–0,44 s (223 subidas) |
| 04 | ¿El lazo cerrado se comporta en el banco como en la simulación? | Hecho (20/12/2026): no; el ruido del sensor produce un ciclo límite con saturación |
| 05 | ¿Hasta qué ganancia funciona el lazo con el sensor ruidoso? | Hecho (20/12/2026): bajar k ayuda, pero ni con k ≈ 0,1·k_crit llega a la referencia; la ventaja de la ventana no aparece en el banco |

## Requisitos

- Linux con Open vSwitch ≥ 2.10 (medidores en el datapath del kernel), iperf3 y Python ≥ 3.10.
- Arch/Manjaro: `sudo pacman -S openvswitch iperf3`, y luego `sudo systemctl start ovsdb-server ovs-vswitchd`.
- Simulación: gcc y make.

## Uso

```bash
# pruebas y estilo
pip install -e ".[dev]"
pytest -q && ruff check .

# un mini trabajo (necesita root por los espacios de red)
sudo python3 experimentos/02_burst_medidor/medir.py --repeticiones 10

# simulación
cd sim/lazo && make lazo && ./lazo -h
```

Cada corrida escribe `datos/<fecha>_<nombre>.csv` y, a su lado, un `.json` con las versiones del software y los parámetros usados.

## Licencia

MIT. Ver `LICENSE`.
