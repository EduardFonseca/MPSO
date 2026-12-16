"""Gera data/nucleos.csv a partir das dimensoes dos datasheets Ferroxcube.

Ae, le, Ve e massa sao copiados dos datasheets (ferroxcube.com/upload/media/
product/file/Pr_ds/<nucleo>.pdf). A area de janela (Aw), o comprimento medio
da espira (MLT) e a caixa envolvente NAO constam do datasheet do nucleo: sao
derivados aqui das dimensoes nominais, e por isso valem para a janela do
nucleo (sem carretel). O fator de preenchimento do config deve refletir isso.

Uso:  python ferramentas/gerar_nucleos.py
"""
import csv
import math
from pathlib import Path

SAIDA = Path(__file__).resolve().parents[1] / "data" / "nucleos.csv"

# ETD (meio nucleo): A largura, B espessura, D2 largura interna, D3 diametro
# da perna central, E meia altura, F meia altura da janela. Massa por peca.
ETD = [
    ("ETD29/16/10", 76.0, 72.0, 5470, 14, 30.6, 9.8, 22.0, 9.8, 15.8, 11.0),
    ("ETD34/17/11", 97.1, 78.6, 7640, 20, 35.0, 11.1, 25.6, 11.1, 17.3, 11.8),
    ("ETD39/20/13", 125, 92.2, 11500, 30, 40.0, 12.8, 29.3, 12.8, 19.8, 14.2),
    ("ETD44/22/15", 173, 103, 17800, 47, 45.0, 15.2, 32.5, 15.2, 22.3, 16.1),
    ("ETD49/25/16", 211, 114, 24000, 62, 49.8, 16.7, 36.1, 16.7, 24.7, 17.7),
    ("ETD54/28/19", 280, 127, 35500, 90, 54.5, 18.9, 41.2, 18.9, 27.6, 20.2),
    ("ETD59/31/22", 368, 139, 51500, 130, 59.8, 21.65, 44.7, 21.65, 31.0, 22.5),
]

# E (meio nucleo): A largura, B largura interna, C perna central, D meia
# altura, E meia altura da janela, F espessura. Massa por peca.
E = [
    ("E32/16/9", 83, 74, 6180, 16, 32.0, 22.7, 9.5, 16.4, 11.2, 9.5),
    ("E42/21/15", 178, 97, 17300, 44, 43.0, 29.5, 12.2, 21.0, 14.8, 15.2),
    ("E42/21/20", 233, 97, 22700, 56, 43.0, 29.5, 12.2, 21.0, 14.8, 20.0),
    ("E55/28/21", 353, 124, 44000, 108, 56.2, 37.5, 17.2, 27.5, 18.5, 21.0),
    ("E65/32/27", 540, 147, 79000, 205, 65.0, 44.2, 20.0, 32.8, 22.2, 27.4),
    ("E71/33/32", 683, 149, 102000, 206, 70.5, 48.0, 22.0, 33.2, 21.9, 32.0),
    ("E80/38/20", 392, 184, 72300, 180, 80.0, 59.1, 19.8, 38.1, 28.2, 19.8),
    # planar (par E-E): janela baixa, pensado para enrolamentos em PCI
    ("E64/10/50", 519, 79.9, 40700, 100, 64.0, 53.8, 10.2, 10.2, 5.1, 50.8),
]

# EFD (meio nucleo): A largura, C espessura, E largura interna, F largura da
# perna central, G espessura da perna central, H1 meia altura, H2 meia altura
# da janela. Massa por peca.
EFD = [
    ("EFD20/10/7", 31, 47, 1460, 3.5, 20.0, 6.65, 15.4, 8.9, 3.6, 10.0, 7.7),
    ("EFD25/13/9", 58, 57, 3300, 8, 25.0, 9.1, 18.7, 11.4, 5.2, 12.5, 9.3),
    ("EFD30/15/9", 69, 68, 4700, 12, 30.0, 9.1, 22.4, 14.6, 4.9, 15.0, 11.2),
]

# PQ (conjunto): A comprimento, B largura, D2 diametro interno, D3 perna
# central, H1 altura total, H2 altura da janela. Massa por conjunto.
PQ = [
    ("PQ20/20", 62.6, 45.7, 2850, 16, 21.3, 14.0, 18.0, 8.8, 20.2, 14.3),
    ("PQ26/25", 120, 54.3, 6530, 36, 27.3, 19.0, 22.5, 12.0, 24.7, 16.1),
    ("PQ32/30", 167, 74.7, 12500, 57, 33.0, 22.0, 27.5, 13.5, 30.3, 21.3),
    ("PQ35/35", 190, 86.1, 16300, 73, 36.1, 26.0, 32.0, 14.4, 34.7, 25.0),
    ("PQ40/40", 201, 102, 20500, 97, 41.5, 28.0, 37.0, 14.9, 39.8, 29.5),
    ("PQ50/50", 328, 113, 37100, 195, 51.0, 32.0, 44.0, 20.0, 50.0, 36.1),
]

