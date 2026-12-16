"""Equacoes de regime permanente (CCM, componentes ideais) de cada topologia.

Cada classe traduz um ponto de operacao (Vin, Vout, Pout, fsw) nos esforcos
eletricos de cada componente. Os modelos de perdas, massa e volume ficam em
``modelos/`` e sao comuns a todas as topologias.

Convencoes:
  r  = ondulacao pico a pico da corrente do indutor / corrente media, em Vin
       nominal (define a indutancia);
  n  = Np/Ns (topologias isoladas);
  D  = razao ciclica de UMA chave.
Para acrescentar uma topologia: criar a classe, registra-la em TOPOLOGIAS e
adicionar a linha correspondente em data/topologias.csv.
"""
import math
from dataclasses import dataclass


@dataclass
class Indutor:
    """Indutor de filtro: corrente CC com ondulacao triangular."""
    L: float
    i_cc: float
    di_pp: float
    f: float          # frequencia da ondulacao (2*fsw em push-pull/ponte)

    @property
    def i_pico(self):
        return self.i_cc + self.di_pp / 2

    @property
    def i_ca_rms(self):
        return self.di_pp / math.sqrt(12)


@dataclass
class Acoplado:
    """Indutor acoplado do flyback: armazena energia, enrolamentos pulsados."""
    L: float            # indutancia de magnetizacao vista do primario
    i_pico: float       # pico da corrente de magnetizacao (primario)
    di_pp: float
    f: float
    enrolamentos: list  # [(espiras relativas ao primario, corrente eficaz)]


@dataclass
class Transformador:
    """Transformador sem armazenamento de energia (forward, push-pull, ponte)."""
    volt_seg: float     # V*s aplicados ao primario por semiciclo (delta_B = volt_seg/(Np*Ae))
    unipolar: bool      # True: fluxo so no 1o quadrante (forward)
    f: float
    enrolamentos: list  # [(espiras relativas ao primario, corrente eficaz)]


@dataclass
class Chaves:
    n: int              # numero de dispositivos identicos
    v_bloq: float       # tensao ideal de bloqueio
    i_rms: float
    i_liga: float       # corrente no instante de entrada em conducao
    i_desliga: float


@dataclass
class Retificadores:
    n: int
    v_bloq: float
    i_med: float
    i_rms: float


@dataclass
class BancoCapacitores:
    v: float            # tensao CC aplicada
    i_rms: float        # corrente eficaz de ondulacao
    c_min: float        # capacitancia para a ondulacao capacitiva admitida
    di: float           # degrau/ondulacao de corrente que passa pela ESR
    dv: float           # ondulacao pico a pico admitida


@dataclass
class PontoOperacao:
    d: float
    chaves: list
    retificadores: list
    c_entrada: BancoCapacitores
    c_saida: BancoCapacitores
    indutor: Indutor = None
    acoplado: Acoplado = None
    transformador: Transformador = None
    perdas_extra: float = 0.0   # ex.: energia de dispersao dissipada no grampeador
    sobretensao: bool = False   # True: aplica o fator de sobretensao as chaves

    # ADICAO DO SEPIC ISOLADO
    transformador: Transformador = None
    c_acoplamento: BancoCapacitores = None   # capacitor serie (SEPIC; C1a no Cuk)
    perdas_extra: float = 0.0
    # ADICAO DO CUK ISOLADO
    c_acoplamento_sec: BancoCapacitores = None   # capacitor serie do secundario (C1b, Cuk)
    indutor_saida: Indutor = None                # indutor de saida (L2, Cuk)

def _trap_rms(i_cc, di_pp, d):
    """Valor eficaz de um pulso trapezoidal de largura d (fracao do periodo)."""
    return math.sqrt(d * (i_cc ** 2 + di_pp ** 2 / 12))


