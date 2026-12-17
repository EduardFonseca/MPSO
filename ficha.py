"""Ficha de um projeto escolhido da frente de Pareto: componentes e perdas.

Uso:
    python ficha.py resultados/tcp/cuk_isolado                     # projeto de compromisso
    python ficha.py resultados/tcp/cuk_isolado --escolha massa     # menor massa
    python ficha.py resultados/tcp/cuk_isolado --escolha 12        # linha 12 do CSV (0 = primeira)
    python ficha.py resultados/sepic_isolado --topologia flyback

Escolhas: compromisso (mais proximo do ponto ideal, objetivos normalizados),
massa, volume, rendimento, ou o indice da linha em pareto_<topologia>.csv.
Imprime a ficha no terminal e grava ficha_<topologia>_<escolha>.png (componentes)
e perdas_<topologia>_<escolha>.png (perdas por componente) na mesma pasta.
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import graficos
from graficos import APAGADO, AZUL, CONTEXTO, SUPERFICIE, TINTA, TINTA_2

MAGNETICOS = {
    "indutor": "Indutor", "indutor_saida": "Indutor de saída",
    "acoplado": "Indutor acoplado", "transformador": "Transformador",
}
CAPACITORES = {
    "c_entrada": "Entrada", "c_saida": "Saída",
    "c_acoplamento": "Acoplamento (prim.)", "c_acoplamento_sec": "Acoplamento (sec.)",
}


def escolher(df, escolha):
    """Indice (posicao) do projeto escolhido na tabela."""
    if escolha.isdigit():
        return int(escolha)
    if escolha == "massa":
        return int(df["massa_g"].values.argmin())
    if escolha == "volume":
        return int(df["volume_cm3"].values.argmin())
    if escolha == "rendimento":
        return int(df["rendimento_pct"].values.argmax())
    if escolha == "compromisso":
        F = np.column_stack([df["massa_g"], df["volume_cm3"], 100 - df["rendimento_pct"]])
        faixa = np.ptp(F, axis=0)
        Fn = (F - F.min(axis=0)) / np.where(faixa > 0, faixa, 1)
        return int(np.linalg.norm(Fn, axis=1).argmin())
    raise ValueError(f"escolha desconhecida: {escolha}")


def secoes(p):
    """Lista de (titulo, [(rotulo, valor)]) com os componentes do projeto p (Series)."""
    def tem(col):
        return col in p.index and pd.notna(p[col]) and p[col] != ""

    semis = [("Chave", f"{p['chave']}   (Tj {p['tj_chave_C']:.0f} °C)"),
             ("Retificador", f"{p['retificador']}   (Tj {p['tj_retificador_C']:.0f} °C)")]
    mags = []
    for k, nome in MAGNETICOS.items():
        if tem(f"{k}_nucleo"):
            valor = (f"{p[f'{k}_nucleo']}, {p[f'{k}_espiras']} esp., "
                     f"B {p[f'{k}_B_pico_mT']:.0f} mT")
            if p[f"{k}_entreferro_mm"] > 0:
                valor += f", gap {p[f'{k}_entreferro_mm']:.2f} mm"
            mags.append((nome, valor))
    mags.append(("Material", str(p["material"])))
    caps = [(nome, str(p[k])) for k, nome in CAPACITORES.items() if tem(k)]
    oper = [("Frequência", f"{p['fsw_kHz']:.0f} kHz"),
            ("Ondulação", f"{p['ondulacao_pct']:.0f} %"),
            ("Dens. de corrente", f"{p['J_A_mm2']:.1f} A/mm²"),
            ("Indutância", f"{p['L_uH']:.2f} µH")]
    if tem("n_Np_Ns"):
        oper.append(("Relação Np:Ns", f"{p['n_Np_Ns']:g}"))
    return [("Semicondutores", semis), ("Magnéticos", mags), ("Capacitores", caps), ("Operação", oper)]


def perdas(p):
    """Perdas nominais por componente [(rotulo, W)], da maior para a menor, sem as nulas."""
    out = []
    for col in p.index:
        if not (col.startswith("P_") and col.endswith("_W")) or not p[col] > 0:
            continue
        nome = col[2:-2]
        if nome.startswith("chave"):
            rotulo = "Chave"
        elif nome.startswith("retificador"):
            rotulo = "Retificador"
        elif nome.startswith("c_"):
            rotulo = "Cap. " + CAPACITORES.get(nome, nome).lower()
        elif nome.endswith(("_nucleo", "_cobre")):
            mag, parte = nome.rsplit("_", 1)
            rotulo = f"{MAGNETICOS.get(mag, mag)} ({'núcleo' if parte == 'nucleo' else 'cobre'})"
        else:
            rotulo = nome.replace("_", " ").capitalize()
        out.append((rotulo, float(p[col])))
    return sorted(out, key=lambda kv: kv[1], reverse=True)


def imprimir(p, idx, n):
    print(f"\n{graficos.ROTULOS.get(p['topologia'], p['topologia'])} — projeto {idx} de {n} da frente")
    print(f"  massa {p['massa_g']:.1f} g | volume {p['volume_cm3']:.1f} cm³ | "
          f"rendimento {p['rendimento_pct']:.2f} % | perdas {p['perdas_W']:.2f} W "
          f"(pior caso {p['perdas_pior_caso_W']:.2f} W)")
    for titulo, itens in secoes(p):
        print(f"\n  {titulo}")
        for rotulo, valor in itens:
            print(f"    {rotulo:24s} {valor}")
    print("\n  Perdas nominais")
    total = sum(v for _, v in perdas(p))
    for rotulo, v in perdas(p):
        print(f"    {rotulo:30s} {v:7.3f} W  {100 * v / total:5.1f} %")


def figura(df, idx, caminho):
    """Frente com o projeto destacado e lista de componentes."""
    p = df.iloc[idx]
    fig = plt.figure(figsize=(10, 5.2))
    grade = fig.add_gridspec(1, 2, width_ratios=[1, 1.4], wspace=0.3)

    ax = fig.add_subplot(grade[0])
    ax.scatter(df["massa_g"], df["rendimento_pct"], s=14, color=CONTEXTO, linewidths=0)
    ax.scatter([p["massa_g"]], [p["rendimento_pct"]], s=70, color=AZUL,
               edgecolors=SUPERFICIE, linewidths=1, zorder=3)
    ax.annotate(f"{p['massa_g']:.0f} g\n{p['rendimento_pct']:.2f} %", (p["massa_g"], p["rendimento_pct"]),
                xytext=(8, -18), textcoords="offset points", color=TINTA_2, fontsize=8.5)
    ax.set_xlabel("Massa [g]")
    ax.set_ylabel("Rendimento [%]")
    ax.set_title("Posição na frente")

    ax = fig.add_subplot(grade[1])
    ax.axis("off")
    ax.set_title("Componentes")
    y = 0.97
    for titulo, itens in secoes(p):
        ax.text(0, y, titulo, fontweight="bold", color=TINTA, transform=ax.transAxes, va="top")
        y -= 0.055
        for rotulo, valor in itens:
            ax.text(0.02, y, rotulo, color=APAGADO, transform=ax.transAxes, va="top", fontsize=8.5)
            ax.text(0.36, y, valor, color=TINTA, transform=ax.transAxes, va="top", fontsize=8.5)
            y -= 0.05
        y -= 0.02

    nome = graficos.ROTULOS.get(p["topologia"], p["topologia"])
    fig.suptitle(f"{nome}: {p['massa_g']:.0f} g, {p['volume_cm3']:.0f} cm³, {p['rendimento_pct']:.2f} %",
                 x=0.01, ha="left", fontsize=11, fontweight="bold", color=TINTA)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.86, bottom=0.11)
    fig.savefig(caminho, dpi=170)
    plt.close(fig)


def figura_perdas(p, caminho):
    """Barras horizontais com as perdas nominais por componente."""
    itens = perdas(p)
    fig, ax = plt.subplots(figsize=(6.5, 0.32 * len(itens) + 1.3))
    rotulos, valores = [r for r, _ in itens], [v for _, v in itens]
    pos = np.arange(len(itens))
    ax.barh(pos, valores, height=0.6, color=AZUL)
    for yi, v in zip(pos, valores):
        ax.text(v, yi, f"  {v:.2f}", va="center", color=TINTA_2, fontsize=8)
    ax.set_yticks(pos, rotulos, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, max(valores) * 1.25)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Perda nominal [W]")
    nome = graficos.ROTULOS.get(p["topologia"], p["topologia"])
    ax.set_title(f"Perdas nominais — {nome}, {p['massa_g']:.0f} g ({p['perdas_W']:.2f} W no total)")
    fig.tight_layout()
    fig.savefig(caminho, dpi=170)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta", help="pasta de resultados (contem pareto_<topologia>.csv)")
    ap.add_argument("--topologia", help="topologia (obrigatoria se a pasta tiver mais de uma)")
    ap.add_argument("--escolha", default="compromisso",
                    help="compromisso | massa | volume | rendimento | indice da linha")
    args = ap.parse_args()

    pasta = Path(args.pasta)
    if args.topologia:
        csv = pasta / f"pareto_{args.topologia}.csv"
    else:
        csvs = [c for c in pasta.glob("pareto_*.csv") if c.name != "pareto_todas.csv"]
        if len(csvs) != 1:
            ap.error(f"{len(csvs)} topologias em {pasta}; use --topologia "
                     f"({', '.join(c.stem[7:] for c in csvs)})")
        csv = csvs[0]
    df = pd.read_csv(csv)
    idx = escolher(df, args.escolha)
    if not 0 <= idx < len(df):
        ap.error(f"indice fora da frente (0 a {len(df) - 1})")

    imprimir(df.iloc[idx], idx, len(df))
    sufixo = f"{csv.stem[7:]}_{args.escolha}.png"
    figura(df, idx, pasta / f"ficha_{sufixo}")
    figura_perdas(df.iloc[idx], pasta / f"perdas_{sufixo}")
    print(f"\nFiguras em {pasta}: ficha_{sufixo}, perdas_{sufixo}")


if __name__ == "__main__":
    main()
