"""Checagens de consistencia fisica dos modelos de conversor e componentes."""
import math
from pathlib import Path

import numpy as np
import pytest
import yaml

from conversores.topologias import TOPOLOGIAS
from modelos import magneticos
from modelos.capacitores import selecionar_banco
from modelos.catalogo import Catalogo
from problema import ProblemaConversor

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def catalogo():
    return Catalogo()


def _config(nome):
    return yaml.safe_load((RAIZ / "config" / f"{nome}.yaml").read_text())


def _esp(config):
    return ProblemaConversor("flyback", config, Catalogo()).esp


@pytest.mark.parametrize("nome", list(TOPOLOGIAS))
@pytest.mark.parametrize("arquivo", ["satelite_28V_12V_100W", "satelite_28V_50V_150W"])
def test_balanco_de_potencia(nome, arquivo):
    """Com componentes ideais, a corrente media entregue a saida vale Io."""
    config = _config(arquivo)
    esp = _esp(config)
    top = TOPOLOGIAS[nome]()
    if not top.viavel(esp)[0]:
        pytest.skip("topologia incompativel com a especificacao")
    io = esp["pout"] / esp["vout"]
    n = 1.0
    for vin in (esp["vin_min"], esp["vin_nom"], esp["vin_max"]):
        d = top.razao_ciclica(vin, esp["vout"], n)
        if d >= top.d_fisico:
            n = 0.4            # relacao de espiras que mantem D valido nos isolados
            d = top.razao_ciclica(vin, esp["vout"], n)
        L = top.indutancia(esp, 200e3, 0.3, n)
        p = top.ponto(esp, vin, 200e3, L, n, config["projeto"])
        assert 0 < p.d < 1
        if nome == "buck":
            # no buck a chave tambem alimenta a saida: chave (D*Io) + diodo ((1-D)*Io)
            i_saida = p.d * p.indutor.i_cc + p.retificadores[0].i_med
        else:
            i_saida = sum(r.n * r.i_med for r in p.retificadores)
        assert i_saida == pytest.approx(io, rel=1e-9)
        # corrente eficaz nunca menor que a media em nenhum dispositivo
        for r in p.retificadores:
            assert r.i_rms >= r.i_med - 1e-12


def test_ondulacao_do_indutor_bate_com_o_pedido():
    config = _config("satelite_28V_12V_100W")
    esp = _esp(config)
    top = TOPOLOGIAS["buck"]()
    L = top.indutancia(esp, 100e3, 0.4, 1.0)
    p = top.ponto(esp, esp["vin_nom"], 100e3, L, 1.0, config["projeto"])
    assert p.indutor.di_pp / p.indutor.i_cc == pytest.approx(0.4)


def test_perdas_no_nucleo_contra_datasheet(catalogo):
    """Ajuste x pontos de datasheet Ferroxcube (100 C). Os coeficientes publicados
    para 3C94 superestimam os valores tipicos atuais em ~1,7x (lado conservador),
    por isso a tolerancia e de um fator 1,8."""
    mat = {m.nome: m for m in catalogo.materiais}
    casos = [("3C94", 100e3, 0.100, 50e3), ("3C94", 100e3, 0.200, 350e3),
             ("3F3", 400e3, 0.050, 150e3), ("3F36", 500e3, 0.050, 90e3),
             ("3F4", 1e6, 0.030, 130e3)]
    for nome, f, b, pv_datasheet in casos:
        pv = magneticos.perdas_volumetricas(mat[nome], f, b)
        assert pv_datasheet / 1.8 < pv < pv_datasheet * 1.8, (nome, pv)


def test_indutor_nao_satura_e_atinge_a_indutancia(catalogo):
    config = _config("satelite_28V_12V_100W")
    esp = _esp(config)
    top = TOPOLOGIAS["buck"]()
    L = top.indutancia(esp, 150e3, 0.3, 1.0)
    pontos = [top.ponto(esp, v, 150e3, L, 1.0, config["projeto"]).indutor
              for v in (esp["vin_nom"], esp["vin_min"], esp["vin_max"])]
    nucleo = next(n for n in catalogo.nucleos if n.nome == "PQ32/30")
    mat = next(m for m in catalogo.materiais if m.nome == "3C94")
    proj = magneticos.projetar_indutor(nucleo, mat, pontos, 5.0, 60.0, config["projeto"], config["derating"])
    assert proj.b_pico <= config["projeto"]["fator_saturacao"] * mat.bsat + 1e-9
    # indutancia recalculada a partir das espiras e do entreferro
    relutancia = (proj.entreferro_mm * 1e-3 + nucleo.le_mm * 1e-3 / mat.mu_i) / (magneticos.MU0 * nucleo.ae_mm2 * 1e-6)
    assert proj.espiras[0] ** 2 / relutancia == pytest.approx(L, rel=1e-6)


def test_fator_pelicular():
    assert magneticos.fator_pelicular(0.1, 100e3, 100) == pytest.approx(1.0, abs=1e-2)
    assert magneticos.fator_pelicular(2.0, 500e3, 100) > 2.0


@pytest.mark.parametrize("nome", list(TOPOLOGIAS))
def test_avaliacao_devolve_valores_finitos(nome, catalogo):
    config = _config("satelite_28V_50V_150W")
    problema = ProblemaConversor(nome, config, catalogo)
    if not problema.viavel()[0]:
        pytest.skip("topologia incompativel com a especificacao")
    rng = np.random.default_rng(0)
    viaveis = 0
    # amostra ate achar projetos viaveis: com catalogos maiores a fracao viavel
    # do espaco cai (indices discretos), mas deve continuar existindo
    for k in range(40000):
        f, viol = problema.avaliar(rng.uniform(problema.lim_inf, problema.lim_sup))
        assert np.all(np.isfinite(f)) and math.isfinite(viol) and viol >= 0
        if viol == 0:
            viaveis += 1
            assert f[0] > 0 and f[1] > 0 and 0 < f[2] < 50
        if k >= 2999 and viaveis >= 3:
            break
    assert viaveis > 0


def test_criterio_do_banco_de_capacitores(catalogo):
    """'quantidade' usa menos pecas que 'volume'; n_max e respeitado."""
    from conversores.topologias import BancoCapacitores
    der = _config("satelite_28V_50V_150W")["derating"]
    req = [BancoCapacitores(28.0, 15.0, 500e-6, 40.0, 0.28)]
    por_volume = selecionar_banco(catalogo.capacitores, req, der, "volume")
    por_qtd = selecionar_banco(catalogo.capacitores, req, der, "quantidade")
    assert por_qtd.n <= por_volume.n and por_volume.volume_mm3 <= por_qtd.volume_mm3
    limitado = selecionar_banco(catalogo.capacitores, req, der, "volume", n_max=por_qtd.n)
    assert limitado is not None and limitado.n <= por_qtd.n
    assert selecionar_banco(catalogo.capacitores, req, der, n_max=0) is None