class Topologia:
    nome = ""
    isolado = False
    tem_trafo = False        # transformador separado do indutor
    # ADICAO DO SEPIC ISOLADO
    dois_nucleos = False     # indutor e indutor acoplado em nucleos distintos (SEPIC)
    indutor_saida = False    # segundo indutor de filtro, em nucleo proprio (Cuk)
    
    d_max = 0.90             # limite de projeto (restricao)
    d_fisico = 0.98          # acima disto as equacoes deixam de valer
    

    def viavel(self, esp):
        """(True, '') se a topologia atende a especificacao em toda a faixa de Vin."""
        return True, ""

    def razao_ciclica(self, vin, vo, n):
        raise NotImplementedError

    def indutancia(self, esp, f, r, n):
        """Indutancia que produz a ondulacao relativa r em Vin nominal."""
        raise NotImplementedError

    def ponto(self, esp, vin, f, L, n, cfg):
        raise NotImplementedError


class Buck(Topologia):
    nome = "buck"

    def viavel(self, esp):
        if esp["vout"] >= esp["vin_min"] * self.d_max:
            return False, "buck exige Vout < Vin_min"
        return True, ""

    def razao_ciclica(self, vin, vo, n):
        return vo / vin

    def indutancia(self, esp, f, r, n):
        vo, io = esp["vout"], esp["pout"] / esp["vout"]
        return vo * (1 - vo / esp["vin_nom"]) / (r * io * f)

    def ponto(self, esp, vin, f, L, n, cfg):
        vo, io = esp["vout"], esp["pout"] / esp["vout"]
        d = vo / vin
        di = vo * (1 - d) / (L * f)
        i_ch = _trap_rms(io, di, d)
        i_ent = d * io
        return PontoOperacao(
            d=d,
            indutor=Indutor(L, io, di, f),
            chaves=[Chaves(1, vin, i_ch, io - di / 2, io + di / 2)],
            retificadores=[Retificadores(1, vin, (1 - d) * io, _trap_rms(io, di, 1 - d))],
            c_entrada=BancoCapacitores(vin, math.sqrt(max(i_ch ** 2 - i_ent ** 2, 0)),
                                       io * d * (1 - d) / (f * esp["dv_in"](vin)), io + di / 2, esp["dv_in"](vin)),
            c_saida=BancoCapacitores(vo, di / math.sqrt(12), di / (8 * f * esp["dv_out"]), di, esp["dv_out"]),
        )


class Boost(Topologia):
    nome = "boost"

    def viavel(self, esp):
        if esp["vout"] * (1 - 0.05) <= esp["vin_max"]:
            return False, "boost exige Vout > Vin_max"
        return True, ""

    def razao_ciclica(self, vin, vo, n):
        return 1 - vin / vo

    def indutancia(self, esp, f, r, n):
        vin = esp["vin_nom"]
        return vin * (1 - vin / esp["vout"]) / (r * (esp["pout"] / vin) * f)

    def ponto(self, esp, vin, f, L, n, cfg):
        vo, io = esp["vout"], esp["pout"] / esp["vout"]
        d = 1 - vin / vo
        il = esp["pout"] / vin
        di = vin * d / (L * f)
        i_ret = _trap_rms(il, di, 1 - d)
        return PontoOperacao(
            d=d,
            indutor=Indutor(L, il, di, f),
            chaves=[Chaves(1, vo, _trap_rms(il, di, d), il - di / 2, il + di / 2)],
            retificadores=[Retificadores(1, vo, io, i_ret)],
            c_entrada=BancoCapacitores(vin, di / math.sqrt(12), di / (8 * f * esp["dv_in"](vin)), di, esp["dv_in"](vin)),
            c_saida=BancoCapacitores(vo, math.sqrt(max(i_ret ** 2 - io ** 2, 0)),
                                     io * d / (f * esp["dv_out"]), il + di / 2, esp["dv_out"]),
        )


