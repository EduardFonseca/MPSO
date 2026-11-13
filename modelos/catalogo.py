"""Leitura dos catalogos de componentes (arquivos CSV em data/)."""
import csv
from pathlib import Path
from types import SimpleNamespace

DIR_DADOS = Path(__file__).resolve().parents[1] / "data"


def _ler(arquivo):
    """Le um CSV convertendo para float tudo o que for numerico."""
    itens = []
    with open(DIR_DADOS / arquivo, newline="") as fp:
        for linha in csv.DictReader(fp):
            campos = {}
            for chave, valor in linha.items():
                try:
                    campos[chave] = float(valor)
                except (TypeError, ValueError):
                    campos[chave] = valor
            itens.append(SimpleNamespace(**campos))
    return itens


class Catalogo:
    """Catalogos ordenados de modo que indices vizinhos sejam pecas parecidas.

    O PSO trata o indice de catalogo como variavel continua arredondada; a
    ordenacao (tensao e depois resistencia, volume do nucleo, faixa de
    frequencia do material) da algum sentido a "andar" nesse eixo.
    """

    def __init__(self, somente_rad_hard=False, retificacao_sincrona=True):
        mosfets = sorted(_ler("mosfets.csv"), key=lambda m: (m.vds_V, m.rds_on_mohm))
        diodos = sorted(_ler("diodos.csv"), key=lambda d: (d.vrrm_V, -d.if_A))
        if somente_rad_hard:
            mosfets = [m for m in mosfets if m.rad_hard == 1]
            diodos = [d for d in diodos if d.rad_hard == 1]
        for m in mosfets:
            m.tipo = "mosfet"
        for d in diodos:
            d.tipo = "diodo"
        self.mosfets = mosfets
        self.retificadores = diodos + (mosfets if retificacao_sincrona else [])
        self.nucleos = sorted(_ler("nucleos.csv"), key=lambda n: n.ve_mm3)
        self.capacitores = _ler("capacitores.csv")
        for c in self.capacitores:
            c.volume_mm3 = c.comp_mm * c.larg_mm * c.alt_mm
            c.ceramico = c.tecnologia.upper().startswith("MLCC")

        # materiais: uma entrada por material com as faixas de frequencia do ajuste
        self.materiais = []
        por_nome = {}
        for linha in _ler("materiais_magneticos.csv"):
            if linha.material not in por_nome:
                por_nome[linha.material] = SimpleNamespace(
                    nome=linha.material, bsat=linha.bsat_100C_T, mu_i=linha.mu_i, faixas=[])
                self.materiais.append(por_nome[linha.material])
            por_nome[linha.material].faixas.append(linha)
        for m in self.materiais:
            m.faixas.sort(key=lambda f: f.f_min_Hz)
        self.materiais.sort(key=lambda m: m.faixas[0].f_min_Hz + m.faixas[-1].f_max_Hz)

        self.topologias = {t.nome: t for t in _ler("topologias.csv")}
