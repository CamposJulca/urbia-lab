CC ?= gcc
CFLAGS ?= -O3 -march=native -Wall -Wextra -std=c11 -D_POSIX_C_SOURCE=200809L

.PHONY: all banco lento ovs ovs-burst tau-medido clean
all: lazo lazo_dt05

lazo: lazo.c
	$(CC) $(CFLAGS) -o $@ $< -lm

lazo_dt05: lazo.c
	$(CC) $(CFLAGS) -DDT=0.0005 -o $@ $< -lm

banco: lazo
	./lazo -s 0.0016 -b 0.2 > resultados/barrido_banco.csv

lento: lazo
	./lazo -s 0.16 -b 20 > resultados/barrido_enlace_lento.csv

ovs: lazo
	./lazo -s 0.0016 -b 0.2 -a A_medidor=0.001 -a OVS_medido_129ms=0.129 > resultados/barrido_ovs_banco.csv
	./lazo -s 0.16 -b 20 -a A_medidor=0.001 -a OVS_medido_129ms=0.129 > resultados/barrido_ovs_lento.csv

ovs-burst: lazo
	./lazo -s 0.0016 -b 0.2 -a A_medidor=0.001 -a OVS_burst500_30ms=0.03 -a OVS_defecto_129ms=0.129 > resultados/barrido_ovs_burst_banco.csv

tau-medido: lazo
	./lazo -s 0.0016 -b 0.2 -t 0.15,0.3,0.45,0.6 -a A_medidor=0.001 -a OVS_burst500_30ms=0.03 -a OVS_defecto_129ms=0.129 > resultados/barrido_tau_medido_banco.csv

clean:
	rm -f lazo lazo_dt05
