# Conversores do TCP isolado no MOPSO: SEPIC, Ćuk e flyback

Este documento descreve como os três modos de operação do conversor de três
portas (TCP) isolado estão modelados no MOPSO: as equações de regime usadas em
`conversores/topologias.py`, os pontos de operação avaliados, os componentes
dimensionados e as limitações de cada modelo. Também explica como rodar os três
casos (arquivos em `config/`).

| Modo | Topologia (`nome`) | Fluxo de potência | Entrada | Saída | Potência |
|---|---|---|---|---|---|
| 1 | SEPIC isolado (`sepic_isolado`) | painel → carga | 31,4–58,1 V (nom. 50 V) | 28 V | 700 W |
| 2 | Ćuk isolado (`cuk_isolado`) | painel → bateria | 31,4–58,1 V (nom. 50 V) | 50–60 V (nom. 56 V) | 300 W |
| 3 | Flyback (`flyback`) | bateria → carga | 50–60 V (nom. 56 V) | 28 V | 700 W |

Nos três casos a relação de espiras é fixa em $n = N_p/N_s = 1$
(`limites_variaveis.relacao_espiras: [1, 1]`). As faixas de tensão do painel e da
bateria vêm dos arquivos de configuração atuais e devem ser revistas quando a
especificação do satélite (CBERS) for fechada.

## 1. Como rodar

```bash
source .venv/bin/activate
python main.py --config config/tcp.yml                          # os três casos
python main.py --config config/tcp.yml --casos cuk_isolado      # um ou mais casos (separados por vírgula)
python main.py --config config/sepic_isolado.yml                # cada caso isolado
python main.py --config config/cuk_isolado.yml
python main.py --config config/flyback.yml
python main.py --config config/tcp.yml --particulas 40 --iteracoes 40 --execucoes 1   # teste rápido
```

`config/tcp.yml` tem as seções `derating`, `projeto`, `limites_variaveis` e
`otimizacao` comuns aos três casos e uma seção `casos`. Cada caso traz a sua
`especificacao` e pode sobrescrever qualquer chave das seções comuns. O flyback,
por exemplo, usa `derating.tensao_diodo: 0.8`, como em `config/flyback.yml`.
Os resultados de cada caso vão para `resultados/tcp/<caso>/`. Os três YAML
individuais têm os mesmos valores e gravam em `resultados/<nome>/`.

### Faixa da bateria (`vout_min`, `vout_max`)

A especificação aceita, opcionalmente, `vout_min` e `vout_max`. Sem essas chaves,
o otimizador avalia três pontos de operação: $V_{in}$ nominal, mínima e máxima.
Com elas, avalia todas as combinações $V_{in} \times V_o$ (9 pontos no Ćuk). O
ponto de índice 0 continua sendo o nominal $(V_{in,nom}, V_o)$:

- o rendimento reportado é o do ponto nominal;
- o pior caso de cada esforço (razão cíclica, tensão e corrente nos
  semicondutores, saturação, temperatura, capacitores) é tomado entre todos os
  pontos;
- a ondulação admitida na saída acompanha $V_o$ de cada ponto;
- as indutâncias são dimensionadas uma única vez, no ponto nominal.

A potência é mantida constante, então a bateria descarregada (50 V) é o ponto de
maior corrente, e a bateria carregada (60 V) é o de maior tensão na chave e no
diodo.

## 2. Convenções comuns

Equações em regime permanente, modo de condução contínua (CCM), com componentes
ideais (as perdas são calculadas depois, em `modelos/`).

| Símbolo | Significado |
|---|---|
| $n = N_p/N_s$ | relação de espiras (fixa em 1) |
| $D$ | razão cíclica da chave |
| $f$ | frequência de chaveamento (variável do enxame, 50–500 kHz) |
| $r$ | ondulação pico a pico relativa de L1 no ponto nominal (variável do enxame) |
| $I_o = P_o/V_o$ | corrente de saída |
| $I_{rms}$ de um pulso trapezoidal | $\sqrt{d\,(I^2 + \Delta I^2/12)}$ (`_trap_rms`) |

Os três conversores têm o mesmo ganho estático:

$$\frac{V_o}{V_{in}} = \frac{D}{n(1-D)} \qquad\Longrightarrow\qquad D = \frac{nV_o}{V_{in} + nV_o}$$

Nos três, a chave e o diodo bloqueiam a mesma tensão ideal

$$V_{ch} = V_{in} + nV_o, \qquad V_{D} = V_o + \frac{V_{in}}{n},$$

que, por serem topologias isoladas, é multiplicada por `fator_sobretensao` (1,3)
antes do derating, para representar o pico causado pela indutância de dispersão.

## 3. SEPIC isolado (painel → carga)

**Circuito:** indutor de entrada L1, chave, capacitor série C1, indutor acoplado
(indutância magnetizante $L_m$, primário e secundário), diodo e capacitor de
saída $C_o$. L1 e o acoplado ficam em núcleos separados (`dois_nucleos = True`).