# RM (conjunto): A lado, D2 diametro interno, D3 perna central, H1 altura
# total, H2 altura da janela. Massa por conjunto.
RM = [
    ("RM8/I", 63, 38.4, 2440, 13, 19.7, 17.0, 8.55, 16.4, 10.8),
    ("RM10/I", 96.6, 44.6, 4310, 22, 24.7, 21.2, 10.9, 18.6, 12.4),
    ("RM12/I", 146, 56.6, 8340, 46, 29.8, 25.0, 12.8, 24.5, 16.8),
    ("RM14/I", 198, 70, 13900, 69, 34.7, 29.0, 15.0, 30.1, 20.8),
]

# ===========================================================================
# Acrescimos de 2026-12 (coleta nos datasheets; URL de cada nucleo no comentario e em FONTE)
# ===========================================================================
#
# Todos os valores foram transcritos dos PDFs indicados no comentario de cada tupla
# (Ae [mm2], le [mm], Ve [mm3], massa [g] e dimensoes nominais [mm]). Quando o datasheet
# so traz valor minimo ou maximo de uma dimensao, isso esta dito no comentario.
# Verificacao feita na coleta: Ae*le/Ve fica entre 0.99 e 1.01 para todos, exceto
# ELP102/20/38+I (0.956: inconsistencia do proprio datasheet TDK, l/A = 0.227 confere com
# le/Ae, o Ve publicado parece alto ~4.6%).
#
# Fontes: Ferroxcube Pr_ds (ferroxcube.com/upload/media/product/file/Pr_ds/...) e
# TDK/EPCOS (tdk-electronics.tdk.com/inf/80/db/fer/...). Os PDFs TDK de aneis e ELP
# baixados trazem aviso de descontinuacao de alguns codigos (data 2026-12-04); a
# geometria continua valida, mas a disponibilidade deve ser conferida.
#
# Nucleos geometricamente identicos entre fabricantes NAO foram duplicados:
# - E planar Ferroxcube E18/4/10, E22/6/16, E32/6/20, E38/8/25, E43/10/28, E58/11/38 e
#   E64/10/50 = TDK ELP 18/4/10 ... ELP 64/10/50 (mesmas cotas IEC 62317-9). Mantido o
#   par E-E da Ferroxcube; da TDK so entraram as combinacoes E + placa I (lista E_PLT) e
#   o ELP 102/20/38, que a Ferroxcube nao tem.
# - Aneis: Ferroxcube TX/TN nao disponiveis no padrao de URL Pr_ds (paginas HTML), por
#   isso todos os toroides sao TDK (R ...).
# Deixados de fora de proposito: E100/60/28, U93/76/16, U100/57/25, U126/91/20 e
# PM114/93 (> 0.8 kg por conjunto, acima da faixa pedida); EQ13, EP7, EP10, EP13,
# EFD15/8/5, ELP 14/3.5/5 e ELP18+I (Ve < 1000 mm3). Pequenos mantidos como excecao:
# E18/4/10 (960 mm3) e EP17 (999 mm3).
# EP17 e EP20: massa publicada / (Ve x 4.8 g/cm3) = 2.5 e 1.7; e coerente com o formato
# EP (parede traseira macica, Ve pequeno frente ao volume fisico), valores mantidos como
# publicados.
#
# Massa: por meio nucleo (peca) em E, ETD, EFD, ER, EQ, EC; por peca em U (o conjunto
# U+U tem 2 pecas; Ae, le, Ve sao do conjunto); por conjunto em PQ, RM, EP, P, PM, E_PLT;
# por peca em TOROIDE.
# EQ: o datasheet Ferroxcube (formato 2021) nao informa massa. Massa ESTIMADA =
# Ve x 5.83 g/cm3 / 2, onde 5.83 g/cm3 e a razao massa_conjunto/Ve media dos ER
# planares Ferroxcube (ER32/6/25 5.93, ER51/10/38 5.79, ER64/13/51 5.78), que tem a mesma
# topologia (perna redonda, perfil baixo). Usar 4.8 g/cm3 (densidade) subestima a massa,
# porque Ve < volume fisico.

# ---------------------------------------------------------------------------
# Familias ja suportadas: mesmas tuplas de gerar_nucleos.py (acrescentar as listas
# existentes: E += E_NOVOS, PQ += PQ_NOVOS, RM += RM_NOVOS). ETD e EFD: a Ferroxcube
# nao tem outros tamanhos alem dos ja listados; nada novo.
# ---------------------------------------------------------------------------

