"""Selecao do banco de capacitores (laco interno, fora do PSO).

Para cada peca do catalogo com tensao suficiente calcula-se quantas unidades
em paralelo atendem capacitancia, corrente eficaz e queda na ESR; fica o banco
de menor volume. Como a escolha e deterministica dado o ponto de operacao,
nao precisa ser variavel de decisao do enxame.
"""
import math
from dataclasses import dataclass


@dataclass
class Banco:
    part: str
    n: int
    massa_g: float
    volume_mm3: float
    esr_ohm: float      # ESR equivalente do banco

    def perdas(self, i_rms):
        return i_rms ** 2 * self.esr_ohm


CRITERIOS = {
    "volume": lambda b: (b.volume_mm3, b.n),       # menor volume (padrao)
    "quantidade": lambda b: (b.n, b.volume_mm3),   # menos pecas; empate pelo volume
    "massa": lambda b: (b.massa_g, b.n),
}


def selecionar_banco(capacitores, requisitos, der, criterio="volume", n_max=None):
    """Melhor banco que atende todos os pontos de operacao em ``requisitos``.

    ``requisitos`` e uma lista de BancoCapacitores (um por ponto de operacao).
    Metade da ondulacao admitida e reservada a parcela capacitiva e metade a
    queda na ESR. ``criterio`` escolhe entre os bancos validos ("volume",
    "quantidade" ou "massa"); ``n_max`` descarta bancos com mais pecas em
    paralelo. Devolve None se nenhuma peca atende (tensao ou ``n_max``).
    """
    chave = CRITERIOS[criterio]
    v_max = max(r.v for r in requisitos)
    melhor = None
    for c in capacitores:
        fator = der["tensao_ceramico"] if c.ceramico else der["tensao_tantalo"]
        if v_max > fator * c.v_nom_V:
            continue
        c_ef = c.c_uF * 1e-6 * c.fator_c_efetiva
        esr = c.esr_mohm * 1e-3
        n = 1
        for r in requisitos:
            n = max(n,
                    math.ceil(2 * r.c_min / c_ef),
                    math.ceil(r.i_rms / c.irms_A),
                    math.ceil(esr * r.di / (r.dv / 2)))
        if n_max is not None and n > n_max:
            continue
        banco = Banco(c.part, n, n * c.massa_g, n * c.volume_mm3, esr / n)
        if melhor is None or chave(banco) < chave(melhor):
            melhor = banco
    return melhor
