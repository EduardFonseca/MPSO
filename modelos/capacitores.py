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


def selecionar_banco(capacitores, requisitos, der):
    """Menor banco que atende todos os pontos de operacao em ``requisitos``.

    ``requisitos`` e uma lista de BancoCapacitores (um por ponto de operacao).
    Metade da ondulacao admitida e reservada a parcela capacitiva e metade a
    queda na ESR. Devolve None se nenhuma peca tem tensao suficiente.
    """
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
        volume = n * c.volume_mm3
        if melhor is None or volume < melhor.volume_mm3:
            melhor = Banco(c.part, n, n * c.massa_g, volume, esr / n)
    return melhor