# E (meio nucleo): A largura, B largura interna, C perna central, D meia altura,
# E meia altura da janela, F espessura. Massa por peca. Planares (E18, E22, E32, E38,
# E43, E58, ELP102) usam a mesma tupla, como o E64/10/50 existente.
E_NOVOS = [
    ('E18/4/10', 39.3, 24.3, 960, 2.4, 18, 14, 4, 4, 2, 10),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E18_4_10.pdf | planar; massa = 4.8 g/set do TDK ELP 18/4/10 (mesma geometria) / 2: https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_18_4_10.pdf
    ('E19/8/9', 41.3, 39.9, 1650, 4, 19.05, 14.33, 4.75, 8.05, 5.69, 8.71),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E19_8_9.pdf
    ('E20/10/6', 32, 46, 1490, 3.7, 20, 14.1, 5.9, 10.2, 7, 5.9),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E20_10_6.pdf
    ('E22/6/16', 78.3, 32.5, 2550, 6.5, 21.8, 16.8, 5, 5.7, 3.2, 15.8),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E22_6_16.pdf | planar; = TDK ELP 22/6/16
    ('E25/10/6', 39.5, 49, 1930, 4.8, 25.4, 18.8, 6.35, 9.65, 6.4, 6.35),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E25_10_6.pdf | B e E so com valor minimo no datasheet
    ('E25/13/7', 52, 58, 2990, 8, 25, 17.5, 7.5, 12.8, 8.7, 7.5),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E25_13_7.pdf
    ('E30/15/7', 60, 67, 4000, 11, 30.8, 19.5, 7.2, 15, 9.7, 7.3),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E30_15_7.pdf
    ('E32/6/20', 130, 41.4, 5380, 13, 31.75, 25.4, 6.35, 6.35, 3.18, 20.32),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E32_6_20.pdf | planar; B nominal do TDK ELP 32/6/20 (Ferroxcube so da min 24.9): https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_32_6_20.pdf
    ('E34/14/9', 80.7, 69.3, 5590, 14, 34.3, 25.5, 9.3, 14.1, 9.8, 9.3),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E34_14_9.pdf | B so com valor minimo
    ('E38/8/25', 194, 52.4, 10200, 25, 38.1, 30.8, 7.6, 8.26, 4.45, 25.4),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E38_8_25.pdf | planar; B nominal do TDK ELP 38/8/25 (Ferroxcube min 30.23): https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_38_8_25.pdf
    ('E41/17/12', 149, 77, 11500, 30, 40.6, 28.6, 12.45, 16.6, 10.4, 12.4),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E41_17_12.pdf | B e E so com valor minimo
    ('E43/10/28', 229, 61.1, 13900, 35, 43.2, 35.4, 8.1, 9.5, 5.4, 27.9),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E43_10_28.pdf | planar; B nominal do TDK ELP 43/10/28 (Ferroxcube min 34.7): https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_43_10_28.pdf
    ('E47/20/16', 234, 88.9, 20800, 53, 46.9, 32.4, 15.6, 19.6, 12.1, 15.6),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E47_20_16.pdf | E so com valor minimo
    ('E55/28/25', 420, 123, 52000, 130, 56.2, 37.5, 17.2, 27.5, 18.5, 25),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E55_28_25.pdf
    ('E56/24/19', 337, 107, 36000, 90, 56.1, 38.1, 18.8, 23.6, 14.6, 18.8),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E56_24_19.pdf | B so com valor minimo
    ('E58/11/38', 308, 80.6, 24600, 62, 58.4, 51.1, 8.1, 10.5, 6.5, 38.1),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E58_11_38.pdf | planar; B nominal do TDK ELP 58/11/38 (Ferroxcube min 50.0): https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_58_11_38.pdf
    ('ELP102/20/38', 538, 147.6, 79410, 202.5, 102, 86, 14, 20.3, 13.3, 37.5),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_102_20_38.pdf | TDK, planar par E-E; massa = 405 g/set / 2; dimensoes lidas do desenho; datasheet marca produtos em descontinuacao (2026-12)
]

# PQ (conjunto): A comprimento, B largura, D2 diametro interno, D3 perna central,
# H1 altura total, H2 altura da janela. Massa por conjunto.
PQ_NOVOS = [
    ('PQ20/16', 61.9, 37.6, 2330, 13, 21.3, 14, 18, 8.8, 16.2, 10.3),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PQ20_16.pdf
    ('PQ26/20', 121, 45, 5470, 30, 27.3, 19, 22.5, 12, 20.2, 11.5),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PQ26_20.pdf
    ('PQ32/20', 169, 55.9, 9440, 43, 33, 22, 27.5, 13.5, 20.6, 11.5),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PQ32_20.pdf
    ('PQ50/35', 329, 84.4, 27800, 155.3, 51, 32, 44, 20, 35, 21.1),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PQ50_35.pdf
]

# RM (conjunto): A lado, D2 diametro interno, D3 perna central, H1 altura total,
# H2 altura da janela. Massa por conjunto.
RM_NOVOS = [
    ('RM8', 52, 35.5, 1850, 11, 19.7, 17, 8.55, 16.4, 10.8),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/RM8.pdf | com furo central (diferente do RM8/I)
    ('RM8/ILP', 64.9, 28.7, 1860, 10, 19.7, 17, 8.55, 11.6, 5.9),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/RM8_ILP.pdf | baixo perfil
    ('RM10/ILP', 99.1, 33.9, 3360, 17, 24.7, 21.2, 10.9, 13, 6.7),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/RM10_ILP.pdf | baixo perfil
    ('RM12/ILP', 148, 42, 6200, 35, 29.8, 25, 12.8, 16.8, 9),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/RM12_ILP.pdf | baixo perfil
    ('RM14/ILP', 201, 50.9, 10230, 55, 34.7, 29, 15, 20.5, 11.1),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/RM14_ILP.pdf | baixo perfil
]

