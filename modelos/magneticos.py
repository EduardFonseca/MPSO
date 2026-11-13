"""Projeto e perdas de indutores e transformadores em nucleos de ferrite.

Simplificacoes assumidas (ver PDF de explicacao):
  - perdas no nucleo pelo ajuste de Steinmetz do fabricante, com a amplitude
    CA de fluxo e a frequencia fundamental (forma de onda nao senoidal nao e
    corrigida);
  - cobre com fio litz: efeito pelicular no fio elementar, sem efeito de
    proximidade;
  - elevacao de temperatura por resistencia termica empirica do nucleo;
  - entreferro ideal (sem espraiamento).
"""
import math
from dataclasses import dataclass, field

MU0 = 4e-7 * math.pi
RHO_CU_20C = 1.724e-8      # ohm.m
ALFA_CU = 0.00393          # 1/K
DENS_CU = 8.96e-3          # g/mm3


@dataclass
class ProjetoMagnetico:
    nucleo: str
    material: str
    espiras: list               # espiras de cada enrolamento
    entreferro_mm: float
    massa_g: float
    volume_mm3: float
    rth_KW: float
    perdas_nucleo: list = field(default_factory=list)   # por ponto de operacao
    perdas_cobre: list = field(default_factory=list)
    b_pico: float = 0.0
    violacoes: dict = field(default_factory=dict)

    def perdas(self, k):
        return self.perdas_nucleo[k] + self.perdas_cobre[k]


def perdas_volumetricas(material, f, b_ca, temp_C=100.0):
    """Perdas no nucleo [W/m3] para fluxo CA de pico b_ca [T] na frequencia f [Hz].

    Ajuste Ferroxcube: Pv = Cm * f^x * B^y * (ct0 - ct1*T + ct2*T^2), em mW/cm3.
    Fora das faixas tabeladas usa-se a faixa mais proxima (extrapolacao).
    """
    faixa = material.faixas[0]
    for fx in material.faixas:
        if f >= fx.f_min_Hz:
            faixa = fx
    ct = faixa.ct0 - faixa.ct1 * temp_C + faixa.ct2 * temp_C ** 2
    return faixa.cm * f ** faixa.x * b_ca ** faixa.y * ct * 1e3


def fator_pelicular(d_fio_mm, f, temp_C):
    """Rca/Rcc de um fio redondo isolado (aproximacao para d ate alguns delta)."""
    rho = RHO_CU_20C * (1 + ALFA_CU * (temp_C - 20))
    delta = math.sqrt(rho / (math.pi * f * MU0))
    x4 = (d_fio_mm * 1e-3 / delta) ** 4
    return 1 + x4 / (48 + 0.8 * x4)


def _rth_nucleo(nucleo):
    """Resistencia termica empirica [K/W] em funcao do volume efetivo [cm3]."""
    return 53.0 * (nucleo.ve_mm3 * 1e-3) ** -0.54


def _base(nucleo, material, espiras, areas_mm2, entreferro, cfg, preenchimento):
    """Massa, volume e ocupacao da janela comuns a indutores e transformadores."""
    cobre_mm2 = sum(n * a for n, a in zip(espiras, areas_mm2))
    proj = ProjetoMagnetico(
        nucleo=nucleo.nome, material=material.nome, espiras=list(espiras),
        entreferro_mm=entreferro * 1e3,
        massa_g=nucleo.massa_g + cobre_mm2 * nucleo.mlt_mm * DENS_CU,
        volume_mm3=nucleo.caixa_c_mm * nucleo.caixa_l_mm * nucleo.caixa_a_mm,
        rth_KW=_rth_nucleo(nucleo),
    )
    proj.violacoes["janela"] = cobre_mm2 / (preenchimento * nucleo.aw_mm2) - 1
    return proj


def _resistencia(n, area_mm2, nucleo, temp_C):
    rho = RHO_CU_20C * (1 + ALFA_CU * (temp_C - 20))
    return rho * n * nucleo.mlt_mm * 1e-3 / (area_mm2 * 1e-6)


def _fechar(proj, t_base, der):
    p_max = max(proj.perdas(k) for k in range(len(proj.perdas_nucleo)))
    temp = t_base + p_max * proj.rth_KW
    proj.violacoes["temperatura"] = (temp - t_base) / (der["temp_max_magnetico_C"] - t_base) - 1
    return proj


