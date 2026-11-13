"""Valida o MOPSO em problemas de referencia com frente de Pareto conhecida."""
import numpy as np

from mpso import MOPSO, combinar, distancia_multidao, domina, nao_dominados


def zdt1(x):
    f1 = x[0]
    g = 1 + 9 * np.mean(x[1:])
    return np.array([f1, g * (1 - np.sqrt(f1 / g))]), 0.0


def binh_korn(x):
    """Problema com restricoes; frente conhecida em x1 = x2 (0..3) e x2 = 3 (x1 3..5)."""
    f = np.array([4 * x[0] ** 2 + 4 * x[1] ** 2, (x[0] - 5) ** 2 + (x[1] - 5) ** 2])
    g1 = (x[0] - 5) ** 2 + x[1] ** 2 - 25
    g2 = 7.7 - (x[0] - 8) ** 2 - (x[1] + 3) ** 2
    return f, max(0.0, g1) + max(0.0, g2)


def test_dominancia_com_restricoes():
    a, b = np.array([1.0, 1.0]), np.array([2.0, 2.0])
    assert domina(a, 0.0, b, 0.0)
    assert not domina(b, 0.0, a, 0.0)
    assert domina(b, 0.0, a, 0.5)          # viavel domina inviavel
    assert domina(a, 0.1, a, 0.2)          # menor violacao domina
    assert not domina(a, 0.0, np.array([0.5, 3.0]), 0.0)


def test_filtro_nao_dominados():
    F = np.array([[1, 4], [2, 2], [4, 1], [3, 3], [0.5, 0.5]], dtype=float)
    viol = np.array([0, 0, 0, 0, 1.0])
    assert nao_dominados(F, viol).tolist() == [True, True, True, False, False]


def test_distancia_multidao_extremos_infinitos():
    F = np.array([[0, 4], [1, 2], [2, 1.5], [4, 0]], dtype=float)
    d = distancia_multidao(F)
    assert np.isinf(d[0]) and np.isinf(d[3]) and d[1] > 0 and d[2] > 0


def test_zdt1_converge_para_a_frente():
    res = MOPSO(zdt1, np.zeros(10), np.ones(10), n_particulas=80, n_iteracoes=150, semente=1).otimizar()
    f1, f2 = res.F[:, 0], res.F[:, 1]
    erro = np.abs(f2 - (1 - np.sqrt(f1)))
    assert len(res.F) >= 50
    assert np.median(erro) < 0.02
    assert f1.max() - f1.min() > 0.8        # cobre a frente de ponta a ponta


def test_binh_korn_respeita_restricoes():
    res = MOPSO(binh_korn, [0, 0], [5, 3], n_particulas=60, n_iteracoes=80, semente=2).otimizar()
    assert res.viavel
    # nenhum ponto de uma amostragem densa do dominio viavel domina o arquivo
    rng = np.random.default_rng(0)
    amostras = rng.uniform([0, 0], [5, 3], size=(20000, 2))
    Fa, va = zip(*(binh_korn(a) for a in amostras))
    Fa, va = np.array(Fa), np.array(va)
    Fa = Fa[va == 0]
    dominados = 0
    for f in res.F:
        if np.any(np.all(Fa <= f - 0.5, axis=1)):
            dominados += 1
    assert dominados == 0


def test_resultado_reprodutivel_com_semente():
    a = MOPSO(zdt1, np.zeros(5), np.ones(5), n_particulas=20, n_iteracoes=20, semente=7).otimizar()
    b = MOPSO(zdt1, np.zeros(5), np.ones(5), n_particulas=20, n_iteracoes=20, semente=7).otimizar()
    assert np.array_equal(a.F, b.F)


def test_combinar_funde_execucoes_sem_dominados():
    execucoes = [MOPSO(zdt1, np.zeros(5), np.ones(5), n_particulas=20, n_iteracoes=15, semente=s).otimizar()
                 for s in (1, 2, 3)]
    fundido = combinar(execucoes, tam_arquivo=40)
    assert len(fundido.F) <= 40
    assert nao_dominados(fundido.F, fundido.viol).all()
    assert fundido.avaliacoes == sum(r.avaliacoes for r in execucoes)
    # nenhuma solucao das execucoes individuais domina a frente fundida
    for r in execucoes:
        for f in r.F:
            assert not np.any(np.all(f <= fundido.F, axis=1) & np.any(f < fundido.F, axis=1))
