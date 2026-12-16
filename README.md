# MOPSO para conversores CC-CC: massa, volume e rendimento

Otimizador por enxame de partículas multiobjetivo (MOPSO) que devolve, para cada
topologia, a frente de Pareto massa × volume × rendimento de um conversor CC-CC.
A explicação completa (formulação, modelos, limitações) está em
`Explicacao_MPSO.pdf`.

## Instalação

Crie o ambiente virtual na própria máquina (não copie a pasta `.venv` de outro
computador: ela guarda caminhos absolutos e binários do sistema em que foi criada).

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Se algum pacote não tiver versão para o seu Python, use o Python 3.13
(ex.: `mise use python@3.13` ou `pyenv`) e recrie o `.venv`.

## Como usar

```bash
source .venv/bin/activate

python main.py --config config/satelite_28V_12V_100W.yaml      # todas as topologias
python main.py --config config/satelite_28V_50V_150W.yaml --topologias boost,flyback
python main.py --config config/satelite_28V_12V_100W.yaml --particulas 100 --iteracoes 200 --execucoes 1   # teste rápido

python -m pytest          # testes
```

TCP isolado (SEPIC, Ćuk e flyback em uma execução; detalhes em `docs/conversores_tcp.md`):

```bash
python main.py --config config/tcp.yml                       # resultados em resultados/tcp/<caso>/
python main.py --config config/tcp.yml --casos cuk_isolado   # só um caso
```

Os resultados vão para `resultados/<nome>/`:

| Arquivo | Conteúdo |
|---|---|
| `pareto_<topologia>.csv` | um projeto por linha: objetivos, variáveis, peças escolhidas, perdas por parcela |
| `pareto_todas.csv` | todas as frentes juntas |
| `resumo.csv` | melhor valor de cada objetivo por topologia |
| `pareto_por_topologia.png`, `comparacao_topologias.png`, `convergencia_<topologia>.png` | figuras |

## Como colocar os seus valores

1. Copie um dos arquivos de `config/` e edite `especificacao` (tensões, potência,
   ondulações, faixa de frequência, temperatura da placa-base), `derating` e
   `projeto`. Os valores atuais são genéricos.
2. Edite os catálogos em `data/` (um componente por linha). As colunas marcadas
   em `obs` como típicas ou estimadas devem ser conferidas no datasheet.
3. `projeto.somente_rad_hard: true` restringe a busca aos semicondutores com
   `rad_hard = 1`.

## Estrutura

```
main.py                  linha de comando: roda o MOPSO por topologia e grava resultados
problema.py              variáveis de decisão, objetivos e restrições (liga PSO e modelos)
graficos.py              figuras
mpso/mopso.py            algoritmo MOPSO (independente do problema)
conversores/topologias.py  equações de regime de buck, boost, buck-boost, flyback,
                           forward, push-pull e ponte completa
modelos/                 perdas, massa e volume: semicondutores, magnéticos, capacitores
data/                    catálogos CSV (MOSFETs, diodos, núcleos, ferrites, capacitores, topologias)
config/                  especificações de exemplo (YAML)
ferramentas/             gerar_nucleos.py (deriva janela e MLT dos núcleos), gerar_pdf.py
tests/                   validação do MOPSO (ZDT1, Binh-Korn) e dos modelos
```

Para acrescentar uma topologia: criar a classe em `conversores/topologias.py`,
registrá-la em `TOPOLOGIAS` e adicionar a linha em `data/topologias.csv`.
