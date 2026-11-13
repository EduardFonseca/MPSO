"""MOPSO: enxame de particulas multiobjetivo com arquivo externo de Pareto.

Implementacao independente do problema: recebe uma funcao ``avaliar(x)`` que
devolve ``(objetivos, violacao)``, todos os objetivos a minimizar e
``violacao >= 0`` (zero = solucao viavel).

Referencias da formulacao:
  - Coello, Pulido, Lechuga, "Handling multiple objectives with particle
    swarm optimization", IEEE TEC 8(3), 2004 (arquivo externo + mutacao).
  - Raquel, Naval, "An effective use of crowding distance in multiobjective
    particle swarm optimization", GECCO 2005 (lider por distancia de multidao).
  - Deb, "An efficient constraint handling method for genetic algorithms",
    2000 (regras de viabilidade para dominancia com restricoes).
"""
from dataclasses import dataclass, field

import numpy as np


def domina(f_a, v_a, f_b, v_b):
    """Dominancia com restricoes (regras de Deb): True se ``a`` domina ``b``."""
    if v_a == 0.0 and v_b > 0.0:
        return True
    if v_a > 0.0:
        return v_b > 0.0 and v_a < v_b
    return bool(np.all(f_a <= f_b) and np.any(f_a < f_b))


def nao_dominados(F, viol):
    """Mascara booleana das linhas nao dominadas de F (com restricoes)."""
    n = len(F)
    if n == 0:
        return np.zeros(0, dtype=bool)
    viaveis = viol == 0.0
    if not viaveis.any():
        # sem solucao viavel: guarda apenas as de menor violacao
        return viol <= viol.min() * (1 + 1e-12)
    mascara = viaveis.copy()
    idx = np.flatnonzero(viaveis)
    Fv = F[idx]
    menor_igual = np.all(Fv[:, None, :] <= Fv[None, :, :], axis=2)
    menor = np.any(Fv[:, None, :] < Fv[None, :, :], axis=2)
    dominado = np.any(menor_igual & menor, axis=0)
    mascara[idx[dominado]] = False
    return mascara


def distancia_multidao(F):
    """Distancia de multidao (crowding distance) de cada linha de F."""
    n, m = F.shape
    d = np.zeros(n)
    if n <= 2:
        return np.full(n, np.inf)
    for j in range(m):
        ordem = np.argsort(F[:, j])
        faixa = F[ordem[-1], j] - F[ordem[0], j]
        d[ordem[0]] = d[ordem[-1]] = np.inf
        if faixa > 0:
            d[ordem[1:-1]] += (F[ordem[2:], j] - F[ordem[:-2], j]) / faixa
    return d


@dataclass
class Resultado:
    X: np.ndarray               # posicoes do arquivo (frente de Pareto)
    F: np.ndarray               # objetivos correspondentes
    viol: np.ndarray            # violacao de restricoes (0 = viavel)
    historico: list = field(default_factory=list)
    avaliacoes: int = 0

    @property
    def viavel(self):
        return bool(len(self.viol)) and bool(np.all(self.viol == 0.0))


