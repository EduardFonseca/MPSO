# Exemplo: como adicionar um SEPIC isolado ao MOPSO

Este guia mostra, passo a passo, o que mudar para acrescentar a topologia
`sepic_isolado`. As mudanças **não estão aplicadas no projeto**; foram testadas
em uma cópia (os 32 testes existentes passam e a otimização roda).

O SEPIC isolado não cabe só nos três passos do README (classe, registro em
`TOPOLOGIAS`, linha no CSV) porque tem duas coisas que nenhuma topologia atual
tem:

- **dois magnéticos que armazenam energia**: o indutor de entrada L1 e o
  indutor acoplado (Lm), cada um em seu núcleo;
- **um capacitor série C1** entre a chave e o primário.

Por isso é preciso também um pequeno ajuste em `problema.py`.

## Equações de regime usadas (CCM, componentes ideais)

| Grandeza | Expressão |
|---|---|
| Ganho | $V_o/V_{in} = D / (n(1-D))$, igual ao flyback |
| Razão cíclica | $D = nV_o / (V_{in} + nV_o)$ |
| Corrente média de L1 | $I_{L1} = P_o/V_{in}$ |
| Corrente de magnetização (primário) | $I_{Lm} = I_o/n$ |
| Tensão em C1 | $V_{C1} = V_{in}$ |
| Tensão na chave | $V_{in} + nV_o$ |
| Tensão no diodo | $V_o + V_{in}/n$ |
| Corrente na chave (durante $DT$) | $I_{L1} + I_{Lm}$ |
| Corrente no secundário (durante $(1-D)T$) | $n(I_{L1} + I_{Lm})$ |
| Corrente em C1 | $-I_{Lm}$ durante $DT$, $+I_{L1}$ durante $(1-D)T$ |
| Ondulação de L1 | $\Delta I_{L1} = V_{in}D/(L_1 f)$ |
| Ondulação de Lm | $\Delta I_{Lm} = V_{in}D/(L_m f)$ |
| Capacitância mínima de C1 | $C_1 \ge I_{Lm}D/(f\,\Delta V_{C1})$ |

Com $n = N_p/N_s$.

## 1. `conversores/topologias.py`

### 1.1 Campo novo em `PontoOperacao`

```python
    transformador: Transformador = None
    c_acoplamento: BancoCapacitores = None   # capacitor serie (SEPIC)
    perdas_extra: float = 0.0
```

### 1.2 Atributo novo em `Topologia`

```python
    tem_trafo = False        # transformador separado do indutor
    dois_nucleos = False     # indutor e indutor acoplado em nucleos distintos (SEPIC)
```

### 1.3 A classe

```python
class SepicIsolado(Topologia):
    """SEPIC isolado: indutor de entrada L1, capacitor serie C1 e indutor acoplado (Lm)."""
    nome = "sepic_isolado"
    isolado = True
    dois_nucleos = True
    d_max = 0.70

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
```

### 1.4 Registro em `TOPOLOGIAS` (fim do arquivo)

```python
TOPOLOGIAS = {cls.nome: cls for cls in (Buck, Boost, BuckBoost, Flyback, SepicIsolado,
                                        Forward, PushPull, PonteCompleta)}
```

## 2. `data/topologias.csv`

Acrescentar a linha:

```
sepic_isolado,SepicIsolado,1,1,1,1,indutor + indutor acoplado,D/(n(1-D)),Isolado com corrente de entrada continua e capacitor serie
```

## 3. `problema.py`

Quatro trechos: um núcleo próprio para o indutor acoplado (reaproveitando a
variável `i_nucleo_T`) e o banco de capacitores de C1.

### 3.1 Variável de decisão do segundo núcleo (`__init__`)

```diff
         if self.top.tem_trafo:
             self.variaveis.append(("b_trafo", *lim["b_trafo_T"]))
+        if self.top.tem_trafo or self.top.dois_nucleos:
             self.variaveis.append(("i_nucleo_T", 0, len(catalogo.nucleos)))
```

### 3.2 Decodificação (`decodificar`)

