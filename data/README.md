# Catálogos de componentes (`data/`)

Catálogos lidos por `modelos/catalogo.py`, um componente por linha. A coluna
`fonte` traz a URL do datasheet consultado (ou o nome do arquivo, nas linhas
mais antigas), e `obs` diz quais campos foram estimados e como. Os valores
foram coletados em 2026-12 para o TCP isolado; a janela de interesse está na
seção 6.

## 1. Resumo

| Catálogo | Arquivo | Itens | Rad-hard / hi-rel | Campos mais estimados |
|---|---|---|---|---|
| MOSFETs | `mosfets.csv` | **216** (155 Si, 60 GaN, 1 SiC) | 57 (38 Si, 19 GaN) | `fator_rds_tj`, massa/volume, parte do `qoss` a partir de Coss |
| Diodos | `diodos.csv` | **106** (96 Schottky Si, 7 ultrarrápidos, 3 SiC) | 22 | Cj lido de curvas, algumas massas |
| Capacitores | `capacitores.csv` | **179** (80 MLCC, 99 eletrolíticos) | séries T54/T55x/TCH/ESCC/S02A | **ESR e irms dos MLCC** (calculados, não lidos) |
| Núcleos | `nucleos.csv` (gerado) | **94** (+15 toroides desligados) | — | massa dos EQ |
| Materiais magnéticos | `materiais_magneticos.csv` | **8** | — | — |
| Topologias | `topologias.csv` | **9** | — | — |

## 2. MOSFETs (`mosfets.csv`)

**Tensão nominal ($V_{DS}$):**

| 40–60 V | 80 V | 100 V | 120 V | 150 V | 170–200 V | 250 V | 300 V | ≥ 500 V |
|---|---|---|---|---|---|---|---|---|
| 7 | 10 | 87 | 3 | 37 | 44 | 17 | 8 | 3 |

- $R_{DS(on)}$ vai de 1,0 a 270 mΩ.
- **Fabricantes:** Infineon (65), EPC (36), Infineon HiRel (34), onsemi (15),
  STMicroelectronics (10), EPC Space (10), Texas Instruments (9),
  Alpha & Omega (9), Vishay (6), GaN Systems/Infineon (4), Diodes Inc (4),
  MCC (4), Renesas (4), Toshiba (3), Wolfspeed, Rohm e Innoscience (1 cada).
- **Rad-hard:**
  - Infineon HiRel R5/R6/R7/R9 (SMD-0.5, SMD-2, SupIR-SMD, TO-254AA, TO-257AA);
  - ESCC BUY25CS/BUY15CS;
  - ST STRH;
  - EPC Space (FBG, EPC7xxx em encapsulamento hermético) e EPC7xxx;
  - Renesas ISL7002xSEH;
  - Infineon CoolGaN IRTG ("radiation tolerant").

**Convenções das colunas:**

| Coluna | Significado |
|---|---|
| `id_A` | corrente contínua a $T_c$ = 25 °C; quando limitada pelo encapsulamento, `obs` avisa |
| `rds_on_mohm` | valor máximo a 25 °C na tensão de gate `vdrv_V` (10 V Si, 5 V GaN, 12 V na maioria dos rad-hard) |
| `fator_rds_tj` | $R_{DS(on)}$(≈125 °C) / $R_{DS(on)}$(25 °C). Típico quando não lido: 1,7 (100 V), 1,8 (150 V), 1,9 (200 V), 2,0 (≥ 250 V), 1,6–1,7 (GaN) |
| `qoss_nC`, `vref_qoss_V` | $Q_{oss}$ na tensão de referência (o modelo escala com $\sqrt{V/V_{ref}}$). Sem $Q_{oss}$ no datasheet: $2\,C_{oss}(V)\,V$ ou $C_{oss,eff}\,V$ |
| `qrr_nC` | carga de recuperação do diodo de corpo (GaN = 0) |
| `rth_jc_KW` | junção–cápsula máximo (GaN LGA: junção–placa quando é o único dado) |
| `massa_g`, `volume_mm3` | corpo sem terminais |

## 3. Diodos (`diodos.csv`)

**Tensão nominal ($V_{RRM}$):**

| 45 V | 100 V | 120 V | 150 V | 170 V | 200 V | 250 V | 650 V |
|---|---|---|---|---|---|---|---|
| 3 | 40 | 6 | 38 | 3 | 12 | 1 | 3 |

- **Corrente** (`if_A`, por perna): 14 abaixo de 10 A, 40 entre 10 e 20 A, 44
  entre 20 e 40 A e 8 acima de 40 A.
- **Fabricantes:** STMicroelectronics (36), Vishay (35), onsemi (15),
  Infineon HiRel (15), Sensitron (3), Wolfspeed e Infineon (1 cada).
- **Peças duplas** (catodo comum): 76 linhas `(por perna)` e 2 linhas
  `(2 pernas em paralelo)`.

**Nível de evidência dos 22 rad-hard.** Todos têm `rad_hard = 1`, então
`somente_rad_hard: true` aceita todos:

| Evidência | Peças |
|---|---|
| ESCC + TID 3 Mrad(Si) | STPS40A/60A/80A150CHR, STTH40200CHR, STTH60200CHR |
| Número JANS | 12CLQ150, 12CGQ150, 16CYQ150C, 30CLJQ100, 35CGQ100 |
| Triagem nível S / JANS listada no datasheet | 30CNKCQ100, 30LJQ100, 45CIQ100, 75LQ150, 90CLQ100 |
| Nível S só "via SCD" | 35CGQ150, 35GQ150, 80CLQ150 |
| Hermético com opção de triagem MIL-PRF-19500 S | SHD119444, SHD119446 |
| Hermético HiRel, sem dados de radiação no datasheet | 35CLQ045, 16CYQ100C |

**Convenções das colunas:**

| Coluna | Significado |
|---|---|
| `vf0_V`, `rd_mohm` | modelo linear $V_F = V_{F0} + r_d I$ por dois pontos da curva a 125 °C, perto de $I_F/2$ e $I_F$. Os dois pontos estão em `obs` |
| `qc_nC`, `vref_qc_V` | $Q_c = 2\,C_j(V)\,V$ na tensão de referência. SiC: $Q_c$ do datasheet. Ultrarrápidos: $Q_{rr}$ nas condições escritas em `obs` |
| `rth_jc_KW` | por perna (`obs` avisa quando é junção–terminal ou quando foi tomado como 2 × o valor do encapsulamento) |

## 4. Capacitores (`capacitores.csv`)

**Tecnologias:**

| Tecnologia | Linhas |
|---|---|
| MLCC X7R / X7S / X7T / X5R | 37 |
| MLCC empilhados (X7R, X7S, X7T, C0G) | 33 |
| MLCC C0G em chip | 5 |
| Tântalo polímero | 60 |
| Tântalo MnO2 | 24 |
| Tântalo úmido | 10 |
| Alumínio polímero | 10 |

O modelo só reconhece um capacitor como cerâmico se `tecnologia` começa com
`MLCC`. Esses recebem `derating.tensao_ceramico`; todos os outros recebem
`tensao_tantalo`.

**Tensão nominal:**

| 16–25 V | 35–40 V | 50 V | 60–63 V | 75–80 V | 100 V | 125 V | 200 V | 250 V |
|---|---|---|---|---|---|---|---|---|
| 8 | 22 | 33 | 21 | 17 | 41 | 3 | 13 | 17 |

- **Fabricantes:** KEMET (57), Vishay (46), TDK (28), Kyocera AVX (22),
  Murata (11), Panasonic (10), Knowles Syfer (5).
- **Hi-rel/espaciais:**
  - KEMET T540/T541/T550/T551/T555/T556 e T493;
  - Vishay T54/T55/T56/T59/T97 e úmidos ST/STE/T16;
  - AVX TCH e ESCC 3009/041;
  - Knowles Syfer S02A (ESCC 3009).

**Campos estimados:**

- **ESR e irms dos MLCC.** São calculados, não lidos: ESR =
  DF/(2πfC) + R do eletrodo, e irms para 20 °C de elevação com Rth por
  tamanho de caixa. Os simuladores dos fabricantes (SimSurfing, TDK, K-SIM)
  não puderam ser acessados. Na única comparação com gráfico KEMET, o modelo
  ficou dentro de ~1,5×.
- **`fator_c_efetiva`.** Típico de DC-bias em todos os MLCC não-C0G (75
  linhas). C0G = 1,0; não cerâmicos = 1,0.
- **Massa.** Estimada como volume × 5,8 g/cm³ (MLCC) ou volume × 4,4 g/cm³
  (tântalo em chip) quando o datasheet não informa.

**Condições de irms diferentes entre linhas** (o otimizador trata todas como
equivalentes):

| Condição | Séries |
|---|---|
| 25 °C, 100 kHz | T493, T97, TCH; TPS: TPSV686K035, TPSE336K035, TPSD226K035, TPSV156K050, TPSE106K050 |
| 45 °C, 100 kHz | T540/T541, T56 |
| 85 °C, 40 kHz | T550/T551, tântalo úmido |
| 85 °C, 100 kHz | demais TPS (TPSD107K016 a TPSD336K035) |
| até 105 °C, 100 kHz | OS-CON |

## 5. Núcleos e materiais

**`nucleos.csv` é gerado; não edite à mão.** Rode
`python ferramentas/gerar_nucleos.py`: Aw, MLT e a caixa envolvente são
derivados das dimensões nominais. O gerador guarda as dimensões de cada núcleo
e a URL do datasheet (Ferroxcube Pr_ds e TDK).

**Famílias:**

| E (inclui planares) | PQ | RM | ER | ETD | P | E+I planar | EQ | EC | PM | EFD | U | EP |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 | 10 | 9 | 9 | 7 | 7 | 7 | 4 | 4 | 4 | 3 | 3 | 2 |