| Grandeza | Expressão |
|---|---|
| L1 (variável $r$, ponto nominal) | $L_1 = \dfrac{V_{in}D}{r\,(P_o/V_{in})\,f}$ |
| $L_m$ (mesma ondulação relativa de L1) | $L_m = L_1\,\dfrac{nV_o}{V_{in,nom}}$ |
| Corrente média de L1 | $I_{L1} = P_o/V_{in}$ |
| Corrente média magnetizante (primário) | $I_{Lm} = I_o/n$ |
| Ondulações | $\Delta I_{L1} = \dfrac{V_{in}D}{L_1 f}$, $\Delta I_{Lm} = \dfrac{V_{in}D}{L_m f}$ |
| Chave (durante $DT$) | $I_{L1} + I_{Lm}$ |
| Secundário/diodo (durante $(1-D)T$) | $n(I_{L1} + I_{Lm})$ |
| Corrente em C1 | $-I_{Lm}$ durante $DT$, $+I_{L1}$ durante $(1-D)T$ |
| Tensão em C1 | $V_{in}$ |
| C1 mínimo | $C_1 \ge \dfrac{I_{Lm}D}{f\,\Delta V_{C1}}$, com $\Delta V_{C1}$ = `ondulacao_c_acoplamento_pct` × $V_{in}$ |
| Capacitor de entrada | corrente contínua: $I_{rms} = \Delta I_{L1}/\sqrt{12}$, $C \ge \Delta I_{L1}/(8f\Delta V_{in})$ |
| Capacitor de saída | corrente pulsada do diodo: $C \ge I_o D/(f\,\Delta V_o)$ |
| Perda na dispersão | $\tfrac12 L_{lk} I_{pico}^2 f$, com $L_{lk}$ = `indutancia_dispersao_pct` × $L_m$ |

**Esforços com $n = 1$:** calculados pelo código a 200 kHz e $r = 0{,}4$, pior
caso entre os pontos de operação.

| $D$ | $V_{ch}$, $V_D$ | $I_{ch,pico}$ | $I_{ch,rms}$ | $I_{D,med}$ / $I_{D,rms}$ | $I_{C1,rms}$ |
|---|---|---|---|---|---|
| 0,33–0,47 | 86 V | 54 A | 33 A | 25 A / 35 A | 24 A |

C1 conduz cerca de 24 A eficazes, e por isso o banco escolhido costuma ser de
MLCCs em paralelo.

## 4. Ćuk isolado (painel → bateria)

**Circuito:** indutor de entrada L1, chave, capacitor série do primário C1a,
transformador, capacitor série do secundário C1b, diodo, indutor de saída L2 e
capacitor de saída $C_o$ (na porta da bateria). São três magnéticos em três
núcleos: L1 (`indutor`), transformador (`transformador`) e L2 (`indutor_saida`).

As correntes de entrada e de saída são contínuas. C1a e C1b bloqueiam a
componente CC do transformador, que por isso não armazena energia: o fluxo é
alternado e de média nula. A corrente magnetizante é desprezada.

| Grandeza | Expressão |
|---|---|
| L1 (variável $r$, ponto nominal) | $L_1 = \dfrac{V_{in}D}{r\,(P_o/V_{in})\,f}$ |
| L2 (mesma ondulação relativa de L1 no ponto nominal) | $L_2 = L_1\,\dfrac{V_{o,nom}}{n\,V_{in,nom}}$ |
| Correntes médias | $I_{L1} = P_o/V_{in}$, $I_{L2} = I_o$ |
| Tensões nos capacitores série | $V_{C1a} = V_{in}$, $V_{C1b} = V_o$ |
| Tensão em L2 | $V_{in}/n$ durante $DT$; $-V_o$ durante $(1-D)T$ |
| Ondulações | $\Delta I_{L1} = \dfrac{V_{in}D}{L_1 f}$, $\Delta I_{L2} = \dfrac{V_{in}D}{n L_2 f}$ |
| Chave (durante $DT$) | $I_{L1} + I_{L2}/n$ (ondulação $\Delta I_{L1} + \Delta I_{L2}/n$) |
| Diodo (durante $(1-D)T$) | $n I_{L1} + I_{L2}$; média $= I_o$ |
| Corrente em C1a e no primário | $-I_{L2}/n$ durante $DT$, $+I_{L1}$ durante $(1-D)T$ |
| Corrente em C1b e no secundário | $n$ × corrente de C1a |
| C1a mínimo | $C_{1a} \ge \dfrac{(I_o/n)D}{f\,\Delta V_{C1a}}$, com $\Delta V_{C1a}$ = `ondulacao_c_acoplamento_pct` × $V_{in}$ |
| C1b mínimo | $C_{1b} \ge \dfrac{I_o D}{f\,\Delta V_{C1b}}$, com $\Delta V_{C1b}$ = `ondulacao_c_acoplamento_pct` × $V_o$ |
| Transformador | volt-segundo por período $V_{in}D/f$, fluxo bipolar: $B_{pico} = \dfrac{V_{in}D}{2 N_p A_e f}$ |
| Capacitor de entrada | $I_{rms} = \Delta I_{L1}/\sqrt{12}$, $C \ge \Delta I_{L1}/(8f\Delta V_{in})$ |
| Capacitor de saída | $I_{rms} = \Delta I_{L2}/\sqrt{12}$, $C \ge \Delta I_{L2}/(8f\Delta V_o)$ |

