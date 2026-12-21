import pytest

from urbia_lab.regulador import Regulador


@pytest.mark.parametrize("tipo", ["tasa", "ventana"])
def test_en_equilibrio_no_se_mueve(tipo):
    r = Regulador(tipo, k=5, d_ref=0.012)
    x0 = r.x
    r.paso(0.012)
    assert r.x == pytest.approx(x0)
    assert r.tasa(0.012) == pytest.approx(0.2)


def test_mas_retardo_baja_la_tasa():
    r = Regulador("tasa", k=5, d_ref=0.012)
    r.paso(0.024)  # e = 1
    assert r.x == pytest.approx(0.2 - 5 * 0.1 * 1 * 0.2)


def test_ventana_frena_sola_con_mas_retardo():
    r = Regulador("ventana", k=0, d_ref=0.012)
    assert r.tasa(0.050) < r.tasa(0.012)


def test_recorte_antiwindup():
    r = Regulador("tasa", k=100, d_ref=0.012)
    r.paso(1.0)
    assert r.x == pytest.approx(r.r_min)


def test_perturbar():
    r = Regulador("tasa", k=1, d_ref=0.012)
    r.perturbar(1.5)
    assert r.x == pytest.approx(0.3)


def test_tipo_invalido():
    with pytest.raises(ValueError):
        Regulador("pid", k=1, d_ref=0.01)


def test_error_log_simetrico():
    r = Regulador("tasa", k=5, d_ref=0.012, error="log")
    r.paso(0.024)
    sube = 0.2 - r.x
    r2 = Regulador("tasa", k=5, d_ref=0.012, error="log")
    r2.paso(0.006)
    baja = r2.x - 0.2
    assert sube == pytest.approx(baja)


def test_error_log_coincide_cerca_de_la_referencia():
    a = Regulador("tasa", k=5, d_ref=0.012, error="log")
    b = Regulador("tasa", k=5, d_ref=0.012)
    a.paso(0.0121)
    b.paso(0.0121)
    assert a.x == pytest.approx(b.x, rel=1e-4)


def test_error_log_con_retardo_cero_no_falla():
    r = Regulador("ventana", k=5, d_ref=0.012, error="log")
    r.paso(0.0)
    assert r.x > r.equilibrio()
