"""Perdas e restricoes de MOSFETs e diodos a partir dos dados de catalogo."""
import math


def _energia_coss(m, v):
    """Energia armazenada em Coss na tensao v.

    Supoe Coss proporcional a V^-1/2, logo Q(V) = Qref*sqrt(V/Vref) e
    E(V) = Q(V)*V/3.
    """
    return m.qoss_nC * 1e-9 * math.sqrt(v / m.vref_qoss_V) * v / 3


def perdas_chave(m, ch, f, cfg):
    """Perdas [W] de UM MOSFET operando como chave principal (comutacao dissipativa)."""
    rds = m.rds_on_mohm * 1e-3 * m.fator_rds_tj
    t_com = max(m.qgd_nC * 1e-9 / cfg["corrente_gate_A"], cfg["t_comutacao_min_ns"] * 1e-9)
    return {
        "conducao": ch.i_rms ** 2 * rds,
        "comutacao": 0.5 * ch.v_bloq * (ch.i_liga + ch.i_desliga) * t_com * f,
        "coss": _energia_coss(m, ch.v_bloq) * f,
        "gate": m.qg_nC * 1e-9 * m.vdrv_V * f,
    }


def perdas_retificador(dev, ret, f, cfg):
    """Perdas [W] de UM retificador: diodo ou MOSFET em retificacao sincrona."""
    if dev.tipo == "diodo":
        qc = dev.qc_nC * 1e-9 * math.sqrt(ret.v_bloq / dev.vref_qc_V)
        return {
            "conducao": dev.vf0_V * ret.i_med + dev.rd_mohm * 1e-3 * ret.i_rms ** 2,
            "capacitiva": 0.5 * qc * ret.v_bloq * f,
        }
    rds = dev.rds_on_mohm * 1e-3 * dev.fator_rds_tj
    # corrente tipica durante a conducao, que circula pelo diodo de corpo no tempo morto
    i_cond = ret.i_rms ** 2 / ret.i_med if ret.i_med > 0 else 0.0
    return {
        "conducao": ret.i_rms ** 2 * rds,
        "tempo_morto": dev.vsd_V * i_cond * 2 * cfg["tempo_morto_ns"] * 1e-9 * f,
        "recuperacao": dev.qrr_nC * 1e-9 * ret.v_bloq * f,
        "coss": _energia_coss(dev, ret.v_bloq) * f,
        "gate": dev.qg_nC * 1e-9 * dev.vdrv_V * f,
    }


def _tj_limite(dev, der):
    return min(der["tj_max_C"], dev.tj_max_C - 40.0)


def restricoes_chave(m, v_pico, i_pico, p, t_base, cfg, der):
    """Violacoes normalizadas (>0 = violada) de tensao, corrente e temperatura."""
    tj = t_base + p * (m.rth_jc_KW + cfg["rth_cs_KW"])
    return {
        "tensao": v_pico / (der["tensao_mosfet"] * m.vds_V) - 1,
        "corrente": i_pico / (der["corrente_mosfet"] * m.id_A) - 1,
        "temperatura": (tj - t_base) / (_tj_limite(m, der) - t_base) - 1,
    }, tj


def restricoes_retificador(dev, v_pico, i_med, i_pico, p, t_base, cfg, der):
    tj = t_base + p * (dev.rth_jc_KW + cfg["rth_cs_KW"])
    if dev.tipo == "diodo":
        g_v = v_pico / (der["tensao_diodo"] * dev.vrrm_V) - 1
        g_i = i_med / (der["corrente_diodo"] * dev.if_A) - 1
    else:
        g_v = v_pico / (der["tensao_mosfet"] * dev.vds_V) - 1
        g_i = i_pico / (der["corrente_mosfet"] * dev.id_A) - 1
    return {
        "tensao": g_v,
        "corrente": g_i,
        "temperatura": (tj - t_base) / (_tj_limite(dev, der) - t_base) - 1,
    }, tj