O transformador é projetado como os do forward e do push-pull
(`projetar_transformador`): a densidade de fluxo CA de pico
(`limites_variaveis.b_trafo_T`) é variável do enxame e define $N_p$; o núcleo não
tem entreferro.

**Esforços com $n = 1$** (mesmas condições do SEPIC; os 9 pontos $V_{in}\times V_o$):

| $D$ | $V_{ch}$, $V_D$ | $I_{ch,pico}$ | $I_{ch,rms}$ | $I_{D,med}$ / $I_{D,rms}$ | $I_{C1a,rms}$ = $I_{C1b,rms}$ |
|---|---|---|---|---|---|
| 0,46–0,66 | 118 V | 17 A | 12 A | 6 A / 10 A | 7,6 A |

Com o fator de sobretensão de 1,3 e o derating de 0,8, a chave e o diodo
precisam de 200 V nominais.

**Verificação:** em (31,4 V; 50 V), as correntes eficazes calculadas coincidem
com a aproximação de pequena ondulação. Na chave dá $\sqrt{D}(I_{L1}+I_{L2})$:
12,21 contra 12,19 A. Em C1a dá $\sqrt{D(1-D)}(I_{L1}+I_{L2})$: 7,59 contra
7,57 A. A média do diodo é igual a $I_o$ em todos os pontos.

## 5. Flyback (bateria → carga)

**Circuito:** chave em série com o primário do indutor acoplado, diodo no
secundário e capacitor de saída. A energia é armazenada no núcleo (com
entreferro) durante $DT$ e entregue à saída durante $(1-D)T$.

| Grandeza | Expressão |
|---|---|
| Corrente magnetizante média (primário) | $I_m = \dfrac{P_o}{V_{in}D}$ |
| $L_m$ (variável $r$, ponto nominal) | $L_m = \dfrac{V_{in}D}{r\,I_m\,f}$ |
| Ondulação | $\Delta I = \dfrac{V_{in}D}{L_m f}$ |
| Primário/chave (durante $DT$) | $I_m$; $I_{rms} = \sqrt{D(I_m^2 + \Delta I^2/12)}$ |
| Secundário/diodo (durante $(1-D)T$) | $n I_m$; média $= I_o$ |
| Capacitor de entrada | corrente pulsada: $C \ge \dfrac{D I_m (1-D)}{f\,\Delta V_{in}}$ |
| Capacitor de saída | corrente pulsada: $C \ge I_o D/(f\,\Delta V_o)$ |
| Perda na dispersão | $\tfrac12 L_{lk} I_{pico}^2 f$, com $L_{lk}$ = `indutancia_dispersao_pct` × $L_m$ |

**Esforços com $n = 1$:**

| $D$ | $V_{ch}$, $V_D$ | $I_{ch,pico}$ | $I_{ch,rms}$ | $I_{D,med}$ / $I_{D,rms}$ |
|---|---|---|---|---|
| 0,32–0,36 | 88 V | 46 A | 24 A | 25 A / 31 A |

## 6. Limitações dos modelos

- **Dispersão no Ćuk:** a perda na indutância de dispersão do transformador não
  é contada (`perdas_extra = 0`), porque o modelo não define $L_m$ nem $L_{lk}$
  para o transformador. O efeito sobre a tensão na chave entra apenas pelo
  `fator_sobretensao`. No SEPIC e no flyback essa perda é $\tfrac12 L_{lk}I^2 f$.
- **Ondulação nos capacitores série do Ćuk:** C1a e C1b recebem, cada um, a
  ondulação admitida como fração da própria tensão. A ondulação total vista pelo
  transformador é a soma das duas.
- **Faixa de tensão de saída:** só é usada no Ćuk (porta da bateria). O flyback
  representa a faixa da bateria pela sua tensão de entrada.
- **Potência:** é constante em todos os pontos, isto é, a carga da bateria é
  modelada como potência constante.
- **Flyback a 700 W com uma só chave:** a corrente de pico (cerca de 46 A) é alta
  para um flyback. Entrelaçar ou paralelizar estágios não está modelado.
- **Correntes:** todas as expressões supõem CCM e componentes ideais. Perdas
  nas chaves e diodos, no cobre e no núcleo, e as ESRs são calculadas depois, nos
  módulos de `modelos/`.

## 7. Onde está no código

| Item | Arquivo |
|---|---|
| Equações de cada conversor | `conversores/topologias.py`: `SepicIsolado`, `CukIsolado`, `Flyback` |
| Pontos de operação $V_{in}\times V_o$, terceiro núcleo (L2) e banco C1b | `problema.py` |
| Casos múltiplos em um YAML (`casos:`, `--casos`) | `main.py` |
| Configurações | `config/tcp.yml`, `config/sepic_isolado.yml`, `config/cuk_isolado.yml`, `config/flyback.yml` |
| Linha de catálogo da topologia | `data/topologias.csv` |
