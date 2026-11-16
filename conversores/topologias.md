# Explicação de `conversores/topologias.py`

`conversores/topologias.py` traduz um ponto de operação (Vin, Vout, Pout, fsw) nos esforços elétricos de cada componente, em regime permanente, CCM e com componentes ideais. Ele não calcula perdas, massa nem volume; isso fica em `modelos/`, e quem liga tudo é `problema.py`.

Das topologias do arquivo, este documento detalha apenas o **flyback** e o **SEPIC isolado**.

Há três pendências na adição do SEPIC (ver [Pendências](#pendências-na-adição-do-sepic)); a principal é que o capacitor série C1 é calculado mas nunca entra na massa, no volume nem nas perdas.

## 1. Como o arquivo é usado

```
partícula            razao_ciclica     indutancia        ponto x 3              PontoOperacao     modelos/
(fsw, r, n, ...) --> pior D        --> L em Vin nom  --> Vin nom, min, max  --> esforços      --> perdas, massa, volume
```

Em `problema.py:90-97` a sequência é:

1. `razao_ciclica` é chamada nas três tensões de entrada. Se o pior D passa de `d_max`, vira violação de restrição; se passa de `d_fisico`, o projeto é descartado sem calcular nada.
2. `indutancia` é chamada uma única vez, em Vin nominal, e fixa L.
3. `ponto` é chamada três vezes com esse mesmo L (Vin nominal, mínima e máxima). Os modelos dimensionam pelo pior caso entre os três.

## 2. Os contêineres de dados (linhas 19–97)

São `dataclass` que só carregam números das topologias para os modelos.

| Classe | O que representa | Campos principais |
|---|---|---|
| `Indutor` | Indutor de filtro, corrente CC com ondulação triangular | `L`, `i_cc`, `di_pp`, `f` |
| `Acoplado` | Indutor acoplado que armazena energia (flyback) | `L` (Lm vista do primário), `i_pico`, `di_pp`, `enrolamentos` |
| `Transformador` | Trafo sem armazenamento (forward, push-pull, ponte) | `volt_seg`, `unipolar`, `enrolamentos` |
| `Chaves` | MOSFETs idênticos | `n`, `v_bloq`, `i_rms`, `i_liga`, `i_desliga` |
| `Retificadores` | Diodos | `n`, `v_bloq`, `i_med`, `i_rms` |
| `BancoCapacitores` | Requisitos de um banco de capacitores | `v`, `i_rms`, `c_min`, `di`, `dv` |
| `PontoOperacao` | Tudo acima, para uma Vin | mais `d`, `perdas_extra`, `sobretensao` |

Alguns detalhes de como esses campos são consumidos:

- **`Indutor`** tem duas propriedades: `i_pico` $= I_{cc} + \Delta I/2$ (saturação) e `i_ca_rms` $= \Delta I/\sqrt{12}$ (eficaz de uma triangular, para perdas CA no cobre).
- **`enrolamentos`** é uma lista de pares (espiras relativas ao primário, corrente eficaz). Por exemplo, `[(1.0, i_pri), (1/n, i_sec)]` diz que o secundário tem $1/n$ das espiras do primário.
- **`Chaves`** separa `i_liga` e `i_desliga` porque a perda de comutação é $\tfrac12 V (I_{liga}+I_{desliga})\, t_{com} f$ (`modelos/semicondutores.py:20`).
- **`BancoCapacitores`** gera dois critérios em `modelos/capacitores.py:42-44`: capacitância mínima (`c_min`) e ESR máxima, a partir do degrau de corrente `di` e da ondulação admitida `dv`.
- **`sobretensao=True`** faz `problema.py:117` multiplicar a tensão de bloqueio da chave por `fator_sobretensao` (1,3 nos YAML de `config/`), modelando o pico causado pela dispersão.

## 3. Função auxiliar e classe base (linhas 99–127)

`_trap_rms(i_cc, di_pp, d)` dá o valor eficaz de um pulso trapezoidal que dura a fração `d` do período, com valor médio `i_cc` e ondulação `di_pp` durante o pulso:

$$I_{rms} = \sqrt{d\left(I_{cc}^2 + \frac{\Delta I^2}{12}\right)}$$

Quase todas as correntes de chave, diodo e enrolamento do arquivo saem dela.

`Topologia` define a interface que cada conversor implementa:

| Membro | Papel |
|---|---|
| `nome`, `isolado`, `tem_trafo` | Controlam quais variáveis de projeto existem: `isolado` acrescenta `n`; `tem_trafo` acrescenta `b_trafo` e um segundo núcleo |
| `d_max` | Limite de projeto da razão cíclica (restrição) |
| `d_fisico` | Acima disso as equações deixam de valer |
| `viavel(esp)` | Filtro prévio, por exemplo o buck exige Vout < Vin |
| `razao_ciclica(vin, vo, n)` | Ganho estático invertido |
| `indutancia(esp, f, r, n)` | L que produz a ondulação relativa `r` em Vin nominal |
| `ponto(esp, vin, f, L, n, cfg)` | Devolve o `PontoOperacao` |

No fim, `TOPOLOGIAS` (linha 416) é o registro nome → classe usado por `problema.py:20`.

## 4. Flyback (linhas 226–261)

O circuito é a chave em série com o primário e o diodo no secundário. Com a chave fechada (D·T), Vin magnetiza Lm e o diodo bloqueia. Com a chave aberta ((1−D)·T), a energia do núcleo vai para a saída pelo secundário. `d_max = 0.70` é mais apertado que o padrão.

**`razao_ciclica`** vem do balanço volt-segundo em Lm, $V_{in} D = nV_o(1-D)$:

$$D = \frac{nV_o}{V_{in} + nV_o}$$

**`indutancia`** usa a corrente de magnetização média. A corrente só entra da fonte durante D·T, então $I_{in} = D\,I_m$:

$$I_m = \frac{P_{out}}{V_{in} D}, \qquad L = \frac{V_{in} D}{r\, I_m\, f}$$

Aqui `r` é a ondulação de Lm relativa a $I_m$, e L é a indutância de magnetização vista do primário.

**`ponto`**, linha a linha:

| Variável | Equação | Significado |
|---|---|---|
| `im` | $P_{out}/(V_{in}D)$ | Corrente de magnetização média |
| `di` | $V_{in}D/(Lf)$ | Ondulação pico a pico de Lm |
| `i_pri` | `_trap_rms(im, di, d)` | Eficaz no primário e na chave |
| `i_sec` | $n\cdot$`_trap_rms(im, di, 1-d)` | Eficaz no secundário e no diodo (corrente refletida por n) |
| `i_ent` | $D\,I_m$ | Corrente média de entrada |
| `i_pico` | $I_m + \Delta I/2$ | Pico no primário |
| `l_disp` | `indutancia_dispersao_pct`/100 · L | Indutância de dispersão |

Componentes montados no `PontoOperacao`:

| Componente | Valores | Justificativa |
|---|---|---|
| `Acoplado` | L, `i_pico`, `di`, enrolamentos `(1, i_pri)` e `(1/n, i_sec)` | `i_pico` define espiras e entreferro contra saturação |
| Chave | $V = V_{in} + nV_o$; liga em $I_m - \Delta I/2$, desliga em `i_pico` | Bloqueia Vin mais a saída refletida |
| Diodo | $V = V_o + V_{in}/n$; média $I_o$ | Bloqueia Vo mais a entrada refletida |
| C entrada | $I_{rms} = \sqrt{I_{pri}^2 - I_{ent}^2}$; $C_{min} = I_{ent}(1-D)/(f\,\Delta V)$; degrau `i_pico` | Corrente de entrada pulsada; o capacitor fornece a parte CA |
| C saída | $I_{rms} = \sqrt{I_{sec}^2 - I_o^2}$; $C_{min} = I_o D/(f\,\Delta V)$; degrau $n\cdot$`i_pico` | Durante D·T o capacitor alimenta a carga sozinho |
| `perdas_extra` | $\tfrac12 L_{disp} I_{pico}^2 f$ | Energia da dispersão dissipada no grampeador a cada ciclo |

A expressão de `perdas_extra` é o limite inferior da perda no grampeador: ela ignora o fator $V_{clamp}/(V_{clamp}-nV_o)$, que a aumenta num grampeador RCD real.

## 5. SEPIC isolado (linhas 365–412)

O circuito é Vin → L1 → nó da chave; desse nó sai C1 em série com o primário do indutor acoplado (Lm); o secundário alimenta diodo e saída. Em regime, C1 fica carregado com Vin.

- **Chave fechada (D·T):** L1 é magnetizado por Vin, e C1 descarrega sobre Lm, também com Vin. A chave conduz $i_{L1} + i_{Lm}$.
- **Chave aberta ((1−D)·T):** $i_{L1}$ recarrega C1 passando pelo primário, e a soma $i_{L1} + i_{Lm}$ é refletida ao secundário.

**`razao_ciclica`** é idêntica à do flyback, porque o ganho é o mesmo, $V_o = V_{in}D/(n(1-D))$. O `d_max` fica em 0,90.

**`indutancia`** devolve L1, não Lm. A corrente média de L1 é a própria corrente de entrada:

$$I_{L1} = \frac{P_{out}}{V_{in}}, \qquad L_1 = \frac{V_{in} D}{r\, I_{L1}\, f}$$

**`ponto`**, linha a linha:

| Variável | Equação | Significado |
|---|---|---|
| `lm` | $L_1 \cdot nV_o/V_{in,nom}$ | Lm escolhida para ter a mesma ondulação relativa `r` de L1 em Vin nominal |
| `i1` | $P_{out}/V_{in}$ | Corrente média de L1 |
| `im` | $I_o/n$ | Corrente de magnetização média (primário) |
| `di1`, `dim` | $V_{in}D/(L_1 f)$, $V_{in}D/(L_m f)$ | Ondulações; as duas indutâncias veem Vin na condução |
| `i_soma`, `di_soma` | $I_{L1}+I_m$, soma das ondulações | Corrente da chave e do secundário refletido |
| `i_pico` | `i_soma + di_soma/2` | Pico na chave |
| `i_ch` | `_trap_rms(i_soma, di_soma, d)` | Eficaz na chave |
| `i_sec` | $n\cdot$`_trap_rms(i_soma, di_soma, 1-d)` | Eficaz no secundário e no diodo |
| `i_c1` | $\sqrt{D(I_m^2+\Delta I_m^2/12) + (1-D)(I_{L1}^2+\Delta I_{L1}^2/12)}$ | Eficaz em C1 e no primário: $-i_{Lm}$ em D·T, $+i_{L1}$ em (1−D)·T |
| `dv_c1` | 5 % de Vin (padrão) | Ondulação admitida em C1 |

A relação de `lm` sai de $L_m/L_1 = I_{L1}/I_m = (P_{out}/V_{in})/(I_o/n) = nV_o/V_{in}$. As médias fecham: o secundário entrega $n(1-D)(I_{L1}+I_m) = I_o$, e o balanço de carga de C1 é $D\,I_m = (1-D)\,I_{L1}$.

Diferenças em relação ao flyback no `PontoOperacao`:

| Componente | SEPIC isolado | Flyback |
|---|---|---|
| Magnéticos | `Indutor` (L1) e `Acoplado` (Lm) | Só `Acoplado` |
| Pico para saturação de Lm | $I_m + \Delta I_m/2$ (só magnetização) | `i_pico` do primário |
| Corrente do primário | `i_c1` (está em série com C1) | `i_pri` |
| C entrada | Triangular: $\Delta I_1/\sqrt{12}$, $C_{min} = \Delta I_1/(8f\,\Delta V)$ | Pulsada |
| C1 | $V = V_{in}$; $C_{min} = I_m D/(f\,\Delta V_{C1})$ | Não existe |
| Chave, diodo, C saída | Mesmas expressões, com `i_soma` no lugar de `im` | — |

A vantagem do SEPIC que o modelo captura é a corrente de entrada contínua, como no boost: o capacitor de entrada fica muito menor. O custo é um segundo magnético, C1 e uma chave que conduz $I_{L1}+I_m$.

### Pendências na adição do SEPIC

1. **C1 não entra nos objetivos.** `c_acoplamento` é preenchido na linha 409, mas `problema.py:143-146` só dimensiona `c_entrada` e `c_saida`. A massa, o volume e a perda de C1 ficam de fora, o que favorece o SEPIC na comparação.
2. **`dois_nucleos` não é lido em lugar nenhum.** L1 e Lm são projetados separadamente e ambos contam na massa, mas usam o mesmo `nucleo_L`, o mesmo material e o mesmo J. Não há variável para escolher um segundo núcleo, como existe para `tem_trafo`.
3. **Falta a linha em `data/topologias.csv`.** A docstring do arquivo pede esse registro e o SEPIC não está lá.

Dois pontos menores:

- **Campos repetidos:** em `PontoOperacao` (linhas 94–97), `transformador` e `perdas_extra` estão declarados duas vezes. Não quebra nada, mas só `c_acoplamento` é realmente novo.
- **Perda de dispersão do SEPIC:** `perdas_extra` reaproveita a fórmula do flyback com o pico da chave ($I_{L1}+I_m$). É uma aproximação, não uma dedução para este circuito.