# ---------------------------------------------------------------------------
# Familias novas
# ---------------------------------------------------------------------------

# ER (meio nucleo) - MESMA tupla e MESMAS formulas do ETD:
#   (nome, ae, le, ve, m, a, b, d2, d3, e, f)
#   a = A largura total; b = B espessura (profundidade); d2 = D2 largura interna
#   (diametro da janela); d3 = D3 diametro da perna central; e = E meia altura;
#   f = F meia altura da janela. Massa por peca.
#   ER planares (ER32/6/25, ER51/10/38, ER64/13/51): o datasheet nao tem D2; a largura
#   interna e a letra C (vai em d2) e a profundidade e a letra B (vai em b).
# Formulas (iguais ao ETD):
#   w = (d2 - d3) / 2
#   Aw = w * 2 * f
#   MLT = pi * (d2 + d3) / 2
#   caixa = (a, max(b, d2), 2 * e)
ER = [
    ('ER28/14/11', 81.4, 64, 5260, 14, 28.55, 11.4, 21.75, 9.9, 14, 9.75),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER28_14_11.pdf
    ('ER32/6/25', 141, 38.2, 5400, 16, 32.1, 25.4, 27.2, 12.4, 6, 2.9),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER32_6_25.pdf | planar; d2 = letra C do datasheet, b = letra B (profundidade)
    ('ER35/21/11', 107, 90.8, 9710, 23, 35, 11.4, 26.15, 11.3, 20.7, 14.75),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER35_21_11.pdf
    ('ER40/22/13', 149, 98, 14600, 37, 40, 13.4, 29.6, 13.3, 22.4, 15.45),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER40_22_13.pdf
    ('ER42/22/15', 170, 99, 16800, 42, 42, 15, 30.4, 15, 21.8, 15.6),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER42_22_15.pdf
    ('ER48/21/21', 255, 100, 25500, 64, 48, 21, 38, 18, 21.2, 14.7),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER48_21_21.pdf
    ('ER51/10/38', 351, 73.5, 25800, 74.7, 51, 38.1, 41.8, 20, 10.16, 4.95),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER51_10_38.pdf | planar; d2 = letra C, b = letra B
    ('ER54/18/18', 250, 91.8, 23000, 61, 53.5, 17.95, 40.65, 17.9, 18.3, 11.1),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER54_18_18.pdf
    ('ER64/13/51', 566, 93, 52600, 152, 64, 50.8, 53.5, 25.4, 12.7, 6.25),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER64_13_51.pdf | planar; d2 = letra C, b = letra B
]

# EQ (meio nucleo) - mesma tupla e formulas do ETD/ER:
#   a = A; b = B (profundidade); d2 = D2 (diametro do arco interno das pernas
#   externas); d3 = D3 perna central; e = E meia altura; f = F meia altura da janela.
#   O datasheet tambem da C (largura do trecho reto da janela, C < D2): usar D2 da uma
#   Aw um pouco otimista. Massa por peca ESTIMADA (ver docstring).
EQ = [
    ('EQ20/R', 59, 33.2, 1960, 5.7, 20, 14, 18, 8.8, 6.3, 4.1),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EQ20_R.pdf | massa estimada
    ('EQ25/LP', 91.7, 34.3, 3150, 9.2, 25, 18, 22, 11, 5.6, 3.2),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EQ25_LP.pdf | massa estimada
    ('EQ30/8/20', 108, 46, 4970, 14.5, 30, 20, 26, 11, 8, 5.3),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EQ30.pdf | massa estimada
    ('EQ38/8/25', 152, 51.9, 7900, 23, 38.1, 25.4, 33.1, 14, 8, 5.3),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EQ38_8_25.pdf | massa estimada
]

# EC (meio nucleo) - tupla na ordem do ETD, remapeando as letras do datasheet EC:
#   a = A largura; b = F espessura; d2 = B largura interna; d3 = C diametro da perna
#   central (redonda); e = D meia altura; f = E meia altura da janela. Massa por peca.
# Formulas: iguais ao ETD (perna redonda).
EC = [
    ('EC35/17/10', 84.3, 77.4, 6530, 19, 35.3, 9.5, 22.75, 9.5, 17.3, 12.3),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EC35_17_10.pdf | A so com valor maximo
    ('EC41/19/12', 121, 89.3, 10800, 30, 41.6, 11.6, 27.05, 11.6, 19.5, 13.9),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EC41_19_12.pdf | A so com valor maximo
    ('EC52/24/14', 180, 105, 18800, 56, 52.2, 13.4, 33, 13.4, 24.2, 15.9),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EC52_24_14.pdf
    ('EC70/34/17', 279, 144, 40100, 127, 71.7, 16.4, 44.5, 16.4, 34.5, 22.75),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EC70_34_17.pdf | A so com valor maximo
]

