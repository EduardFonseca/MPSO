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


def linhas():
    for nome, ae, le, ve, m, a, b, d2, d3, e, f in ETD:
        w = (d2 - d3) / 2
        yield nome, "ETD", ae, le, ve, 2 * m, w * 2 * f, math.pi * (d2 + d3) / 2, a, max(b, d2), 2 * e
    for nome, ae, le, ve, m, a, b, c, d, e, f in E:
        w = (b - c) / 2
        yield nome, "E", ae, le, ve, 2 * m, w * 2 * e, 2 * (c + f) + math.pi * w, a, f + 2 * w, 2 * d
    for nome, ae, le, ve, m, a, c, e, f, g, h1, h2 in EFD:
        w = (e - f) / 2
        yield nome, "EFD", ae, le, ve, 2 * m, w * 2 * h2, 2 * (f + g) + math.pi * w, a, max(c, g + 2 * w), 2 * h1
    for nome, ae, le, ve, m, a, b, d2, d3, h1, h2 in PQ:
        yield nome, "PQ", ae, le, ve, m, (d2 - d3) / 2 * h2, math.pi * (d2 + d3) / 2, a, max(b, d2), h1
    for nome, ae, le, ve, m, a, d2, d3, h1, h2 in RM:
        yield nome, "RM", ae, le, ve, m, (d2 - d3) / 2 * h2, math.pi * (d2 + d3) / 2, a, a, h1


def main():
    campos = ["nome", "familia", "ae_mm2", "le_mm", "ve_mm3", "massa_g", "aw_mm2", "mlt_mm",
              "caixa_c_mm", "caixa_l_mm", "caixa_a_mm", "fonte"]
    dados = sorted(linhas(), key=lambda r: r[4])
    with open(SAIDA, "w", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(campos)
        for r in dados:
            w.writerow([r[0], r[1], r[2], r[3], r[4], r[5], round(r[6], 1), round(r[7], 1),
                        r[8], round(r[9], 1), r[10], "Ferroxcube Pr_ds (Ae, le, Ve, massa); Aw, MLT e caixa derivados das dimensoes"])
    print(f"{len(dados)} nucleos gravados em {SAIDA}")


if __name__ == "__main__":
    main()