class BuckBoost(Topologia):
    nome = "buck_boost"

    def razao_ciclica(self, vin, vo, n):
        return vo / (vin + vo)

    def indutancia(self, esp, f, r, n):
        vin, vo = esp["vin_nom"], esp["vout"]
        d = vo / (vin + vo)
        il = (esp["pout"] / vo) / (1 - d)
        return vin * d / (r * il * f)

    def ponto(self, esp, vin, f, L, n, cfg):
        vo, io = esp["vout"], esp["pout"] / esp["vout"]
        d = vo / (vin + vo)
        il = io / (1 - d)
        di = vin * d / (L * f)
        i_ch = _trap_rms(il, di, d)
        i_ret = _trap_rms(il, di, 1 - d)
        i_ent = d * il
        return PontoOperacao(
            d=d,
            indutor=Indutor(L, il, di, f),
            chaves=[Chaves(1, vin + vo, i_ch, il - di / 2, il + di / 2)],
            retificadores=[Retificadores(1, vin + vo, io, i_ret)],
            c_entrada=BancoCapacitores(vin, math.sqrt(max(i_ch ** 2 - i_ent ** 2, 0)),
                                       i_ent * (1 - d) / (f * esp["dv_in"](vin)), il + di / 2, esp["dv_in"](vin)),
            c_saida=BancoCapacitores(vo, math.sqrt(max(i_ret ** 2 - io ** 2, 0)),
                                     io * d / (f * esp["dv_out"]), il + di / 2, esp["dv_out"]),
        )


class Flyback(Topologia):
    nome = "flyback"
    isolado = True
    d_max = 0.95

    def razao_ciclica(self, vin, vo, n):
        return n * vo / (vin + n * vo)

    def indutancia(self, esp, f, r, n):
        vin = esp["vin_nom"]
        d = self.razao_ciclica(vin, esp["vout"], n)
        im = esp["pout"] / (vin * d)
        return vin * d / (r * im * f)

    def ponto(self, esp, vin, f, L, n, cfg):
        vo, io = esp["vout"], esp["pout"] / esp["vout"]
        d = self.razao_ciclica(vin, vo, n)
        im = esp["pout"] / (vin * d)          # corrente de magnetizacao media (primario)
        di = vin * d / (L * f)
        i_pri = _trap_rms(im, di, d)
        i_sec = n * _trap_rms(im, di, 1 - d)
        i_ent = d * im
        i_pico = im + di / 2
        l_disp = cfg["indutancia_dispersao_pct"] / 100 * L
        return PontoOperacao(
            d=d,
            acoplado=Acoplado(L, i_pico, di, f, [(1.0, i_pri), (1 / n, i_sec)]),
            chaves=[Chaves(1, vin + n * vo, i_pri, im - di / 2, i_pico)],
            retificadores=[Retificadores(1, vo + vin / n, io, i_sec)],
            c_entrada=BancoCapacitores(vin, math.sqrt(max(i_pri ** 2 - i_ent ** 2, 0)),
                                       i_ent * (1 - d) / (f * esp["dv_in"](vin)), i_pico, esp["dv_in"](vin)),
            c_saida=BancoCapacitores(vo, math.sqrt(max(i_sec ** 2 - io ** 2, 0)),
                                     io * d / (f * esp["dv_out"]), n * i_pico, esp["dv_out"]),
            perdas_extra=0.5 * l_disp * i_pico ** 2 * f,
            sobretensao=True,
        )