# EP (conjunto): (nome, ae, le, ve, m_conj, a, b, d1, d2, h1, h2)
#   a = A largura; b = B profundidade; d1 = D1 largura da janela (entre pernas
#   externas); d2 = D2 diametro da perna central; h1 = H1 altura total do conjunto;
#   h2 = H2 altura da janela do conjunto. Perna central deslocada (letra C), janela
#   fechada nas laterais: o enrolamento fica dentro da caixa do nucleo.
# Formulas:
#   Aw = (d1 - d2) / 2 * h2
#   MLT = pi * (d1 + d2) / 2
#   caixa = (a, b, h1)
EP = [
    ('EP17', 33.7, 29.5, 999, 12, 18, 11, 12, 5.7, 16.8, 11.4),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EP17.pdf | Ve < 1000 mm3
    ('EP20', 78.7, 41.1, 3230, 27, 24, 15, 16.5, 8.8, 21.4, 14.4),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EP20.pdf
]

# P / pote (conjunto): (nome, ae, le, ve, m_conj, d1, d2, d3, h1, h2)
#   d1 = D1 diametro externo; d2 = D2 diametro interno da parede externa; d3 = D3
#   diametro da perna central; h1 = H1 altura total; h2 = H2 altura da janela.
#   (D4 furo central e A, B fendas nao entram.)
# Formulas (iguais ao RM):
#   Aw = (d2 - d3) / 2 * h2
#   MLT = pi * (d2 + d3) / 2
#   caixa = (d1, d1, h1)
P = [
    ('P18/11', 43.3, 25.8, 1120, 6, 18.4, 14.9, 7.6, 10.6, 7.2),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P18_11.pdf
    ('P22/13', 63.4, 31.5, 2000, 12, 22, 17.9, 9.4, 13.4, 9.2),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P22_13.pdf
    ('P26/16', 93.9, 37.6, 3530, 20, 25.5, 21.2, 11.5, 16.1, 11),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P26_16.pdf
    ('P30/19', 137, 45.2, 6190, 34, 30, 25, 13.5, 18.8, 13),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P30_19.pdf
    ('P36/22', 202, 53.2, 10700, 54, 36.2, 29.9, 16.2, 21.7, 14.6),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P36_22.pdf
    ('P42/29', 265, 68.6, 18200, 104, 42.4, 35.6, 17.7, 29.4, 20.3),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P42_29.pdf
    ('P66/56', 717, 123, 88200, 550, 66.29, 54.51, 28.19, 57.3, 43.28),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P66_56.pdf
]

# PM (conjunto): (nome, ae, le, ve, m_conj, a, d1, d3, h1, h2)
#   a = A diametro externo; d1 = D1 diametro da janela; d3 = D3 perna central;
#   h1 = H1 altura total; h2 = H2 altura da janela. (B e D2 do datasheet sao so
#   max/min e nao entram.)
# Formulas:
#   Aw = (d1 - d3) / 2 * h2
#   MLT = pi * (d1 + d3) / 2
#   caixa = (a, a, h1)   # conservador: a largura no sentido de B e menor que A
PM = [
    ('PM50/39', 370, 84, 31000, 140, 50, 39, 20, 39, 26.4),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PM50_39.pdf
    ('PM62/49', 570, 109, 62000, 280, 62, 48.8, 25.5, 49, 33.4),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PM62_49.pdf
    ('PM74/59', 790, 128, 101000, 460, 74, 57.5, 29.5, 59, 40.7),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PM74_59.pdf
    ('PM87/70', 910, 146, 133000, 770, 87, 67.1, 31.7, 70, 48),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PM87_70.pdf
]

# U (par U+U; Ae, le, Ve do conjunto; massa POR PECA): (nome, ae, le, ve, m, a, b, c, d, e)
#   a = A largura total; b = B largura da janela; c = C meia altura da janela (por
#   peca); d = D altura de uma peca; e = E espessura. Perna: (a - b)/2 x e.
# Formulas (enrolamento numa so perna ocupando a janela inteira, como no E):
#   lp = (a - b) / 2                     # largura da perna
#   Aw = b * 2 * c
#   MLT = 2 * (lp + e) + pi * b
#   caixa = (a + b, e + 2 * b, 2 * d)    # bobina transborda b para fora da perna
#   (Com enrolamento dividido nas duas pernas: MLT = 2*(lp + e) + pi*b/2 e
#    caixa = (a + b, e + b, 2*d).)
#   massa do conjunto = 2 * m
U = [
    ('U25/20/13', 104, 88.2, 9180, 23.5, 24.8, 8.4, 11.4, 19.6, 12.7),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/U25_20_13.pdf
    ('U30/25/16', 161, 111, 17900, 43, 31.3, 10.5, 14.9, 25.3, 16),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/U30_25_16.pdf
    ('U67/27/14', 204, 173, 35200, 85, 67.3, 38.8, 12.7, 27, 14.3),  # https://www.ferroxcube.com/upload/media/product/file/Pr_ds/U67_27_14.pdf
]

