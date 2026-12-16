"""Figuras dos resultados (matplotlib, saida PNG)."""
import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter

SUPERFICIE = "#fcfcfb"
TINTA = "#0b0b0b"
TINTA_2 = "#52514e"
APAGADO = "#898781"
GRADE = "#e1e0d9"
EIXO = "#c3c2b7"
CONTEXTO = "#d9d8d2"
AZUL = "#2a78d6"
# rampa sequencial de um unico matiz (claro -> escuro) para a 3a grandeza
RAMPA = LinearSegmentedColormap.from_list("azul", ["#86b6ef", "#3987e5", "#1c5cab", "#0d366b"])

# DejaVu Sans vem junto com o matplotlib: mesma fonte em qualquer maquina, sem avisos
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "figure.facecolor": SUPERFICIE, "axes.facecolor": SUPERFICIE, "savefig.facecolor": SUPERFICIE,
    "axes.edgecolor": EIXO, "axes.linewidth": 0.8,
    "axes.labelcolor": TINTA_2, "axes.titlecolor": TINTA,
    "xtick.color": APAGADO, "ytick.color": APAGADO,
    "xtick.labelcolor": TINTA_2, "ytick.labelcolor": TINTA_2,
    "axes.grid": True, "axes.axisbelow": True, "grid.color": GRADE, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left",
})

ROTULOS = {
    "buck": "Buck", "boost": "Boost", "buck_boost": "Buck-boost", "flyback": "Flyback",
    "forward": "Forward", "push_pull": "Push-pull", "ponte_completa": "Ponte completa",
    "sepic_isolado": "SEPIC isolado", "cuk_isolado": "Ćuk isolado",
}


def pareto_por_topologia(frentes, caminho, titulo):
    """Um painel por topologia: massa x rendimento, cor = volume.

    As frentes das demais topologias aparecem em cinza como referencia, com
    eixos compartilhados para permitir a comparacao direta.
    """
    nomes = list(frentes)
    n = len(nomes)
    colunas = min(n, 3)
    linhas = math.ceil(n / colunas)
    fig, eixos = plt.subplots(linhas, colunas, figsize=(3.6 * colunas + 0.9, 3.0 * linhas + 0.7),
                              sharex=True, sharey=True, squeeze=False)
    todas = np.vstack(list(frentes.values()))
    vmin, vmax = todas[:, 1].min(), todas[:, 1].max()
    log_x = todas[:, 0].max() / todas[:, 0].min() > 15
    marca = None
    for k, nome in enumerate(nomes):
        ax = eixos[k // colunas][k % colunas]
        for outro in nomes:
            if outro != nome:
                F = frentes[outro]
                ax.scatter(F[:, 0], 100 - F[:, 2], s=9, color=CONTEXTO, linewidths=0, zorder=1)
        F = frentes[nome]
        marca = ax.scatter(F[:, 0], 100 - F[:, 2], c=F[:, 1], cmap=RAMPA, vmin=vmin, vmax=vmax,
                           s=30, edgecolors=SUPERFICIE, linewidths=0.7, zorder=3)
        ax.set_title(f"{ROTULOS.get(nome, nome)}  ({len(F)} projetos)")
        if log_x:
            ax.set_xscale("log")
            marcas = [t for t in (5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000)
                      if todas[:, 0].min() * 0.8 <= t <= todas[:, 0].max() * 1.2]
            ax.xaxis.set_major_locator(FixedLocator(marcas))
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
            ax.xaxis.set_minor_formatter(NullFormatter())
        if k // colunas == linhas - 1:
            ax.set_xlabel("Massa [g]")
        if k % colunas == 0:
            ax.set_ylabel("Rendimento [%]")
    for k in range(n, linhas * colunas):
        eixos[k // colunas][k % colunas].set_visible(False)
    fig.suptitle(titulo, x=0.01, ha="left", fontsize=11, fontweight="bold", color=TINTA)
    fig.tight_layout(rect=(0, 0, 0.9, 0.97))
    barra = fig.colorbar(marca, cax=fig.add_axes([0.915, 0.18, 0.012, 0.62]))
    barra.set_label("Volume [cm³]")
    barra.outline.set_visible(False)
    fig.savefig(caminho, dpi=170)
    plt.close(fig)


def comparacao_topologias(resumo, caminho, titulo):
    """Barras horizontais com o melhor valor de cada objetivo por topologia."""
    nomes = [r["topologia"] for r in resumo]
    rotulos = [ROTULOS.get(n, n) for n in nomes]
    paineis = [
        ("massa_min_g", "Menor massa [g]", "{:.0f}"),
        ("volume_min_cm3", "Menor volume [cm³]", "{:.0f}"),
        ("perdas_min_pct", "Menores perdas [% de Pin]", "{:.2f}"),
    ]
    fig, eixos = plt.subplots(1, 3, figsize=(10.5, 0.42 * len(nomes) + 1.5), sharey=True)
    y = np.arange(len(nomes))
    for ax, (campo, rotulo, fmt) in zip(eixos, paineis):
        valores = [r[campo] for r in resumo]
        ax.barh(y, valores, height=0.55, color=AZUL)
        for yi, v in zip(y, valores):
            ax.text(v, yi, "  " + fmt.format(v), va="center", ha="left", color=TINTA_2, fontsize=8.5)
        ax.set_title(rotulo)
        ax.set_xlim(0, max(valores) * 1.22)
        ax.grid(axis="y", visible=False)
        ax.set_yticks(y, rotulos)
        ax.invert_yaxis()
    fig.suptitle(titulo, x=0.01, ha="left", fontsize=11, fontweight="bold", color=TINTA)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(caminho, dpi=170)
    plt.close(fig)


def convergencia(historico, caminho, titulo):
    """Evolucao do melhor valor de cada objetivo no arquivo e do tamanho do arquivo."""
    it = [h["iteracao"] for h in historico if h["viavel"]]
    if not it:
        return
    minimos = np.array([h["minimos"] for h in historico if h["viavel"]])
    tam = [h["tam_arquivo"] for h in historico if h["viavel"]]
    series = [(minimos[:, 0], "Menor massa [g]"), (minimos[:, 1], "Menor volume [cm³]"),
              (minimos[:, 2], "Menores perdas [%]"), (tam, "Soluções no arquivo")]
    fig, eixos = plt.subplots(1, 4, figsize=(11, 2.6))
    for ax, (valores, rotulo) in zip(eixos, series):
        ax.plot(it, valores, color=AZUL, linewidth=2)
        ax.set_title(rotulo)
        ax.set_xlabel("Iteração")
    fig.suptitle(titulo, x=0.01, ha="left", fontsize=11, fontweight="bold", color=TINTA)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(caminho, dpi=170)
    plt.close(fig)