class MOPSO:
    def __init__(self, avaliar, lim_inf, lim_sup, n_particulas=100, n_iteracoes=200,
                 tam_arquivo=100, w_inicial=0.9, w_final=0.4, c1=1.5, c2=1.5,
                 taxa_mutacao=0.5, v_max_frac=0.25, discretas=None, semente=None, ao_iterar=None):
        self.avaliar = avaliar
        self.lo = np.asarray(lim_inf, dtype=float)
        self.hi = np.asarray(lim_sup, dtype=float)
        self.n = int(n_particulas)
        self.n_iter = int(n_iteracoes)
        self.tam_arquivo = int(tam_arquivo)
        self.w_ini, self.w_fim = w_inicial, w_final
        self.c1, self.c2 = c1, c2
        self.taxa_mutacao = taxa_mutacao
        self.v_max = v_max_frac * (self.hi - self.lo)
        # mascara das variaveis que sao indices de catalogo (arredondadas na avaliacao)
        self.discretas = (np.zeros(len(self.lo), dtype=bool) if discretas is None
                          else np.asarray(discretas, dtype=bool))
        self.rng = np.random.default_rng(semente)
        self.ao_iterar = ao_iterar

    # ------------------------------------------------------------------ #
    def _avaliar_enxame(self, X):
        F, viol = [], []
        for x in X:
            f, v = self.avaliar(x)
            F.append(f)
            viol.append(max(0.0, float(v)))
        return np.asarray(F, dtype=float), np.asarray(viol)

    def _atualizar_arquivo(self, X, F, viol):
        """Junta candidatos ao arquivo, filtra dominados e poda por multidao."""
        if self._arq_X is not None:
            X = np.vstack([self._arq_X, X])
            F = np.vstack([self._arq_F, F])
            viol = np.concatenate([self._arq_v, viol])
        manter = nao_dominados(F, viol)
        X, F, viol = X[manter], F[manter], viol[manter]
        # variaveis discretas geram projetos repetidos: fica um de cada
        _, unicos = np.unique(np.round(F, 9), axis=0, return_index=True)
        unicos.sort()
        X, F, viol = X[unicos], F[unicos], viol[unicos]
        while len(F) > self.tam_arquivo:
            pior = int(np.argmin(distancia_multidao(F)))
            X, F, viol = np.delete(X, pior, 0), np.delete(F, pior, 0), np.delete(viol, pior)
        self._arq_X, self._arq_F, self._arq_v = X, F, viol
        self._arq_cd = distancia_multidao(F)

    def _escolher_lideres(self):
        """Torneio binario no arquivo: vence a solucao menos povoada."""
        k = len(self._arq_F)
        a = self.rng.integers(k, size=self.n)
        b = self.rng.integers(k, size=self.n)
        melhor = np.where(self._arq_cd[a] >= self._arq_cd[b], a, b)
        return self._arq_X[melhor]

    def _mutar(self, X, progresso):
        """Mutacao de turbulencia: alcance e probabilidade decaem com as iteracoes.

        Variaveis discretas sao sorteadas em toda a faixa: pecas vizinhas no
        catalogo nao sao necessariamente parecidas, entao um passo "local" no
        indice nao tem o mesmo sentido que nas variaveis continuas.
        """
        decaimento = (1.0 - progresso) ** 1.5
        prob = max(0.10, self.taxa_mutacao * decaimento)
        alcance = np.maximum(0.05, decaimento) * (self.hi - self.lo)
        for i in np.flatnonzero(self.rng.random(self.n) < prob):
            j = self.rng.integers(len(self.lo))
            if self.discretas[j]:
                X[i, j] = self.rng.uniform(self.lo[j], self.hi[j])
            else:
                a = max(self.lo[j], X[i, j] - alcance[j])
                b = min(self.hi[j], X[i, j] + alcance[j])
                X[i, j] = self.rng.uniform(a, b)

    # ------------------------------------------------------------------ #
    def otimizar(self):
        dim = len(self.lo)
        X = self.rng.uniform(self.lo, self.hi, size=(self.n, dim))
        V = np.zeros((self.n, dim))
        F, viol = self._avaliar_enxame(X)
        avaliacoes = self.n
        pb_X, pb_F, pb_v = X.copy(), F.copy(), viol.copy()
        self._arq_X = None
        self._atualizar_arquivo(X, F, viol)
        historico = []

        for it in range(self.n_iter):
            progresso = it / max(1, self.n_iter - 1)
            w = self.w_ini + (self.w_fim - self.w_ini) * progresso
            lideres = self._escolher_lideres()
            r1 = self.rng.random((self.n, dim))
            r2 = self.rng.random((self.n, dim))
            V = w * V + self.c1 * r1 * (pb_X - X) + self.c2 * r2 * (lideres - X)
            V = np.clip(V, -self.v_max, self.v_max)
            X = X + V
            # particulas que saem do dominio voltam a borda com velocidade invertida
            fora = (X < self.lo) | (X > self.hi)
            X = np.clip(X, self.lo, self.hi)
            V[fora] *= -0.5
            self._mutar(X, progresso)

            F, viol = self._avaliar_enxame(X)
            avaliacoes += self.n
            for i in range(self.n):
                if domina(F[i], viol[i], pb_F[i], pb_v[i]):
                    troca = True
                elif domina(pb_F[i], pb_v[i], F[i], viol[i]):
                    troca = False
                else:
                    troca = self.rng.random() < 0.5
                if troca:
                    pb_X[i], pb_F[i], pb_v[i] = X[i], F[i], viol[i]
            self._atualizar_arquivo(X, F, viol)

            registro = {
                "iteracao": it + 1,
                "tam_arquivo": len(self._arq_F),
                "viavel": bool(self._arq_v[0] == 0.0),
                "minimos": self._arq_F.min(axis=0).tolist(),
                "violacao_min": float(self._arq_v.min()),
            }
            historico.append(registro)
            if self.ao_iterar is not None:
                self.ao_iterar(registro)

        return Resultado(self._arq_X.copy(), self._arq_F.copy(), self._arq_v.copy(),
                         historico, avaliacoes)


def combinar(resultados, tam_arquivo=100):
    """Funde as frentes de varias execucoes independentes em uma so.

    Com variaveis discretas (indices de catalogo) uma execucao isolada pode
    estacionar em uma regiao do catalogo; partir de sementes diferentes e
    fundir os arquivos reduz bastante essa dependencia.
    """
    X = np.vstack([r.X for r in resultados])
    F = np.vstack([r.F for r in resultados])
    viol = np.concatenate([r.viol for r in resultados])
    manter = nao_dominados(F, viol)
    X, F, viol = X[manter], F[manter], viol[manter]
    _, unicos = np.unique(np.round(F, 9), axis=0, return_index=True)
    unicos.sort()
    X, F, viol = X[unicos], F[unicos], viol[unicos]
    while len(F) > tam_arquivo:
        pior = int(np.argmin(distancia_multidao(F)))
        X, F, viol = np.delete(X, pior, 0), np.delete(F, pior, 0), np.delete(viol, pior)
    historico = max(resultados, key=lambda r: len(r.historico)).historico
    return Resultado(X, F, viol, historico, sum(r.avaliacoes for r in resultados))