# E + placa I planar (TDK ELP + I; massa POR CONJUNTO):
#   (nome, ae, le, ve, m_conj, a, b, c, d, e, f, t)
#   a..f como na lista E (meio nucleo E); t = espessura da placa I.
#   Ae, le, Ve sao os da combinacao E/I publicada pela TDK.
# Formulas (janela so de um lado):
#   w = (b - c) / 2
#   Aw = w * e
#   MLT = 2 * (c + f) + pi * w
#   caixa = (a, f + 2 * w, d + t)
E_PLT = [
    ('ELP22/6/16+I', 78.5, 26.1, 2050, 10.5, 21.8, 16.8, 5, 5.7, 3.2, 15.8, 2.5),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_22_6_16.pdf | I 22/2.5/16
    ('ELP32/6/20+I', 130, 35.1, 4560, 24, 31.75, 25.4, 6.35, 6.35, 3.2, 20.35, 3.15),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_32_6_20.pdf | I 32/3/20
    ('ELP38/8/25+I', 194, 43.6, 8460, 44, 38.1, 30.8, 7.6, 8.25, 4.45, 25.4, 3.8),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_38_8_25.pdf | I 38/4/25; Ve aparece como 8460 e 8440 no mesmo PDF
    ('ELP43/10/28+I', 225, 50.8, 11430, 60, 43.2, 35.4, 8.1, 9.5, 5.4, 27.9, 4.1),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_43_10_28.pdf | I 43/4/28
    ('ELP58/11/38+I', 310, 67.7, 21000, 110, 58.4, 51.1, 8.1, 10.55, 6.5, 38.1, 4.05),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_58_11_38.pdf | I 58/4/38
    ('ELP64/10/50+I', 519, 69.7, 36200, 185, 64, 53.6, 10.2, 10.2, 5.1, 50.8, 5.1),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_64_10_50.pdf | I 64/5/50
    ('ELP102/20/38+I', 534.2, 121.2, 67745, 330, 102, 86, 14, 20.3, 13.3, 37.5, 7),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_102_20_38.pdf | I 102/7/38
]

# TOROIDE (anel TDK, massa por peca): (nome, ae, le, ve, m, da, di, h)
#   da = diametro externo, di = diametro interno, h = altura, SEM revestimento
#   (o revestimento epoxi soma ~1-1.5 mm em da e h e tira ~1-1.5 mm de di; ver PDF).
#   R34, R50, R58.3x32, R58.3x40.8, R63, R68: Ae/le/Ve/massa estao na linha do material
#   K1/K10 do PDF (geometria e a mesma para N87).
# Formulas (aproximadas; enrolamento com espessura radial ~ di/4, ~ metade da janela):
#   Aw = pi * di**2 / 4                       # janela inteira (fator de ocupacao
#                                             # pratico de toroide ~0.3-0.4)
#   MLT = 2 * h + (da - di) + di / 2          # perimetro da secao + acrescimo do enrolamento
#   caixa = (da + di / 2, da + di / 2, h + di / 2)
TOROIDE = [
    ('R20.0x10.0x7.0', 33.63, 43.55, 1465, 7.6, 20, 10, 7),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_20_0_10_0_7_0.pdf
    ('R22.1x13.7x12.5', 51.15, 54.15, 2789, 14, 22.1, 13.7, 12.5),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_22_1_13_7_12_5.pdf
    ('R25.3x14.8x10.0', 51.26, 60.07, 3079, 16, 25.3, 14.8, 10),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_25_3_14_8_10_0.pdf
    ('R25.3x14.8x20.0', 102.5, 60.07, 6157, 33, 25.3, 14.8, 20),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_25_3_14_8_20_0.pdf
    ('R29.5x19.0x14.9', 76.98, 73.78, 5680, 27, 29.5, 19, 14.9),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_29_5_19_0_14_9.pdf
    ('R30.5x20.0x12.5', 64.66, 77.02, 4980, 25, 30.5, 20, 12.5),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_30_5_20_0_12_5.pdf
    ('R34.0x20.5x12.5', 82.6, 82.06, 6778, 33, 34, 20.5, 12.5),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_34_0_20_5_12_5.pdf
    ('R36.0x23.0x15.0', 95.89, 89.65, 8597, 43, 36, 23, 15),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_36_0_23_0_15_0.pdf
    ('R38.1x19.05x12.7', 116.2, 82.97, 9644, 52, 38.1, 19.05, 12.7),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_38_1_19_05_12_7.pdf
    ('R40.0x24.0x16.0', 125.3, 96.29, 12070, 61, 40, 24, 16),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_40_0_24_0_16_0.pdf
    ('R50.0x30.0x20.0', 195.7, 120.4, 23560, 120, 50, 30, 20),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_50_0_30_0_20_0.pdf
    ('R58.3x32.0x18.0', 230, 134, 30820, 160, 58.3, 32, 18),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_58_3_32_0_18_0.pdf
    ('R58.3x40.8x17.6', 152.4, 152.4, 23230, 115, 58.3, 40.8, 17.6),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_58_3_40_8_17_6.pdf
    ('R63.0x38.0x25.0', 305.9, 152.1, 46530, 240, 63, 38, 25),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_63_0_38_0_25_0.pdf
    ('R68.0x48.0x13.0', 128.7, 178.6, 22980, 115, 68, 48, 13),  # https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_68_0_48_0_13_0.pdf
]