class Forward(Topologia):
    """Forward de uma chave com enrolamento de desmagnetizacao 1:1 (D < 0,5)."""
    nome = "forward"
    isolado = True
    tem_trafo = True
    d_max = 0.45

    def razao_ciclica(self, vin, vo, n):
        return n * vo / vin

    def indutancia(self, esp, f, r, n):
        vo, io = esp["vout"], esp["pout"] / esp["vout"]
        d = self.razao_ciclica(esp["vin_nom"], vo, n)
        return vo * (1 - d) / (r * io * f)

    def ponto(self, esp, vin, f, L, n, cfg):
        vo, io = esp["vout"], esp["pout"] / esp["vout"]
        d = self.razao_ciclica(vin, vo, n)
        di = vo * max(1 - d, 0.0) / (L * f)
        i_sec = _trap_rms(io, di, d)
        i_pri = i_sec / n
        i_ent = d * io / n
        return PontoOperacao(
            d=d,
            indutor=Indutor(L, io, di, f),
            transformador=Transformador(n * vo / f, True, f, [(1.0, i_pri), (1 / n, i_sec)]),
            chaves=[Chaves(1, 2 * vin, i_pri, (io - di / 2) / n, (io + di / 2) / n)],
            retificadores=[Retificadores(1, vin / n, d * io, i_sec),
                           Retificadores(1, vin / n, (1 - d) * io, _trap_rms(io, di, max(1 - d, 0.0)))],
            c_entrada=BancoCapacitores(vin, math.sqrt(max(i_pri ** 2 - i_ent ** 2, 0)),
                                       i_ent * (1 - d) / (f * esp["dv_in"](vin)), (io + di / 2) / n, esp["dv_in"](vin)),
            c_saida=BancoCapacitores(vo, di / math.sqrt(12), di / (8 * f * esp["dv_out"]), di, esp["dv_out"]),
            sobretensao=True,
        )


class _DuploPulso(Topologia):
    """Base de push-pull e ponte completa: o filtro de saida ve 2*fsw."""
    isolado = True
    tem_trafo = True
    d_max = 0.45
    d_fisico = 0.49

    def razao_ciclica(self, vin, vo, n):
        return n * vo / (2 * vin)

    def indutancia(self, esp, f, r, n):
        vo, io = esp["vout"], esp["pout"] / esp["vout"]
        d = self.razao_ciclica(esp["vin_nom"], vo, n)
        return vo * (1 - 2 * d) / (r * io * 2 * f)

    def _comum(self, esp, vin, f, L, n):
        vo, io = esp["vout"], esp["pout"] / esp["vout"]
        d = self.razao_ciclica(vin, vo, n)
        di = vo * max(1 - 2 * d, 0.0) / (L * 2 * f)
        i_chave = _trap_rms(io, di, d) / n
        # cada diodo conduz Io durante D*T e Io/2 na roda livre (1-2D)*T
        i_ret = math.sqrt(d * (io ** 2 + di ** 2 / 12) + max(1 - 2 * d, 0.0) * io ** 2 / 4)
        i_ent = 2 * d * io / n
        i_ent_rms = math.sqrt(2) * i_chave
        c_ent = BancoCapacitores(vin, math.sqrt(max(i_ent_rms ** 2 - i_ent ** 2, 0)),
                                 i_ent * max(1 - 2 * d, 0.0) / (2 * f * esp["dv_in"](vin)),
                                 (io + di / 2) / n, esp["dv_in"](vin))
        c_sai = BancoCapacitores(vo, di / math.sqrt(12), di / (16 * f * esp["dv_out"]), di, esp["dv_out"])
        return vo, io, d, di, i_chave, i_ret, c_ent, c_sai


class PushPull(_DuploPulso):
    nome = "push_pull"

    def ponto(self, esp, vin, f, L, n, cfg):
        vo, io, d, di, i_chave, i_ret, c_ent, c_sai = self._comum(esp, vin, f, L, n)
        return PontoOperacao(
            d=d,
            indutor=Indutor(L, io, di, 2 * f),
            # dois meios-primarios e dois meios-secundarios
            transformador=Transformador(n * vo / (2 * f), False, f,
                                        [(1.0, i_chave), (1.0, i_chave), (1 / n, i_ret), (1 / n, i_ret)]),
            chaves=[Chaves(2, 2 * vin, i_chave, (io - di / 2) / n, (io + di / 2) / n)],
            retificadores=[Retificadores(2, 2 * vin / n, io / 2, i_ret)],
            c_entrada=c_ent, c_saida=c_sai, sobretensao=True,
        )


