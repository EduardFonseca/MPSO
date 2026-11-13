"""Gera Explicacao_MPSO.pdf a partir dos resultados em resultados/.

Uso:  python ferramentas/gerar_pdf.py   (depois de rodar main.py nas duas configs)
"""
import hashlib
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (CondPageBreak, Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "Explicacao_MPSO.pdf"
DIR_EQ = RAIZ / "docs" / "equacoes"
DIR_EQ.mkdir(parents=True, exist_ok=True)

fontes = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("Texto", str(fontes / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("Texto-Negrito", str(fontes / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("Texto-Italico", str(fontes / "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFont(TTFont("Mono", str(fontes / "DejaVuSansMono.ttf")))
pdfmetrics.registerFontFamily("Texto", normal="Texto", bold="Texto-Negrito", italic="Texto-Italico")

TINTA = colors.HexColor("#0b0b0b")
TINTA_2 = colors.HexColor("#52514e")
AZUL = colors.HexColor("#1c5cab")
LINHA = colors.HexColor("#c3c2b7")
FUNDO = colors.HexColor("#f3f2ee")

corpo = ParagraphStyle("corpo", fontName="Texto", fontSize=9.5, leading=14, textColor=TINTA,
                       alignment=TA_JUSTIFY, spaceAfter=6)
item = ParagraphStyle("item", parent=corpo, leftIndent=14, bulletIndent=3, spaceAfter=3)
h1 = ParagraphStyle("h1", fontName="Texto-Negrito", fontSize=14, leading=18, textColor=AZUL,
                    spaceBefore=14, spaceAfter=7, keepWithNext=True)
h2 = ParagraphStyle("h2", fontName="Texto-Negrito", fontSize=11, leading=15, textColor=TINTA,
                    spaceBefore=9, spaceAfter=4, keepWithNext=True)
titulo = ParagraphStyle("titulo", fontName="Texto-Negrito", fontSize=20, leading=25, textColor=TINTA)
subtitulo = ParagraphStyle("subtitulo", fontName="Texto", fontSize=11, leading=15, textColor=TINTA_2, spaceAfter=14)
legenda = ParagraphStyle("legenda", fontName="Texto-Italico", fontSize=8.5, leading=11, textColor=TINTA_2,
                         spaceAfter=10)
celula = ParagraphStyle("celula", fontName="Texto", fontSize=8.3, leading=10.5, textColor=TINTA)
celula_n = ParagraphStyle("celula_n", parent=celula, fontName="Texto-Negrito")
codigo = ParagraphStyle("codigo", fontName="Mono", fontSize=8.3, leading=11, textColor=TINTA,
                        backColor=FUNDO, borderPadding=6, spaceBefore=4, spaceAfter=10, leftIndent=6)

LARGURA = A4[0] - 4 * cm


def P(texto):
    return Paragraph(texto, corpo)


def B(texto):
    return Paragraph(texto, item, bulletText="•")


def eq(tex, escala=1.0):
    """Equacao em mathtext do matplotlib convertida em imagem."""
    arquivo = DIR_EQ / (hashlib.md5(tex.encode()).hexdigest()[:12] + ".png")
    if not arquivo.exists():
        fig = plt.figure(figsize=(0.1, 0.1))
        fig.text(0, 0, f"${tex}$", fontsize=12, color="#0b0b0b")
        fig.savefig(arquivo, dpi=300, bbox_inches="tight", pad_inches=0.03, transparent=True)
        plt.close(fig)
    with PILImage.open(arquivo) as im:
        w, h = im.size
    k = 72 / 300 * 1.1 * escala
    img = Image(str(arquivo), width=min(w * k, LARGURA), height=h * k * min(1, LARGURA / (w * k)))
    img.hAlign = "LEFT"
    return KeepTogether([Spacer(1, 2), img, Spacer(1, 7)])


def tabela(linhas, larguras, cabecalho=True):
    dados = [[Paragraph(str(c), celula_n if (cabecalho and i == 0) else celula) for c in linha]
             for i, linha in enumerate(linhas)]
    t = Table(dados, colWidths=[w * LARGURA for w in larguras], repeatRows=1 if cabecalho else 0)
    estilo = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINHA),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    if cabecalho:
        estilo += [("BACKGROUND", (0, 0), (-1, 0), FUNDO), ("LINEBELOW", (0, 0), (-1, 0), 0.8, TINTA_2)]
    t.setStyle(TableStyle(estilo))
    return KeepTogether([t, Spacer(1, 10)])


def figura(caminho, texto, largura=1.0):
    with PILImage.open(caminho) as im:
        w, h = im.size
    larg = LARGURA * largura
    return KeepTogether([Image(str(caminho), width=larg, height=larg * h / w), Spacer(1, 3),
                         Paragraph(texto, legenda)])


ROTULOS = {"buck": "Buck", "boost": "Boost", "buck_boost": "Buck-boost", "flyback": "Flyback",
           "forward": "Forward", "push_pull": "Push-pull", "ponte_completa": "Ponte completa"}


def tabela_resumo(nome):
    r = pd.read_csv(RAIZ / "resultados" / nome / "resumo.csv")
    linhas = [["Topologia", "Projetos na frente", "Menor massa [g]", "Menor volume [cm³]", "Maior rendimento [%]"]]
    for _, x in r.iterrows():
        linhas.append([ROTULOS[x.topologia], int(x.projetos), f"{x.massa_min_g:.1f}",
                       f"{x.volume_min_cm3:.1f}", f"{x.rendimento_max_pct:.2f}"])
    return tabela(linhas, [0.24, 0.19, 0.19, 0.19, 0.19])


def tabela_projetos(nome, topologia):
    """Tres projetos da frente: menor massa, maior rendimento e um intermediario."""
    d = pd.read_csv(RAIZ / "resultados" / nome / f"pareto_{topologia}.csv")
    meio = (d.massa_g - (d.massa_g.min() + 0.25 * (d.massa_g.max() - d.massa_g.min()))).abs().idxmin()
    sel = [d.massa_g.idxmin(), meio, d.rendimento_pct.idxmax()]
    campos = [("massa_g", "Massa [g]"), ("volume_cm3", "Volume [cm³]"), ("rendimento_pct", "Rendimento [%]"),
              ("perdas_W", "Perdas em Vin nominal [W]"), ("fsw_kHz", "Frequência [kHz]"),
              ("ondulacao_pct", "Ondulação de corrente [%]"), ("L_uH", "Indutância [µH]"),
              ("J_A_mm2", "Densidade de corrente [A/mm²]"), ("chave", "Chave"), ("retificador", "Retificador"),
              ("material", "Ferrite"), ("indutor_nucleo", "Núcleo do indutor"), ("indutor_espiras", "Espiras"),
              ("indutor_entreferro_mm", "Entreferro [mm]"), ("c_entrada", "Capacitores de entrada"),
              ("c_saida", "Capacitores de saída")]
    linhas = [["", "Menor massa", "Intermediário", "Maior rendimento"]]
    for campo, rotulo in campos:
        linhas.append([rotulo] + [str(d.loc[i, campo]) for i in sel])
    return tabela(linhas, [0.28, 0.24, 0.24, 0.24])


def rodape(canvas, doc):
    canvas.saveState()
    canvas.setFont("Texto", 8)
    canvas.setFillColor(TINTA_2)
    canvas.drawString(2 * cm, 1.2 * cm, "MOPSO para conversores CC-CC — explicação do projeto")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"{doc.page}")
    canvas.restoreState()


def conteudo():
    c = []
    n_mos = len(pd.read_csv(RAIZ / "data" / "mosfets.csv"))
    n_dio = len(pd.read_csv(RAIZ / "data" / "diodos.csv"))
    n_nuc = len(pd.read_csv(RAIZ / "data" / "nucleos.csv"))
    n_cap = len(pd.read_csv(RAIZ / "data" / "capacitores.csv"))

    c += [Paragraph("Otimização multiobjetivo de conversores CC-CC por enxame de partículas (MOPSO)", titulo),
          Spacer(1, 4),
          Paragraph("Massa, volume e rendimento — o que foi construído, como funciona e o que ainda é aproximação",
                    subtitulo)]

    # ------------------------------------------------------------------ 1
    c.append(Paragraph("1. O que foi feito", h1))
    c.append(P(
        "Foi criado do zero, em Python, um otimizador que recebe a especificação de um conversor CC-CC "
        "(tensões, potência, ondulações, temperatura) e devolve, para cada topologia compatível, a "
        "<b>frente de Pareto</b> entre três objetivos conflitantes: massa, volume e rendimento. Em vez de "
        "uma única resposta, o resultado é o conjunto de projetos em que não se consegue melhorar um "
        "objetivo sem piorar outro; a escolha final fica com o projetista."))
    c.append(P("As decisões tomadas a partir das suas respostas foram:"))
    c.append(B("<b>Algoritmo:</b> MOPSO com arquivo externo de soluções não dominadas (seção 2)."))
    c.append(B("<b>Topologias:</b> estrutura modular com sete topologias — buck, boost, buck-boost, flyback, "
               "forward, push-pull e ponte completa — listadas em <font name='Mono'>data/topologias.csv</font>."))
    c.append(B(f"<b>Modelagem híbrida:</b> semicondutores e núcleos escolhidos em catálogos de peças reais "
               f"({n_mos} MOSFETs, {n_dio} diodos, {n_nuc} núcleos de ferrite, 5 ferrites, {n_cap} capacitores); "
               "frequência, ondulação, densidade de corrente, relação de espiras e fluxo são contínuos."))
    c.append(B("<b>Especificação:</b> dois exemplos genéricos de barramento de satélite de 28 V não regulado "
               "(22 a 38 V): 12 V / 100 W e 50 V / 150 W. Todos os valores ficam em arquivos YAML para você "
               "trocar pelos seus."))
    c.append(P(
        "Tudo está em <font name='Mono'>~/Documents/teste_mpso/</font>, com ambiente virtual próprio em "
        "<font name='Mono'>.venv</font> (Python 3.13; numpy, pandas, matplotlib, PyYAML, reportlab e pytest — "
        "versões em <font name='Mono'>requirements.txt</font>). Para rodar:"))
    c.append(Paragraph(
        "cd ~/Documents/teste_mpso<br/>source .venv/bin/activate<br/>"
        "python main.py --config config/satelite_28V_12V_100W.yaml<br/>python -m pytest", codigo))

    # ------------------------------------------------------------------ 2
    c.append(Paragraph("2. O algoritmo MOPSO", h1))
    c.append(P(
        "No PSO, cada partícula é um projeto candidato (um vetor de variáveis) que se move pelo espaço de "
        "busca atraída pela melhor posição que ela mesma já visitou e por um líder do enxame. Com vários "
        "objetivos não existe um único \"melhor\"; o MOPSO resolve isso guardando em um <b>arquivo externo</b> "
        "todas as soluções não dominadas encontradas e sorteando os líderes dentro dele. A implementação "
        "está em <font name='Mono'>mpso/mopso.py</font> e não depende do problema de conversores."))
    c.append(Paragraph("Movimento das partículas", h2))
    c.append(eq(r"v_i \leftarrow w\,v_i + c_1 r_1\,(p_i - x_i) + c_2 r_2\,(l_i - x_i), \qquad x_i \leftarrow x_i + v_i"))
    c.append(P(
        "<i>p<sub>i</sub></i> é a melhor posição pessoal, <i>l<sub>i</sub></i> o líder sorteado no arquivo, "
        "<i>r<sub>1</sub></i> e <i>r<sub>2</sub></i> números aleatórios entre 0 e 1. A inércia <i>w</i> cai "
        "linearmente de 0,9 para 0,4 ao longo das iterações (exploração no início, refinamento no fim), com "
        "<i>c<sub>1</sub></i> = <i>c<sub>2</sub></i> = 1,5. A velocidade é limitada a 25 % da faixa de cada "
        "variável; a partícula que sai do domínio volta para a borda com a velocidade invertida e reduzida."))
    c.append(Paragraph("Dominância com restrições", h2))
    c.append(P(
        "Um projeto A domina B quando não é pior em nenhum objetivo e é melhor em pelo menos um. As "
        "restrições entram pelas regras de viabilidade de Deb: (i) projeto viável sempre domina inviável; "
        "(ii) entre dois inviáveis, domina o de menor violação total; (iii) entre dois viáveis vale a "
        "dominância de Pareto. Assim não é preciso ajustar pesos de penalidade."))
    c.append(Paragraph("Arquivo externo e escolha do líder", h2))
    c.append(P(
        "A cada iteração as novas posições são juntadas ao arquivo, os dominados são removidos e projetos "
        "repetidos (comuns com variáveis discretas) são eliminados. Se o arquivo passa de 100 soluções, "
        "remove-se uma a uma a de menor <b>distância de multidão</b> (a que está na região mais povoada da "
        "frente). O líder de cada partícula é escolhido por torneio binário no arquivo, vencendo a solução "
        "de maior distância de multidão; isso puxa o enxame para os trechos menos explorados e espalha a "
        "frente."))
    c.append(Paragraph("Mutação", h2))
    c.append(P(
        "Uma fração das partículas tem uma variável perturbada a cada iteração; a probabilidade começa em "
        "50 % e decai até um piso de 10 %. Variáveis contínuas recebem uma perturbação local cujo alcance "
        "diminui com o tempo. <b>Índices de catálogo são sorteados em toda a faixa</b>, porque peças vizinhas "
        "na tabela não são necessariamente parecidas e um passo \"local\" no índice não tem o mesmo sentido."))
    c.append(Paragraph("Execuções múltiplas", h2))
    c.append(P(
        "Cada topologia é otimizada três vezes com sementes diferentes (200 partículas × 500 iterações cada, "
        "cerca de 300 mil avaliações no total) e as três frentes são fundidas em uma. Isso custa cerca de "
        "30 s por topologia e reduz a dependência da semente, discutida na seção 7."))
    c.append(Paragraph("Validação do algoritmo", h2))
    c.append(P(
        "Antes de aplicar aos conversores, o MOPSO foi testado em problemas de referência com frente "
        "conhecida (<font name='Mono'>tests/test_mopso.py</font>): no ZDT1 com 10 variáveis a frente obtida "
        "fica a menos de 0,02 da frente analítica (mediana) e cobre toda a sua extensão; no problema com "
        "restrições de Binh-Korn o arquivo final é todo viável e nenhuma de 20 mil amostras viáveis o domina. "
        "Os 29 testes do projeto passam."))

    # ------------------------------------------------------------------ 3
    c.append(CondPageBreak(10 * cm))
    c.append(Paragraph("3. Formulação do problema de projeto", h1))
    c.append(Paragraph("Variáveis de decisão", h2))
    c.append(tabela([
        ["Variável", "Tipo", "Faixa padrão", "Observação"],
        ["Frequência de comutação", "contínua (log)", "50 kHz – 1 MHz", "todas as topologias"],
        ["Ondulação de corrente r = ΔI/I", "contínua", "0,10 – 1,00", "define a indutância em Vin nominal"],
        ["Densidade de corrente J", "contínua", "2 – 10 A/mm²", "seção do cobre de todos os enrolamentos"],
        ["Chave", "índice de catálogo", f"{n_mos} MOSFETs", "ordenados por tensão e resistência"],
        ["Retificador", "índice de catálogo", f"{n_dio} diodos + {n_mos} MOSFETs", "MOSFET = retificação síncrona"],
        ["Núcleo do indutor", "índice de catálogo", f"{n_nuc} núcleos", "ordenados por volume"],
        ["Material magnético", "índice de catálogo", "5 ferrites", "comum a indutor e transformador"],
        ["Relação de espiras n = Np/Ns", "contínua (log)", "0,1 – 10", "só topologias isoladas"],
        ["Fluxo CA de pico no transformador", "contínua", "0,02 – 0,30 T", "forward, push-pull, ponte"],
        ["Núcleo do transformador", "índice de catálogo", f"{n_nuc} núcleos", "forward, push-pull, ponte"],
    ], [0.29, 0.18, 0.22, 0.31]))
    c.append(P(
        "São 7 variáveis nas topologias não isoladas, 8 no flyback e 10 nas demais isoladas. Os bancos de "
        "capacitores não são variáveis do enxame: dado o ponto de operação, o menor banco que atende aos "
        "requisitos é determinado diretamente (seção 4.4)."))
    c.append(Paragraph("Objetivos (todos minimizados)", h2))
    c.append(eq(r"f_1 = m_{total}\;[\mathrm{g}], \qquad f_2 = V_{total}\;[\mathrm{cm^3}], \qquad "
                r"f_3 = 100\,(1-\eta)\;[\%], \quad \eta = \frac{P_o}{P_o + P_{perdas}}"))
    c.append(P(
        "O rendimento é calculado em tensão de entrada nominal e carga nominal. Massa e volume somam os "
        "componentes de potência, multiplicados por fatores de empacotamento (1,3 na massa para placa, solda "
        "e fixação; 2,0 no volume), mais uma placa-base de alumínio cuja área é proporcional às perdas no "
        "pior caso (0,3 W/cm², 2 mm de espessura). É essa placa que liga perdas a massa e volume; os três "
        "números são genéricos e ficam no YAML."))
    c.append(Paragraph("Restrições", h2))
    c.append(P(
        "Cada projeto é avaliado em três tensões de entrada (mínima, nominal e máxima) e as restrições usam "
        "o pior caso. Cada uma é normalizada (violação relativa) e a violação total é a soma das parcelas "
        "positivas:"))
    c.append(B("tensão de bloqueio ≤ 80 % de V<sub>DS</sub> (MOSFET) ou 75 % de V<sub>RRM</sub> (diodo), com "
               "fator de sobretensão de 1,3 nas topologias isoladas;"))
    c.append(B("corrente de pico ≤ 75 % de I<sub>D</sub>; corrente média do diodo ≤ 75 % de I<sub>F</sub>;"))
    c.append(B("temperatura de junção ≤ 110 °C (ou T<sub>j,max</sub> − 40 °C), a partir da placa-base a 60 °C;"))
    c.append(B("magnéticos: cobre cabe na janela, fluxo abaixo de 75 % de B<sub>sat</sub> a 100 °C e "
               "temperatura ≤ 110 °C;"))
    c.append(B("razão cíclica máxima: 0,90 (não isolados), 0,70 (flyback), 0,45 (forward, push-pull e ponte);"))
    c.append(B("existência de capacitor com tensão suficiente (60 % da nominal)."))
    c.append(P(
        "Os fatores de redução são da ordem dos usados em projetos espaciais (ECSS-Q-ST-30-11), mas foram "
        "colocados como valores típicos: confira a norma e a revisão aplicáveis ao seu projeto."))

    # ------------------------------------------------------------------ 4
    c.append(Paragraph("4. Modelos", h1))
    c.append(Paragraph("4.1 Topologias", h2))
    c.append(P(
        "Cada topologia é uma classe em <font name='Mono'>conversores/topologias.py</font> que converte o "
        "ponto de operação nos esforços de cada componente, em condução contínua e com componentes ideais: "
        "razão cíclica, corrente média, eficaz e de pico em chaves, retificadores e enrolamentos, tensões de "
        "bloqueio, volt-segundos no transformador e corrente eficaz nos capacitores. Os modelos de perdas, "
        "massa e volume são comuns a todas."))
    c.append(tabela([
        ["Topologia", "Ganho (CCM)", "Tensão na chave", "Magnéticos", "Chaves / retificadores"],
        ["Buck", "D", "Vin", "indutor", "1 / 1"],
        ["Boost", "1/(1−D)", "Vo", "indutor", "1 / 1"],
        ["Buck-boost", "D/(1−D)", "Vin + Vo", "indutor", "1 / 1"],
        ["Flyback", "D/[n(1−D)]", "Vin + n·Vo", "indutor acoplado", "1 / 1"],
        ["Forward", "D/n", "2·Vin", "transformador + indutor", "1 / 2"],
        ["Push-pull", "2D/n", "2·Vin", "transformador + indutor", "2 / 2"],
        ["Ponte completa", "2D/n", "Vin", "transformador + indutor", "4 / 2"],
    ], [0.18, 0.15, 0.17, 0.27, 0.23]))
    c.append(P("Como exemplo, no buck a indutância e a ondulação valem:"))
    c.append(eq(r"L = \frac{V_o\,(1 - V_o/V_{in,nom})}{r\,I_o\,f_s}, \qquad "
                r"\Delta I = \frac{V_o\,(1-D)}{L\,f_s}, \qquad I_{chave,rms} = \sqrt{D\left(I_o^2 + \Delta I^2/12\right)}"))

    c.append(Paragraph("4.2 Semicondutores", h2))
    c.append(P("Para um MOSFET como chave principal (comutação dissipativa):"))
    c.append(eq(r"P = I_{rms}^2\,R_{DS(on)}\,k_T + \frac{1}{2}\,V\,(I_{liga}+I_{desl})\,t_c\,f_s + E_{oss}(V)\,f_s + Q_g\,V_{drv}\,f_s"))
    c.append(eq(r"t_c = \frac{Q_{gd}}{I_g}, \qquad E_{oss}(V) = \frac{1}{3}\,Q_{oss,ref}\,V\,\sqrt{V/V_{ref}}"))
    c.append(P(
        "<i>k<sub>T</sub></i> é o aumento de R<sub>DS(on)</sub> com a temperatura, <i>I<sub>g</sub></i> a "
        "corrente média do driver (1 A) e a expressão de E<sub>oss</sub> supõe C<sub>oss</sub> proporcional a "
        "V<super>−1/2</super>. Na retificação síncrona não há sobreposição tensão-corrente, mas entram a "
        "condução do diodo de corpo no tempo morto (V<sub>SD</sub>·I·2·t<sub>m</sub>·f<sub>s</sub>) e a "
        "recuperação reversa (Q<sub>rr</sub>·V·f<sub>s</sub>), que é nula nos dispositivos GaN. Para diodos, "
        "P = V<sub>F0</sub>·I<sub>med</sub> + r<sub>d</sub>·I<sub>rms</sub>² mais a parcela capacitiva. A "
        "temperatura de junção é T<sub>base</sub> + P·(R<sub>th,jc</sub> + R<sub>th,cs</sub>), com "
        "R<sub>th,cs</sub> = 2 K/W por dispositivo."))

    c.append(Paragraph("4.3 Magnéticos", h2))
    c.append(P(
        "O indutor é projetado com entreferro no núcleo e material escolhidos pelo enxame. O número de "
        "espiras é o mínimo que evita saturação e o entreferro é o necessário para obter a indutância:"))
    c.append(eq(r"N = \left\lceil \frac{L\,I_{pico}}{B_{max}\,A_e} \right\rceil, \qquad "
                r"l_g = \frac{\mu_0 N^2 A_e}{L} - \frac{l_e}{\mu_i}, \qquad A_{cu} = \frac{I_{rms}}{J}, \qquad "
                r"N A_{cu} \leq k_u A_w"))
    c.append(P("As perdas no núcleo usam o ajuste de Steinmetz com temperatura publicado pela Ferroxcube, e as "
               "do cobre separam a componente contínua da alternada:"))
    c.append(eq(r"P_v = C_m\, f^{\,x}\, \hat{B}^{\,y}\,(c_{t0} - c_{t1}T + c_{t2}T^2), \qquad "
                r"P_{cu} = R_{cc}\left(I_{cc}^2 + F_r\, I_{ca,rms}^2\right), \qquad R_{cc} = \rho\,\frac{N\,l_{esp}}{A_{cu}}"))
    c.append(P(
        "<i>F<sub>r</sub></i> é o fator de efeito pelicular de um fio elementar de 0,1 mm (fio litz). No "
        "transformador o fluxo CA de pico é variável de decisão: o primário recebe "
        "N<sub>p</sub> = ⌈V·t<sub>on</sub>/(2·B·A<sub>e</sub>)⌉ espiras, os enrolamentos são arredondados para "
        "inteiros e as perdas são calculadas com o fluxo resultante. A elevação de temperatura usa a "
        "resistência térmica empírica R<sub>th</sub> ≈ 53·V<sub>e</sub><super>−0,54</super> K/W "
        "(V<sub>e</sub> em cm³). A massa é a do núcleo mais o cobre; o volume é a caixa envolvente do núcleo."))

    c.append(Paragraph("4.4 Capacitores", h2))
    c.append(P(
        "Para cada peça do catálogo com tensão suficiente calcula-se o número de unidades em paralelo que "
        "atende, ao mesmo tempo, à capacitância (metade da ondulação admitida), à queda na ESR (a outra "
        "metade) e à corrente eficaz nominal; fica o banco de menor volume. Nos cerâmicos a capacitância é "
        "reduzida por um fator de polarização CC."))

    # ------------------------------------------------------------------ 5
    c.append(Paragraph("5. Catálogos de componentes e origem dos dados", h1))
    c.append(P(
        "Os dados foram extraídos dos datasheets dos fabricantes, baixados durante a montagem do projeto. "
        "Cada CSV em <font name='Mono'>data/</font> tem a coluna <font name='Mono'>fonte</font> com o documento "
        "de origem e a coluna <font name='Mono'>obs</font> dizendo o que <b>não</b> veio do datasheet."))
    c.append(tabela([
        ["Catálogo", "Peças", "Lido do datasheet", "Estimado ou derivado"],
        ["mosfets.csv",
         "Si: Infineon OptiMOS 100–250 V. GaN: EPC 100/200 V, GaN Systems. SiC: Wolfspeed. "
         "Rad-hard: Infineon IRHNJ/IRHNA e EPC7004/7007/7018.",
         "V<sub>DS</sub>, I<sub>D</sub>, R<sub>DS(on)</sub> máx., Q<sub>g</sub>, Q<sub>gd</sub>, Q<sub>oss</sub>, "
         "Q<sub>rr</sub>, V<sub>SD</sub>, R<sub>th,jc</sub>; massa dos encapsulamentos herméticos.",
         "Fator térmico de R<sub>DS(on)</sub> (típico, exceto GaN Systems e Wolfspeed); massa de "
         "encapsulamentos plásticos e de pastilha; Q<sub>oss</sub> dos rad-hard a partir de C<sub>oss</sub>."],
        ["diodos.csv", "Schottky onsemi, Infineon HiRel (herméticos) e SiC Wolfspeed.",
         "V<sub>RRM</sub>, I<sub>F</sub>, pontos de V<sub>F</sub> a 125 °C, R<sub>th</sub>, massa.",
         "V<sub>F0</sub> e r<sub>d</sub> ajustados a dois pontos; carga capacitiva de parte dos diodos."],
        ["nucleos.csv", "Ferroxcube ETD, E, EFD, PQ e RM.",
         "A<sub>e</sub>, l<sub>e</sub>, V<sub>e</sub>, massa e dimensões.",
         "Área de janela, comprimento médio da espira e caixa envolvente, calculados das dimensões "
         "(<font name='Mono'>ferramentas/gerar_nucleos.py</font>)."],
        ["materiais_magneticos.csv", "3C90, 3C94, 3F3, 3F36, 3F4.",
         "Coeficientes de perdas por faixa de frequência, B<sub>sat</sub> a 100 °C, µ<sub>i</sub>.", "—"],
        ["capacitores.csv", "Tântalo Kyocera AVX TPS e polímero Vishay T55; cerâmicos TDK e Murata.",
         "Tântalo: capacitância, tensão, ESR, corrente de ondulação e dimensões.",
         "Massa de todos. <b>Cerâmicos: ESR, corrente de ondulação e fator de polarização CC são valores "
         "típicos e os códigos não foram conferidos em datasheet.</b>"],
    ], [0.17, 0.25, 0.29, 0.29]))
    c.append(P(
        "Uma verificação feita: o ajuste de perdas da Ferroxcube para o 3C94 dá 84 kW/m³ a 100 kHz e 100 mT, "
        "contra ≈ 50 kW/m³ do datasheet atual do material, ou seja, superestima em cerca de 1,7 vez (lado "
        "conservador). Para 3F3, 3F36 e 3F4 a diferença ficou dentro de um fator 1,8 nos pontos testados."))

    # ------------------------------------------------------------------ 6
    c.append(Paragraph("6. Resultados dos dois exemplos", h1))
    c.append(P(
        "Os números abaixo servem para mostrar o funcionamento do código. Eles dependem dos valores "
        "genéricos de especificação, dos fatores de empacotamento e das simplificações da seção 7, e não "
        "devem ser lidos como previsão de um conversor real."))
    for nome, texto in [("satelite_28V_12V_100W", "22–38 V → 12 V, 100 W"),
                        ("satelite_28V_50V_150W", "22–38 V → 50 V, 150 W")]:
        pasta = RAIZ / "resultados" / nome
        c.append(CondPageBreak(12 * cm))
        c.append(Paragraph(f"Exemplo: {texto}", h2))
        c.append(tabela_resumo(nome))
        c.append(figura(pasta / "pareto_por_topologia.png",
                        f"Frentes de Pareto ({texto}). Cada painel destaca uma topologia; a cor indica o volume "
                        "e os pontos cinza são as frentes das demais, para comparação."))
        c.append(figura(pasta / "comparacao_topologias.png",
                        f"Melhor valor de cada objetivo por topologia ({texto})."))
    c.append(P(
        "Nos dois casos a topologia não isolada direta (buck para 12 V, boost para 50 V) domina as demais nos "
        "três objetivos, como esperado quando não se exige isolação. Entre as isoladas, a ponte completa e o "
        "push-pull chegam aos maiores rendimentos e o flyback fica limitado pela energia de dispersão "
        "dissipada no grampeador (2 % da indutância de magnetização). Em todas as frentes aparece o mesmo "
        "compromisso: frequência alta reduz magnéticos e capacitores, mas aumenta as perdas."))
    c.append(Paragraph("Três projetos da frente do buck (12 V, 100 W)", h2))
    c.append(tabela_projetos("satelite_28V_12V_100W", "buck"))
    c.append(P(
        "O otimizador escolheu transistores GaN em toda a frente do buck, porque o catálogo completo estava "
        "liberado. Com <font name='Mono'>somente_rad_hard: true</font> no YAML a busca fica restrita às peças "
        "qualificadas para radiação. O grande número de capacitores cerâmicos de entrada nos projetos de "
        "baixa frequência vem da ondulação de 1 % pedida na entrada sem filtro LC e da redução de tensão de "
        "60 %, que exclui os tântalos do barramento de 38 V."))
    c.append(figura(RAIZ / "resultados" / "satelite_28V_12V_100W" / "convergencia_buck.png",
                    "Convergência de uma das três execuções do buck: melhor valor de cada objetivo no arquivo e "
                    "número de soluções armazenadas."))

    # ------------------------------------------------------------------ 7
    c.append(Paragraph("7. Limitações e o que conferir antes de usar em um projeto real", h1))
    c.append(Paragraph("Do modelo", h2))
    c.append(B("Só condução contínua, carga nominal e regime permanente; não há carga leve, transitórios nem "
               "malha de controle."))
    c.append(B("Sem filtro de entrada (EMI), sem snubbers e sem circuito de partida; o grampeador do flyback "
               "aparece só como perda."))
    c.append(B("Perdas no núcleo pela fórmula de Steinmetz com a amplitude CA, sem correção para forma de onda "
               "não senoidal nem para polarização CC."))
    c.append(B("Cobre só com efeito pelicular no fio elementar; o efeito de proximidade, que costuma dominar em "
               "alta frequência, não é modelado. As perdas nos enrolamentos estão subestimadas acima de "
               "algumas centenas de kHz."))
    c.append(B("Comutação dissipativa com tempos estimados por Q<sub>gd</sub>/I<sub>g</sub>; indutâncias "
               "parasitas e comutação suave não entram."))
    c.append(B("A relação de espiras elétrica é contínua, mas os enrolamentos são inteiros; com poucas espiras "
               "a relação construída pode diferir da usada nas contas dos esforços."))
    c.append(B("Um dispositivo por posição (sem paralelismo) e mesmo material no indutor e no transformador."))
    c.append(B("Modelo térmico de uma resistência por componente até a placa-base; fatores de empacotamento e "
               "placa-base são genéricos."))
    c.append(Paragraph("Do otimizador", h2))
    c.append(P(
        "O PSO é estocástico e os índices de catálogo criam regiões viáveis estreitas. Medindo a repetição "
        "com sementes diferentes nas topologias isoladas, os extremos das frentes variaram menos de 3 % na "
        "maioria dos casos. As exceções medidas foram as perdas mínimas do forward de 12 V (8,5 % entre "
        "execuções únicas) e a menor massa do push-pull de 50 V, que variou cerca de 11 % mesmo com três "
        "execuções fundidas: o melhor projeto usa o menor núcleo no limite de janela e de temperatura, e nem "
        "toda execução o encontra. "
        "Se um extremo da frente for importante, aumente <font name='Mono'>execucoes</font> no YAML e compare "
        "sementes."))
    c.append(Paragraph("Próximos passos sugeridos", h2))
    c.append(B("Trocar a especificação e os fatores do YAML pelos seus e conferir as colunas estimadas dos CSVs."))
    c.append(B("Validar dois ou três projetos da frente em simulação (PLECS) antes de confiar nas tendências."))
    c.append(B("Acrescentar efeito de proximidade (Dowell) e iGSE nos magnéticos, e pontos de carga parcial "
               "no rendimento."))
    c.append(B("Incluir filtro de entrada e topologias de interesse para PCDU que não entraram nesta versão."))

    # ------------------------------------------------------------------ 8
    c.append(CondPageBreak(10 * cm))
    c.append(Paragraph("8. Arquivos do projeto", h1))
    c.append(tabela([
        ["Arquivo", "Função"],
        ["main.py", "Linha de comando: roda o MOPSO por topologia e grava CSVs e figuras em resultados/."],
        ["problema.py", "Variáveis de decisão, objetivos e restrições; liga o enxame aos modelos."],
        ["mpso/mopso.py", "Algoritmo MOPSO genérico (arquivo, líderes, mutação, fusão de execuções)."],
        ["conversores/topologias.py", "Equações de regime das sete topologias."],
        ["modelos/", "semicondutores.py, magneticos.py, capacitores.py e catalogo.py."],
        ["data/", "Catálogos CSV de componentes e a lista de topologias."],
        ["config/", "Especificações de exemplo em YAML (onde entram os seus valores)."],
        ["graficos.py", "Figuras das frentes, comparação e convergência."],
        ["tests/", "29 testes: MOPSO em problemas de referência e consistência dos modelos."],
        ["ferramentas/", "gerar_nucleos.py (catálogo de núcleos) e gerar_pdf.py (este documento)."],
        ["README.md, requirements.txt", "Instruções resumidas e versões das bibliotecas."],
    ], [0.30, 0.70]))
    c.append(Paragraph("Referências", h2))
    for ref in [
        "C. A. Coello Coello, G. T. Pulido, M. S. Lechuga, \"Handling multiple objectives with particle swarm "
        "optimization\", IEEE Trans. Evolutionary Computation, 8(3), 2004.",
        "C. R. Raquel, P. C. Naval, \"An effective use of crowding distance in multiobjective particle swarm "
        "optimization\", GECCO 2005.",
        "K. Deb, \"An efficient constraint handling method for genetic algorithms\", Computer Methods in "
        "Applied Mechanics and Engineering, 186, 2000.",
        "Ferroxcube, \"Design of Planar Power Transformers\" (tabela de coeficientes de perdas) e folhas de "
        "material 3C90, 3C94, 3F3, 3F36 e 3F4.",
        "Datasheets dos fabricantes citados na coluna <font name='Mono'>fonte</font> dos catálogos (Infineon, "
        "EPC, Wolfspeed, onsemi, Ferroxcube, Kyocera AVX, Vishay).",
    ]:
        c.append(B(ref))
    return c


def main():
    doc = SimpleDocTemplate(str(SAIDA), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm,
                            title="MOPSO para conversores CC-CC", author="Projeto teste_mpso")
    doc.build(conteudo(), onFirstPage=rodape, onLaterPages=rodape)
    print(f"PDF gravado em {SAIDA}")


if __name__ == "__main__":
    main()