FONTE = {
    'E18/4/10': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E18_4_10.pdf',
    'E19/8/9': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E19_8_9.pdf',
    'E20/10/6': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E20_10_6.pdf',
    'E22/6/16': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E22_6_16.pdf',
    'E25/10/6': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E25_10_6.pdf',
    'E25/13/7': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E25_13_7.pdf',
    'E30/15/7': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E30_15_7.pdf',
    'E32/6/20': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E32_6_20.pdf',
    'E34/14/9': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E34_14_9.pdf',
    'E38/8/25': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E38_8_25.pdf',
    'E41/17/12': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E41_17_12.pdf',
    'E43/10/28': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E43_10_28.pdf',
    'E47/20/16': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E47_20_16.pdf',
    'E55/28/25': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E55_28_25.pdf',
    'E56/24/19': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E56_24_19.pdf',
    'E58/11/38': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/E58_11_38.pdf',
    'ELP102/20/38': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_102_20_38.pdf',
    'PQ20/16': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PQ20_16.pdf',
    'PQ26/20': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PQ26_20.pdf',
    'PQ32/20': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PQ32_20.pdf',
    'PQ50/35': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PQ50_35.pdf',
    'RM8': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/RM8.pdf',
    'RM8/ILP': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/RM8_ILP.pdf',
    'RM10/ILP': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/RM10_ILP.pdf',
    'RM12/ILP': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/RM12_ILP.pdf',
    'RM14/ILP': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/RM14_ILP.pdf',
    'ER28/14/11': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER28_14_11.pdf',
    'ER32/6/25': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER32_6_25.pdf',
    'ER35/21/11': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER35_21_11.pdf',
    'ER40/22/13': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER40_22_13.pdf',
    'ER42/22/15': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER42_22_15.pdf',
    'ER48/21/21': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER48_21_21.pdf',
    'ER51/10/38': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER51_10_38.pdf',
    'ER54/18/18': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER54_18_18.pdf',
    'ER64/13/51': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/ER64_13_51.pdf',
    'EQ20/R': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EQ20_R.pdf',
    'EQ25/LP': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EQ25_LP.pdf',
    'EQ30/8/20': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EQ30.pdf',
    'EQ38/8/25': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EQ38_8_25.pdf',
    'EC35/17/10': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EC35_17_10.pdf',
    'EC41/19/12': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EC41_19_12.pdf',
    'EC52/24/14': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EC52_24_14.pdf',
    'EC70/34/17': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EC70_34_17.pdf',
    'EP17': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EP17.pdf',
    'EP20': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/EP20.pdf',
    'P18/11': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P18_11.pdf',
    'P22/13': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P22_13.pdf',
    'P26/16': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P26_16.pdf',
    'P30/19': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P30_19.pdf',
    'P36/22': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P36_22.pdf',
    'P42/29': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P42_29.pdf',
    'P66/56': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/P66_56.pdf',
    'PM50/39': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PM50_39.pdf',
    'PM62/49': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PM62_49.pdf',
    'PM74/59': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PM74_59.pdf',
    'PM87/70': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/PM87_70.pdf',
    'U25/20/13': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/U25_20_13.pdf',
    'U30/25/16': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/U30_25_16.pdf',
    'U67/27/14': 'https://www.ferroxcube.com/upload/media/product/file/Pr_ds/U67_27_14.pdf',
    'ELP22/6/16+I': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_22_6_16.pdf',
    'ELP32/6/20+I': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_32_6_20.pdf',
    'ELP38/8/25+I': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_38_8_25.pdf',
    'ELP43/10/28+I': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_43_10_28.pdf',
    'ELP58/11/38+I': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_58_11_38.pdf',
    'ELP64/10/50+I': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_64_10_50.pdf',
    'ELP102/20/38+I': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_102_20_38.pdf',
    'R20.0x10.0x7.0': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_20_0_10_0_7_0.pdf',
    'R22.1x13.7x12.5': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_22_1_13_7_12_5.pdf',
    'R25.3x14.8x10.0': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_25_3_14_8_10_0.pdf',
    'R25.3x14.8x20.0': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_25_3_14_8_20_0.pdf',
    'R29.5x19.0x14.9': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_29_5_19_0_14_9.pdf',
    'R30.5x20.0x12.5': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_30_5_20_0_12_5.pdf',
    'R34.0x20.5x12.5': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_34_0_20_5_12_5.pdf',
    'R36.0x23.0x15.0': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_36_0_23_0_15_0.pdf',
    'R38.1x19.05x12.7': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_38_1_19_05_12_7.pdf',
    'R40.0x24.0x16.0': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_40_0_24_0_16_0.pdf',
    'R50.0x30.0x20.0': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_50_0_30_0_20_0.pdf',
    'R58.3x32.0x18.0': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_58_3_32_0_18_0.pdf',
    'R58.3x40.8x17.6': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_58_3_40_8_17_6.pdf',
    'R63.0x38.0x25.0': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_63_0_38_0_25_0.pdf',
    'R68.0x48.0x13.0': 'https://www.tdk-electronics.tdk.com/inf/80/db/fer/r_68_0_48_0_13_0.pdf',
}