class PonteCompleta(_DuploPulso):
    """Ponte completa PWM com comutacao dissipativa e retificador em tomada central."""
    nome = "ponte_completa"

    def ponto(self, esp, vin, f, L, n, cfg):
        vo, io, d, di, i_chave, i_ret, c_ent, c_sai = self._comum(esp, vin, f, L, n)
        return PontoOperacao(
            d=d,
            indutor=Indutor(L, io, di, 2 * f),
            transformador=Transformador(n * vo / (2 * f), False, f,
                                        [(1.0, math.sqrt(2) * i_chave), (1 / n, i_ret), (1 / n, i_ret)]),
            chaves=[Chaves(4, vin, i_chave, (io - di / 2) / n, (io + di / 2) / n)],
            retificadores=[Retificadores(2, 2 * vin / n, io / 2, i_ret)],
            c_entrada=c_ent, c_saida=c_sai,
        )

# ADICAO DO SEPIC ISOLADO
class SepicIsolado(Topologia):
    """SEPIC isolado: indutor de entrada L1, capacitor serie C1 e indutor acoplado (Lm)."""
    nome = "sepic_isolado"
    isolado = True
    dois_nucleos = True
    d_max = 0.90

    def razao_ciclica(self, vin, vo, n):
        return n * vo / (vin + n * vo)

    def indutancia(self, esp, f, r, n):
        """L1 para a ondulacao r da corrente de entrada em Vin nominal."""
        vin = esp["vin_nom"]
        d = self.razao_ciclica(vin, esp["vout"], n)
        return vin * d / (r * (esp["pout"] / vin) * f)

    def ponto(self, esp, vin, f, L, n, cfg):
        vo, io = esp["vout"], esp["pout"] / esp["vout"]
        d = self.razao_ciclica(vin, vo, n)
        # Lm com a mesma ondulacao relativa de L1 em Vin nominal: Lm/L1 = I_L1/I_Lm = n*Vo/Vin_nom
        lm = L * n * vo / esp["vin_nom"]
        i1 = esp["pout"] / vin                # corrente media de L1 (entrada)
        im = io / n                           # corrente de magnetizacao media (primario)
        di1 = vin * d / (L * f)
        dim = vin * d / (lm * f)              # C1 fica carregado com Vin
        i_soma, di_soma = i1 + im, di1 + dim  # chave (D*T) e secundario refletido ((1-D)*T)
        i_pico = i_soma + di_soma / 2
        i_ch = _trap_rms(i_soma, di_soma, d)
        i_sec = n * _trap_rms(i_soma, di_soma, 1 - d)
        # C1 (e o primario): -I_Lm durante D*T, +I_L1 durante (1-D)*T
        i_c1 = math.sqrt(d * (im ** 2 + dim ** 2 / 12) + (1 - d) * (i1 ** 2 + di1 ** 2 / 12))
        dv_c1 = cfg.get("ondulacao_c_acoplamento_pct", 5.0) / 100 * vin
        l_disp = cfg["indutancia_dispersao_pct"] / 100 * lm
        return PontoOperacao(
            d=d,
            indutor=Indutor(L, i1, di1, f),
            acoplado=Acoplado(lm, im + dim / 2, dim, f, [(1.0, i_c1), (1 / n, i_sec)]),
            chaves=[Chaves(1, vin + n * vo, i_ch, i_soma - di_soma / 2, i_pico)],
            retificadores=[Retificadores(1, vo + vin / n, io, i_sec)],
            # corrente de entrada continua, como no boost
            c_entrada=BancoCapacitores(vin, di1 / math.sqrt(12), di1 / (8 * f * esp["dv_in"](vin)),
                                       di1, esp["dv_in"](vin)),
            c_saida=BancoCapacitores(vo, math.sqrt(max(i_sec ** 2 - io ** 2, 0)),
                                     io * d / (f * esp["dv_out"]), n * i_pico, esp["dv_out"]),
            c_acoplamento=BancoCapacitores(vin, i_c1, im * d / (f * dv_c1), i_pico, dv_c1),
            perdas_extra=0.5 * l_disp * i_pico ** 2 * f,
            sobretensao=True,
        )


