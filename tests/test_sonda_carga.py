import pytest

from urbia_lab.carga import enviar, tasa_en
from urbia_lab.sonda import leer_linea_ping


def test_linea_ping_respuesta():
    linea = "[1734662400.123456] 64 bytes from 10.99.0.2: icmp_seq=1 ttl=64 time=3.45 ms"
    assert leer_linea_ping(linea) == (1734662400.123456, 3.45)


@pytest.mark.parametrize(
    "linea",
    [
        "PING 10.99.0.2 (10.99.0.2) 56(84) bytes of data.",
        "--- 10.99.0.2 ping statistics ---",
        "[1734662400.1] no answer yet for icmp_seq=3",
    ],
)
def test_linea_ping_no_respuesta(linea):
    assert leer_linea_ping(linea) is None


def test_tasa_en_onda_cuadrada():
    assert tasa_en(0.1, 100, 175, 4.0) == 100
    assert tasa_en(2.1, 100, 175, 4.0) == 175
    assert tasa_en(4.1, 100, 175, 4.0) == 100


def test_carga_respeta_tasas_en_media():
    # A localhost, puerto descartado: solo se cuentan los envíos.
    r = enviar("127.0.0.1", 9, pps0=200, pps1=600, periodo=1.0, ciclos=2, carga_util=10, semilla=1)
    assert r["pps_real_bajo"] == pytest.approx(200, rel=0.25)
    assert r["pps_real_alto"] == pytest.approx(600, rel=0.25)


def test_linea_ping_en_espanol():
    linea = "[1734662400.5] 64 bytes desde 10.99.0.2: icmp_seq=1 ttl=64 tiempo=0,045 ms"
    assert leer_linea_ping(linea) == (1734662400.5, 0.045)


def test_carga_marca_cada_subida():
    r = enviar("127.0.0.1", 9, pps0=300, pps1=300, periodo=0.4, ciclos=3, carga_util=10, semilla=2)
    s = r["subidas_epoca"]
    assert len(s) == 3
    diferencias = [b - a for a, b in zip(s, s[1:], strict=False)]
    assert all(d == pytest.approx(0.4, abs=0.03) for d in diferencias)
    assert s[0] - r["t_inicio_epoca"] == pytest.approx(0.2, abs=0.03)