def projetar_indutor(nucleo, material, pontos, J, t_base, cfg, der):
    """Indutor CC com entreferro. ``pontos`` = lista de Indutor (um por Vin)."""
    ae = nucleo.ae_mm2 * 1e-6
    L = pontos[0].L
    b_max = cfg["fator_saturacao"] * material.bsat
    i_pico = max(p.i_pico for p in pontos)
    i_rms = max(math.hypot(p.i_cc, p.i_ca_rms) for p in pontos)
    n = max(1, math.ceil(L * i_pico / (b_max * ae)))
    area = i_rms / J
    entreferro = max(0.0, MU0 * n ** 2 * ae / L - nucleo.le_mm * 1e-3 / material.mu_i)
    proj = _base(nucleo, material, [n], [area], entreferro, cfg, cfg["preenchimento_indutor"])
    proj.b_pico = L * i_pico / (n * ae)
    r_cc = _resistencia(n, area, nucleo, cfg["temp_cobre_C"])
    ve = nucleo.ve_mm3 * 1e-9
    for p in pontos:
        b_ca = L * p.di_pp / (2 * n * ae)
        fr = fator_pelicular(cfg["diametro_fio_mm"], p.f, cfg["temp_cobre_C"])
        proj.perdas_nucleo.append(perdas_volumetricas(material, p.f, b_ca) * ve)
        proj.perdas_cobre.append(r_cc * (p.i_cc ** 2 + fr * p.i_ca_rms ** 2))
    return _fechar(proj, t_base, der)


def projetar_acoplado(nucleo, material, pontos, J, t_base, cfg, der):
    """Indutor acoplado do flyback. ``pontos`` = lista de Acoplado."""
    ae = nucleo.ae_mm2 * 1e-6
    L = pontos[0].L
    b_max = cfg["fator_saturacao"] * material.bsat
    i_pico = max(p.i_pico for p in pontos)
    n_pri = max(1, math.ceil(L * i_pico / (b_max * ae)))
    # espiras inteiras: arredonda o secundario para cima e reajusta o primario,
    # o que mantem B abaixo do limite e a relacao o mais perto possivel de n
    rel_sec = pontos[0].enrolamentos[1][0]
    n_sec = max(1, math.ceil(n_pri * rel_sec - 1e-9))
    n_pri = max(n_pri, round(n_sec / rel_sec))
    espiras = [n_pri, n_sec]
    i_rms = [max(p.enrolamentos[k][1] for p in pontos) for k in range(2)]
    areas = [i / J for i in i_rms]
    entreferro = max(0.0, MU0 * n_pri ** 2 * ae / L - nucleo.le_mm * 1e-3 / material.mu_i)
    proj = _base(nucleo, material, espiras, areas, entreferro, cfg, cfg["preenchimento_trafo"])
    proj.b_pico = L * i_pico / (n_pri * ae)
    r_cc = [_resistencia(n, a, nucleo, cfg["temp_cobre_C"]) for n, a in zip(espiras, areas)]
    ve = nucleo.ve_mm3 * 1e-9
    for p in pontos:
        b_ca = L * p.di_pp / (2 * n_pri * ae)
        fr = fator_pelicular(cfg["diametro_fio_mm"], p.f, cfg["temp_cobre_C"])
        proj.perdas_nucleo.append(perdas_volumetricas(material, p.f, b_ca) * ve)
        proj.perdas_cobre.append(sum(fr * r * p.enrolamentos[k][1] ** 2 for k, r in enumerate(r_cc)))
    return _fechar(proj, t_base, der)


def projetar_transformador(nucleo, material, pontos, b_alvo, J, t_base, cfg, der):
    """Transformador. ``b_alvo`` = densidade de fluxo CA de pico desejada [T]."""
    ae = nucleo.ae_mm2 * 1e-6
    volt_seg = max(p.volt_seg for p in pontos)
    relacoes = [rel for rel, _ in pontos[0].enrolamentos]
    n_pri = max(1, math.ceil(volt_seg / (2 * b_alvo * ae)))
    # espiras inteiras: arredonda para cima o enrolamento de menos espiras e
    # reajusta o primario, mantendo B <= b_alvo e a relacao perto de n
    rel_min = min(relacoes)
    n_min = max(1, math.ceil(n_pri * rel_min - 1e-9))
    n_pri = max(n_pri, round(n_min / rel_min))
    espiras = [max(1, round(n_pri * rel)) for rel in relacoes]
    i_rms = [max(p.enrolamentos[k][1] for p in pontos) for k in range(len(relacoes))]
    areas = [i / J for i in i_rms]
    proj = _base(nucleo, material, espiras, areas, 0.0, cfg, cfg["preenchimento_trafo"])
    delta_b = volt_seg / (n_pri * ae)
    proj.b_pico = delta_b if pontos[0].unipolar else delta_b / 2
    proj.violacoes["saturacao"] = proj.b_pico / (cfg["fator_saturacao"] * material.bsat) - 1
    r_cc = [_resistencia(n, a, nucleo, cfg["temp_cobre_C"]) for n, a in zip(espiras, areas)]
    ve = nucleo.ve_mm3 * 1e-9
    for p in pontos:
        b_ca = p.volt_seg / (2 * n_pri * ae)
        fr = fator_pelicular(cfg["diametro_fio_mm"], p.f, cfg["temp_cobre_C"])
        proj.perdas_nucleo.append(perdas_volumetricas(material, p.f, b_ca) * ve)
        proj.perdas_cobre.append(sum(fr * r * p.enrolamentos[k][1] ** 2 for k, r in enumerate(r_cc)))
    return _fechar(proj, t_base, der)