- $V_e$ vai de 960 mm³ (E18/4/10) a 133 000 mm³ (PM87/70).
- **Toroides** (15 anéis TDK, R20 a R68) estão no gerador com
  `INCLUIR_TOROIDES = False`. O projeto de indutor do modelo calcula um
  entreferro, e toroides de ferrite não o admitem.
- **Massa dos EQ** é estimada como $V_e$ × 5,83 g/cm³ / 2, porque os
  datasheets não a informam.
- **Disponibilidade:** os PDFs TDK de anéis e ELP trazem aviso de
  descontinuação de alguns códigos (2026-12).

**`materiais_magneticos.csv`:** perdas na forma de Ferroxcube,
$P_v = C_m f^x B^y (c_{t2}T^2 - c_{t1}T + c_{t0})$, com $f$ em Hz e $B$ em T.
O resultado sai em kW/m³; `perdas_volumetricas` multiplica por 10³. Só entram
materiais com coeficientes publicados nessa forma:

| Material | Faixa | Bsat (100 °C) | Origem dos coeficientes |
|---|---|---|---|
| 3C90 | 20–200 kHz | 0,38 T | Ferroxcube, nota de transformadores planares |
| 3C94 | 20–400 kHz | 0,38 T | idem |
| 3F3 | 0,1–1 MHz | 0,37 T | idem |
| 3F4 | 0,5–3 MHz | 0,35 T | idem |
| 3F36 | 0,1–1,2 MHz | 0,42 T | brochura 3F36 |
| 3F35 | 0,1–1,2 MHz | 0,42 T | brochura 3F36 (2014) |
| 3C30 | 20–200 kHz | 0,44 T | nota de planares (material antigo) |
| R_Magnetics | 20–500 kHz | 0,375 T | conversão exata do boletim Magnetics FC-S7 (1999) |

Não entraram 3C91–3C98, 3F45, 3F46, 4F1, TDK N87/N95/N97/PC95/PC200 e
Magnetics P/F/L. Para eles só há curvas ou pontos isolados, e ajustar os
coeficientes seria inventar dados.

## 6. Janela de aplicação (TCP isolado, n = 1)

| Conversor | Chave ($V$ ideal → nominal mínimo) | Pico na chave | Diodo | Capacitor série |
|---|---|---|---|---|
| SEPIC, 700 W | 86 V → 150 V | ≈ 54 A | 86 V, 25 A médios | C1 ≈ 24 A eficazes |
| Ćuk, 300 W | 118 V → 200 V | ≈ 17 A | 118 V, 6 A médios | C1a = C1b ≈ 7,6 A eficazes |
| Flyback, 700 W | 88 V → 150 V | ≈ 46 A | 88 V, 25 A médios | — |

O nominal mínimo inclui o fator de sobretensão 1,3 e o derating 0,8. Os
esforços completos estão em `docs/conversores_tcp.md`.

## 7. Pendências conhecidas

- **MBRB20200CT:** a linha usa $C_j$ = 500 pF, mas a curva do datasheet
  (MBR20200CTG, mesma pastilha) indica ≈ 255 pF a 5 V.
- **`qoss` subestimado:** em STW75NF20, STP40NF20, FDP61N20, FDP33N25 e
  IRFB4332 vem de $C_{oss}$ a 25 V, o que subestima a carga na tensão de
  operação.
- **`qrr` em condições diferentes:** ST a 150 °C, Alpha & Omega a 500 A/µs, TI
  a 300 A/µs, a maioria a 25 °C e 100 A/µs.
- **Mesma pastilha em encapsulamentos diferentes:** a contagem de rad-hard
  inclui pares como IRHNA/IRHNS/IRHMS 67260 e EPC7020/EPC7020GSH. São bem
  menos que 57 pastilhas distintas.
- **Derating de tântalo em tudo que não é MLCC:** tântalo úmido e alumínio
  polímero recebem `tensao_tantalo` (0,6).
- **Acabamento:** a maioria das linhas comerciais (TDK, Murata KCM, KEMET KPS
  "C") tem acabamento de estanho puro, com risco de whiskers em aplicação
  espacial. AVX ESCC e Syfer usam estanho-chumbo.
- **Sem dados:** Microchip/Microsemi (JANS 1N58xx, UPR), Nexperia,
  Littelfuse/IXYS, Samsung e Murata KRM/GCM. Os sites recusaram acesso
  automático.

## 8. Como acrescentar um componente

1. Abra o datasheet e preencha **todas** as colunas numéricas. Qualquer texto
   numa coluna numérica é lido como string e quebra o modelo.
2. Siga as convenções das seções 2 a 4. Dê nome a cada campo estimado em `obs`
   e ponha a URL do datasheet em `fonte`.
3. Peças duplas de diodo: uma linha por perna, com o sufixo `(por perna)`.
4. Núcleos: acrescente a tupla de dimensões em `ferramentas/gerar_nucleos.py` e
   rode o gerador.
5. Confira que o catálogo carrega:

   ```bash
   python -c "from modelos.catalogo import Catalogo; c = Catalogo(); print(len(c.mosfets), len(c.capacitores))"
   ```