# Toroides de ferrite nao admitem entreferro, mas projetar_indutor/projetar_acoplado
# calculam um entreferro discreto: so habilitar com um modelo de nucleo sem gap.
INCLUIR_TOROIDES = False


def linhas():
    for nome, ae, le, ve, m, a, b, d2, d3, e, f in ETD:
        w = (d2 - d3) / 2
        yield nome, "ETD", ae, le, ve, 2 * m, w * 2 * f, math.pi * (d2 + d3) / 2, a, max(b, d2), 2 * e
    for nome, ae, le, ve, m, a, b, c, d, e, f in E + E_NOVOS:
        w = (b - c) / 2
        yield nome, "E", ae, le, ve, 2 * m, w * 2 * e, 2 * (c + f) + math.pi * w, a, f + 2 * w, 2 * d
    for nome, ae, le, ve, m, a, c, e, f, g, h1, h2 in EFD:
        w = (e - f) / 2
        yield nome, "EFD", ae, le, ve, 2 * m, w * 2 * h2, 2 * (f + g) + math.pi * w, a, max(c, g + 2 * w), 2 * h1
    for nome, ae, le, ve, m, a, b, d2, d3, h1, h2 in PQ + PQ_NOVOS:
        yield nome, "PQ", ae, le, ve, m, (d2 - d3) / 2 * h2, math.pi * (d2 + d3) / 2, a, max(b, d2), h1
    for nome, ae, le, ve, m, a, d2, d3, h1, h2 in RM + RM_NOVOS:
        yield nome, "RM", ae, le, ve, m, (d2 - d3) / 2 * h2, math.pi * (d2 + d3) / 2, a, a, h1
    for fam, lista in (("ER", ER), ("EQ", EQ), ("EC", EC)):
        for nome, ae, le, ve, m, a, b, d2, d3, e, f in lista:
            w = (d2 - d3) / 2
            yield nome, fam, ae, le, ve, 2 * m, w * 2 * f, math.pi * (d2 + d3) / 2, a, max(b, d2), 2 * e
    for nome, ae, le, ve, m, a, b, d1, d2, h1, h2 in EP:
        yield nome, "EP", ae, le, ve, m, (d1 - d2) / 2 * h2, math.pi * (d1 + d2) / 2, a, b, h1
    for nome, ae, le, ve, m, d1, d2, d3, h1, h2 in P:
        yield nome, "P", ae, le, ve, m, (d2 - d3) / 2 * h2, math.pi * (d2 + d3) / 2, d1, d1, h1
    for nome, ae, le, ve, m, a, d1, d3, h1, h2 in PM:
        yield nome, "PM", ae, le, ve, m, (d1 - d3) / 2 * h2, math.pi * (d1 + d3) / 2, a, a, h1
    for nome, ae, le, ve, m, a, b, c, d, e in U:
        lp = (a - b) / 2
        yield nome, "U", ae, le, ve, 2 * m, b * 2 * c, 2 * (lp + e) + math.pi * b, a + b, e + 2 * b, 2 * d
    for nome, ae, le, ve, m, a, b, c, d, e, f, t in E_PLT:
        w = (b - c) / 2
        yield nome, "E_PLT", ae, le, ve, m, w * e, 2 * (c + f) + math.pi * w, a, f + 2 * w, d + t
    for nome, ae, le, ve, m, da, di, h in (TOROIDE if INCLUIR_TOROIDES else []):
        yield nome, "T", ae, le, ve, m, math.pi * di ** 2 / 4, 2 * h + (da - di) + di / 2, da + di / 2, da + di / 2, h + di / 2


FONTE_PADRAO = "Ferroxcube Pr_ds (Ae, le, Ve, massa)"
FONTE_SUFIXO = "; Aw, MLT e caixa derivados das dimensoes"


def main():
    campos = ["nome", "familia", "ae_mm2", "le_mm", "ve_mm3", "massa_g", "aw_mm2", "mlt_mm",
              "caixa_c_mm", "caixa_l_mm", "caixa_a_mm", "fonte"]
    dados = sorted(linhas(), key=lambda r: r[4])
    with open(SAIDA, "w", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(campos)
        for r in dados:
            w.writerow([r[0], r[1], r[2], r[3], r[4], r[5], round(r[6], 1), round(r[7], 1),
                        r[8], round(r[9], 1), r[10], FONTE.get(r[0], FONTE_PADRAO) + FONTE_SUFIXO])
    print(f"{len(dados)} nucleos gravados em {SAIDA}")


if __name__ == "__main__":
    main()