# ADICAO DO CUK ISOLADO
class CukIsolado(Topologia):
    """Cuk isolado: L1 de entrada, C1a (primario), transformador, C1b (secundario) e L2 de saida.

    O transformador nao armazena energia (fluxo CA de media nula, imposta pelos
    capacitores serie); a indutancia de magnetizacao e suposta grande.
    """
    nome = "cuk_isolado"
    isolado = True
    tem_trafo = True
    indutor_saida = True
    d_max = 0.90

    def razao_ciclica(self, vin, vo, n):
        return n * vo / (vin + n * vo)

    def indutancia(self, esp, f, r, n):
        """L1 para a ondulacao r da corrente de entrada em Vin nominal."""
        vin = esp["vin_nom"]
        d = self.razao_ciclica(vin, esp["vout"], n)
        return vin * d / (r * (esp["pout"] / vin) * f)

    def ponto(self, esp, vin, f, L, n, cfg):
        vo, io = esp["vout"], esp["pout"] / esp["vout"]
        d = self.razao_ciclica(vin, vo, n)
        # L2 com a mesma ondulacao relativa de L1 no ponto nominal: L2 = L1*Vo_nom/(n*Vin_nom)
        l2 = L * esp.get("vout_nom", vo) / (n * esp["vin_nom"])
        i1 = esp["pout"] / vin                # corrente media de L1 (entrada)
        di1 = vin * d / (L * f)
        di2 = vin * d / (n * l2 * f)          # tensao em L2 durante D*T = Vin/n
        i_soma, di_soma = i1 + io / n, di1 + di2 / n   # chave (D*T), referida ao primario
        i_pico = i_soma + di_soma / 2
        i_ch = _trap_rms(i_soma, di_soma, d)
        i_dio = n * _trap_rms(i_soma, di_soma, 1 - d)
        # C1a (e o primario): -I_L2/n durante D*T, +I_L1 durante (1-D)*T; C1b = n * C1a
        i_c1a = math.sqrt(d * ((io / n) ** 2 + (di2 / n) ** 2 / 12) + (1 - d) * (i1 ** 2 + di1 ** 2 / 12))
        pct = cfg.get("ondulacao_c_acoplamento_pct", 5.0) / 100
        dv_c1a, dv_c1b = pct * vin, pct * vo
        return PontoOperacao(
            d=d,
            indutor=Indutor(L, i1, di1, f),
            indutor_saida=Indutor(l2, io, di2, f),
            transformador=Transformador(vin * d / f, False, f, [(1.0, i_c1a), (1 / n, n * i_c1a)]),
            chaves=[Chaves(1, vin + n * vo, i_ch, i_soma - di_soma / 2, i_pico)],
            retificadores=[Retificadores(1, vo + vin / n, io, i_dio)],
            # correntes de entrada e de saida continuas
            c_entrada=BancoCapacitores(vin, di1 / math.sqrt(12), di1 / (8 * f * esp["dv_in"](vin)),
                                       di1, esp["dv_in"](vin)),
            c_saida=BancoCapacitores(vo, di2 / math.sqrt(12), di2 / (8 * f * esp["dv_out"]),
                                     di2, esp["dv_out"]),
            c_acoplamento=BancoCapacitores(vin, i_c1a, (io / n) * d / (f * dv_c1a), i_pico, dv_c1a),
            c_acoplamento_sec=BancoCapacitores(vo, n * i_c1a, io * d / (f * dv_c1b), n * i_pico, dv_c1b),
            sobretensao=True,
        )


TOPOLOGIAS = {cls.nome: cls for cls in (Buck, Boost, BuckBoost, Flyback, Forward, PushPull, PonteCompleta,
                                        SepicIsolado, CukIsolado)}
