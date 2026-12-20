import pytest

from urbia_lab.ovs.banco import Medidor
from urbia_lab.ovs.medicion import instante_cruce, media_cola


def serie_escalon(t_cambio, antes, despues, dt=0.008, n=100):
    return [(i * dt, antes if i * dt < t_cambio else despues) for i in range(n)]


def test_cruce_bajada():
    s = serie_escalon(0.126, 20000, 5000)
    assert instante_cruce(s, 20000, 5000) == pytest.approx(0.128, abs=0.008)


def test_cruce_subida():
    s = serie_escalon(0.016, 5000, 20000)
    assert instante_cruce(s, 5000, 20000) == pytest.approx(0.016, abs=0.008)


def test_ruido_aislado_no_cuenta_como_cruce():
    s = serie_escalon(0.5, 20000, 5000)
    s[3] = (s[3][0], 4000)  # una sola ventana baja por ruido
    assert instante_cruce(s, 20000, 5000) == pytest.approx(0.504, abs=0.008)


def test_sin_cruce_devuelve_none():
    s = [(i * 0.008, 0.0) for i in range(50)]
    assert instante_cruce(s, 5000, 20000) is None


def test_media_cola():
    s = serie_escalon(0.1, 20000, 5000)
    assert media_cola(s, 0.5) == 5000


def test_spec_medidor():
    assert Medidor(5000).spec() == "meter=1,kbps,band=type=drop,rate=5000"
    assert Medidor(5000, 1000).spec() == "meter=1,kbps,burst,band=type=drop,rate=5000,burst_size=1000"


def test_devolver_al_usuario_sin_sudo_no_hace_nada(tmp_path, monkeypatch):
    from urbia_lab.registro import devolver_al_usuario

    monkeypatch.delenv("SUDO_UID", raising=False)
    f = tmp_path / "x.csv"
    f.write_text("a")
    devolver_al_usuario(f)  # no debe fallar ni cambiar nada
    assert f.read_text() == "a"
