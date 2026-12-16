"""Liga o MOPSO aos modelos do conversor.

Uma particula e um vetor de variaveis de projeto; ``avaliar`` devolve os tres
objetivos (massa [g], volume [cm3], perdas [% da potencia de entrada]) e a
violacao total das restricoes.
"""
import math

import numpy as np

from conversores.topologias import TOPOLOGIAS
from modelos import magneticos, semicondutores
from modelos.capacitores import selecionar_banco

OBJETIVOS = ["massa_g", "volume_cm3", "perdas_pct"]


class ProblemaConversor:
    def __init__(self, nome_topologia, config, catalogo):
        self.top = TOPOLOGIAS[nome_topologia]()
        self.cat = catalogo
        self.cfg = config["projeto"]
        self.der = config["derating"]
        e = dict(config["especificacao"])
        e["vout_nom"] = e["vout"]
        e["dv_out"] = e["ondulacao_vout_pct"] / 100 * e["vout"]
        pct_in = e["ondulacao_vin_pct"] / 100
        e["dv_in"] = lambda vin: pct_in * vin
        self.esp = e
        # pontos de operacao (Vin, Vout), indice 0 = nominal. Sem vout_min/vout_max
        # (tensao de saida fixa) ficam so Vin nominal, minima e maxima; com a faixa
        # (porta da bateria no Cuk) entram tambem os cantos Vin x Vout.
        vins = [e["vin_nom"], e["vin_min"], e["vin_max"]]
        vouts = [e["vout"]] + [e[k] for k in ("vout_min", "vout_max") if k in e]
        self.casos = []
        for vo in vouts:
            for vin in vins:
                if (vin, vo) not in self.casos:
                    self.casos.append((vin, vo))
        self._esp_vo = {vo: self._esp_saida(vo) for vo in vouts}

        lim = config["limites_variaveis"]
        # (nome, minimo, maximo); indices de catalogo vao de 0 a N (arredondados para baixo)
        self.variaveis = [
            ("log10_fsw", math.log10(e["fsw_min"]), math.log10(e["fsw_max"])),
            ("ondulacao", *lim["ondulacao_corrente"]),
            ("dens_corrente", *lim["densidade_corrente"]),
            ("i_chave", 0, len(catalogo.mosfets)),
            ("i_retificador", 0, len(catalogo.retificadores)),
            ("i_nucleo_L", 0, len(catalogo.nucleos)),
            ("i_material", 0, len(catalogo.materiais)),
        ]
        if self.top.isolado:
            n_lo, n_hi = lim["relacao_espiras"]
            self.variaveis.append(("log10_n", math.log10(n_lo), math.log10(n_hi)))
        if self.top.tem_trafo:
            self.variaveis.append(("b_trafo", *lim["b_trafo_T"]))
        if self.top.tem_trafo or self.top.dois_nucleos: # ADICAO SEPIC ISOLADO
            self.variaveis.append(("i_nucleo_T", 0, len(catalogo.nucleos)))
        if self.top.indutor_saida:                       # ADICAO CUK ISOLADO
            self.variaveis.append(("i_nucleo_L2", 0, len(catalogo.nucleos)))
        self.nomes = [v[0] for v in self.variaveis]
        self.lim_inf = np.array([v[1] for v in self.variaveis], dtype=float)
        self.lim_sup = np.array([v[2] for v in self.variaveis], dtype=float)
        self.discretas = np.array([nome.startswith("i_") for nome in self.nomes])

    def _esp_saida(self, vo):
        """Especificacao com a tensao de saida vo (a ondulacao admitida acompanha vo)."""
        e = dict(self.esp)
        e["vout"] = vo
        e["dv_out"] = e["ondulacao_vout_pct"] / 100 * vo
        return e

    # ------------------------------------------------------------------ #
    def viavel(self):
        return self.top.viavel(self.esp)

    @staticmethod
    def _item(lista, valor):
        return lista[min(int(valor), len(lista) - 1)]

    def decodificar(self, x):
        v = dict(zip(self.nomes, x))
        d = {
            "fsw": 10 ** v["log10_fsw"],
            "ondulacao": v["ondulacao"],
            "J": v["dens_corrente"],
            "chave": self._item(self.cat.mosfets, v["i_chave"]),
            "retificador": self._item(self.cat.retificadores, v["i_retificador"]),
            "nucleo_L": self._item(self.cat.nucleos, v["i_nucleo_L"]),
            "material": self._item(self.cat.materiais, v["i_material"]),
            "n": 10 ** v["log10_n"] if "log10_n" in v else 1.0,
        }
        if self.top.tem_trafo:
            d["b_trafo"] = v["b_trafo"]
        if 'i_nucleo_T' in v:
            d["nucleo_T"] = self._item(self.cat.nucleos, v["i_nucleo_T"])
        if "i_nucleo_L2" in v:
            d["nucleo_L2"] = self._item(self.cat.nucleos, v["i_nucleo_L2"])
        return d

    # ------------------------------------------------------------------ #
    def avaliar(self, x):
        f, viol, _ = self.detalhar(x)
        return f, viol

    def detalhar(self, x):
        """Avalia um projeto. Devolve (objetivos, violacao, dicionario de detalhes)."""
        p = self.decodificar(x)
        esp, cfg, der, top = self.esp, self.cfg, self.der, self.top
        f, n, t_base = p["fsw"], p["n"], esp["temp_base_C"]
        g = {}   # restricoes normalizadas: violada se > 0

        d_pior = max(top.razao_ciclica(vin, vo, n) for vin, vo in self.casos)
        g["razao_ciclica"] = d_pior / top.d_max - 1
        if d_pior >= top.d_fisico:
            # ponto sem sentido fisico: nao da para calcular esforcos
            return np.array([1e6, 1e6, 100.0]), 10.0 + d_pior, {"restricoes": g}

        L = top.indutancia(esp, f, p["ondulacao"], n)
        pontos = [top.ponto(self._esp_vo[vo], vin, f, L, n, cfg) for vin, vo in self.casos]
        n_pt = len(pontos)

        # ---- magneticos ------------------------------------------------ #
        mags = {}
        if pontos[0].indutor is not None:
            mags["indutor"] = magneticos.projetar_indutor(
                p["nucleo_L"], p["material"], [q.indutor for q in pontos], p["J"], t_base, cfg, der)
        if pontos[0].indutor_saida is not None:
            mags["indutor_saida"] = magneticos.projetar_indutor(
                p["nucleo_L2"], p["material"], [q.indutor_saida for q in pontos], p["J"], t_base, cfg, der)
        if pontos[0].acoplado is not None:
            mags["acoplado"] = magneticos.projetar_acoplado(
                # p["nucleo_L"], p["material"], [q.acoplado for q in pontos], p["J"], t_base, cfg, der)
                p.get("nucleo_T", p["nucleo_L"]), p["material"], [q.acoplado for q in pontos], p["J"], t_base, cfg, der)
        if pontos[0].transformador is not None:
            mags["transformador"] = magneticos.projetar_transformador(
                p["nucleo_T"], p["material"], [q.transformador for q in pontos], p["b_trafo"],
                p["J"], t_base, cfg, der)
        for nome, m in mags.items():
            for chave, valor in m.violacoes.items():
                g[f"{nome}_{chave}"] = valor

        # ---- semicondutores -------------------------------------------- #
        k_ch = cfg["fator_sobretensao"] if pontos[0].sobretensao else 1.0
        k_ret = cfg["fator_sobretensao"] if top.isolado else 1.0
        perdas = [dict() for _ in range(n_pt)]     # perdas totais por ponto e por parcela
        tj = {}
        for k, q in enumerate(pontos):
            for i, ch in enumerate(q.chaves):
                pc = semicondutores.perdas_chave(p["chave"], ch, f, cfg)
                total = sum(pc.values())
                perdas[k][f"chave{i}"] = ch.n * total
                r, t = semicondutores.restricoes_chave(
                    p["chave"], k_ch * ch.v_bloq, max(ch.i_liga, ch.i_desliga), total, t_base, cfg, der)
                for nome, valor in r.items():
                    g[f"chave{i}_{nome}"] = max(g.get(f"chave{i}_{nome}", -1.0), valor)
                tj["chave"] = max(tj.get("chave", 0.0), t)
            for i, ret in enumerate(q.retificadores):
                pr = semicondutores.perdas_retificador(p["retificador"], ret, f, cfg)
                total = sum(pr.values())
                perdas[k][f"retificador{i}"] = ret.n * total
                i_pico = ret.i_rms ** 2 / ret.i_med if ret.i_med > 0 else 0.0
                r, t = semicondutores.restricoes_retificador(
                    p["retificador"], k_ret * ret.v_bloq, ret.i_med, i_pico, total, t_base, cfg, der)
                for nome, valor in r.items():
                    g[f"retificador{i}_{nome}"] = max(g.get(f"retificador{i}_{nome}", -1.0), valor)
                tj["retificador"] = max(tj.get("retificador", 0.0), t)

        # ---- capacitores ----------------------------------------------- #
        sel = dict(criterio=cfg.get("criterio_capacitores", "volume"),
                   n_max=cfg.get("max_capacitores_por_banco"))
        bancos = {
            "c_entrada": selecionar_banco(self.cat.capacitores, [q.c_entrada for q in pontos], der, **sel),
            "c_saida": selecionar_banco(self.cat.capacitores, [q.c_saida for q in pontos], der, **sel),
        }
        for nome in ("c_acoplamento", "c_acoplamento_sec"):
            if getattr(pontos[0], nome) is not None:
                bancos[nome] = selecionar_banco(
                    self.cat.capacitores, [getattr(q, nome) for q in pontos], der, **sel)
        for nome, banco in bancos.items():
            g[f"{nome}_disponivel"] = -1.0 if banco is not None else 1.0

        # ---- totais ---------------------------------------------------- #
        for k, q in enumerate(pontos):
            for nome, m in mags.items():
                perdas[k][f"{nome}_nucleo"] = m.perdas_nucleo[k]
                perdas[k][f"{nome}_cobre"] = m.perdas_cobre[k]
            for nome, banco in bancos.items():
                if banco is not None:
                    perdas[k][nome] = banco.perdas(getattr(q, nome).i_rms)
            perdas[k]["dispersao"] = q.perdas_extra
            perdas[k]["auxiliares"] = cfg["perdas_auxiliares_W"]
        p_total = [sum(d.values()) for d in perdas]

        n_chaves = sum(ch.n for ch in pontos[0].chaves)
        n_rets = sum(r.n for r in pontos[0].retificadores)
        massa = (n_chaves * p["chave"].massa_g + n_rets * p["retificador"].massa_g
                 + sum(m.massa_g for m in mags.values())
                 + sum(b.massa_g for b in bancos.values() if b is not None))
        volume = (n_chaves * p["chave"].volume_mm3 + n_rets * p["retificador"].volume_mm3
                  + sum(m.volume_mm3 for m in mags.values())
                  + sum(b.volume_mm3 for b in bancos.values() if b is not None))
        # placa-base dimensionada pelo pior caso de perdas
        pb = cfg["placa_base"]
        area_cm2 = max(p_total) / pb["fluxo_max_W_cm2"]
        vol_placa_cm3 = area_cm2 * pb["espessura_mm"] / 10
        massa_total = cfg["fator_massa"] * massa + vol_placa_cm3 * pb["densidade_g_cm3"]
        volume_total = cfg["fator_volume"] * volume / 1000 + vol_placa_cm3

        rendimento = esp["pout"] / (esp["pout"] + p_total[0])
        objetivos = np.array([massa_total, volume_total, 100 * (1 - rendimento)])
        violacao = sum(max(0.0, valor) for valor in g.values())

        detalhes = {
            "parametros": p, "L": L, "pontos": pontos, "magneticos": mags, "bancos": bancos,
            "perdas_nominal": perdas[0], "perdas_por_vin": p_total, "tj": tj,
            "rendimento": rendimento, "restricoes": g,
        }
        return objetivos, violacao, detalhes

    # ------------------------------------------------------------------ #
    def linha_resultado(self, x):
        """Resumo de um projeto em um dicionario plano (para CSV)."""
        f, viol, d = self.detalhar(x)
        p, mags, bancos = d["parametros"], d["magneticos"], d["bancos"]
        linha = {
            "topologia": self.top.nome,
            "massa_g": round(f[0], 2), "volume_cm3": round(f[1], 2),
            "rendimento_pct": round(100 * d["rendimento"], 3),
            "perdas_W": round(d["perdas_por_vin"][0], 3),
            "perdas_pior_caso_W": round(max(d["perdas_por_vin"]), 3),
            "violacao": round(viol, 6),
            "fsw_kHz": round(p["fsw"] / 1e3, 1),
            "ondulacao_pct": round(100 * p["ondulacao"], 1),
            "J_A_mm2": round(p["J"], 2),
            "L_uH": round(d["L"] * 1e6, 2),
            "n_Np_Ns": round(p["n"], 3) if self.top.isolado else "",
            "chave": p["chave"].part, "retificador": p["retificador"].part,
            "tj_chave_C": round(d["tj"]["chave"], 1), "tj_retificador_C": round(d["tj"]["retificador"], 1),
            "material": p["material"].nome,
        }
        for nome in ("indutor", "indutor_saida", "acoplado", "transformador"):
            if nome in mags:
                m = mags[nome]
                linha[f"{nome}_nucleo"] = m.nucleo
                linha[f"{nome}_espiras"] = "/".join(str(n) for n in m.espiras)
                linha[f"{nome}_B_pico_mT"] = round(m.b_pico * 1e3, 1)
                linha[f"{nome}_entreferro_mm"] = round(m.entreferro_mm, 3)
        for nome, b in bancos.items():
            linha[nome] = f"{b.n} x {b.part}" if b is not None else "indisponivel"
        for nome, valor in d["perdas_nominal"].items():
            linha[f"P_{nome}_W"] = round(valor, 4)
        return linha