```diff
         if self.top.tem_trafo:
             d["b_trafo"] = v["b_trafo"]
+        if "i_nucleo_T" in v:
             d["nucleo_T"] = self._item(self.cat.nucleos, v["i_nucleo_T"])
```

### 3.3 Núcleo do indutor acoplado (`detalhar`, bloco de magnéticos)

```diff
         if pontos[0].acoplado is not None:
             mags["acoplado"] = magneticos.projetar_acoplado(
-                p["nucleo_L"], p["material"], [q.acoplado for q in pontos], p["J"], t_base, cfg, der)
+                p.get("nucleo_T", p["nucleo_L"]), p["material"], [q.acoplado for q in pontos],
+                p["J"], t_base, cfg, der)
```

O flyback não é afetado: sem `nucleo_T`, continua usando `nucleo_L`.

### 3.4 Banco de C1 (`detalhar`, bloco de capacitores)

```diff
             "c_saida": selecionar_banco(self.cat.capacitores, [q.c_saida for q in pontos], der),
         }
+        if pontos[0].c_acoplamento is not None:
+            bancos["c_acoplamento"] = selecionar_banco(
+                self.cat.capacitores, [q.c_acoplamento for q in pontos], der)
         for nome, banco in bancos.items():
```

O resto (perdas, massa, volume, colunas do CSV) já percorre `mags` e `bancos`
genericamente, então as colunas `c_acoplamento` e `P_c_acoplamento_W` aparecem
sozinhas nos resultados.

## 4. (Opcional) parâmetro no YAML

Em `projeto:`, para mudar a ondulação admitida em C1 (padrão 5 % de Vin):

```yaml
  ondulacao_c_acoplamento_pct: 5.0
```

## 5. Rodar

```bash
python main.py --config config/satelite_28V_12V_100W.yaml --topologias sepic_isolado,flyback
python -m pytest
```

## Resultado do teste rápido

Caso 28 V → 12 V, 100 W, com 100 partículas × 200 iterações × 1 execução
(bem menos que o padrão do YAML, então os números servem só de referência):

| Topologia | Projetos | Massa mín. | Volume mín. | Rendimento máx. |
|---|---|---|---|---|
| `sepic_isolado` | 64 | 37,7 g | 21,4 cm³ | 95,03 % |
| `flyback` | 100 | 27,1 g | 13,1 cm³ | 95,93 % |

O SEPIC fica atrás do flyback nos três objetivos, o que é esperado: tem um
magnético e um banco de capacitores a mais.

Projeto mais leve encontrado para o SEPIC (37,7 g, 93,38 %):

| Item | Valor |
|---|---|
| Frequência | 414,4 kHz |
| Relação de espiras Np/Ns | 0,845 |
| L1 | 5,09 µH, núcleo `EFD20/10/7`, 4 espiras, entreferro 0,093 mm |
| Indutor acoplado | núcleo `EFD20/10/7`, 3/4 espiras, entreferro 0,161 mm |
| Material | `3F36` |
| Chave e retificador | `EPC2218` |
| C entrada | 4 × `C3225X7S2A475M200AB` |
| C saída | 22 × `C3216X7R1E106K160AB` |
| C1 (acoplamento) | 6 × `C3225X7S2A475M200AB` |
| Perdas totais | 7,09 W, das quais 3,08 W de dispersão |

## Simplificações deste exemplo

- **Uma só variável de ondulação.** Lm é amarrado a L1 para ter a mesma
  ondulação relativa ($L_m = L_1 \cdot nV_o/V_{in,nom}$). Para otimizá-los
  separadamente seria preciso mais uma variável de decisão.
- **Dispersão.** Mesmo modelo do flyback: toda a energia de dispersão é
  dissipada no grampeador. No projeto mais leve ela responde por 3,1 W dos
  7,1 W de perdas, então `indutancia_dispersao_pct` domina o resultado.
- **Mesmo material** para L1 e para o indutor acoplado (como já acontece com
  transformador + indutor nas outras topologias).
- **Coluna `L_uH`** mostra apenas L1; Lm não é gravado no CSV.
- **Corrente de entrada ideal** ($I_{L1} = P_o/V_{in}$, sem corrigir pelo
  rendimento), como nas demais classes.
