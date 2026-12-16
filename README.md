# MOPSO para conversores CC-CC: massa, volume e rendimento

Otimizador por enxame de partículas multiobjetivo (MOPSO) que devolve, para cada
topologia, a frente de Pareto massa × volume × rendimento de um conversor CC-CC.
A explicação completa (formulação, modelos, limitações) está em
`Explicacao_MPSO.pdf`.

## Instalação

Requisitos: Git e Python 3.12 ou mais novo. O setup foi testado com 3.12, 3.13,
3.14 e 3.15.

O ambiente virtual (`.venv`) é criado em cada máquina, e não vem pelo GitHub:
a pasta guarda caminhos absolutos e binários do sistema em que foi criada.
O script de setup cria o `.venv`, instala as versões fixadas em
`requirements.txt` e confere se os catálogos carregam.

**Linux / macOS**

```bash
git clone https://github.com/EduardFonseca/MPSO.git
cd MPSO
./setup.sh                         # ou: PYTHON=python3.13 ./setup.sh
source .venv/bin/activate
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/EduardFonseca/MPSO.git
cd MPSO
powershell -ExecutionPolicy Bypass -File setup.ps1     # ou: ... -File setup.ps1 -Python "py -3.13"
.venv\Scripts\Activate.ps1
```

**Teste rápido** (três conversores do TCP, cerca de 10 s):

```bash
python main.py --config config/tcp.yml --particulas 40 --iteracoes 40 --execucoes 1 --saida resultados/teste
```

Notas:

- O script procura, nesta ordem, Python 3.13, 3.12, 3.14, 3.15 e depois o
  `python3` padrão. Se a máquina não tiver nenhum Python ≥ 3.12, instale um
  com o gerenciador do sistema, [uv](https://docs.astral.sh/uv/)
  (`uv python install 3.13`), `mise` ou `pyenv`.
- Para recriar o ambiente do zero, apague a pasta `.venv` e rode o script de
  novo.
- Instalação manual, sem o script:
  `python -m venv .venv`, ative o ambiente e rode
  `pip install -r requirements.txt`.

## Como usar

```bash
source .venv/bin/activate

python main.py --config config/flyback.yml                     # um conversor
python main.py --config config/tcp.yml --casos sepic_isolado,flyback   # alguns casos do TCP
python main.py --config config/cuk_isolado.yml --particulas 100 --iteracoes 200 --execucoes 1   # mais rápido

python -m pytest          # testes (ver nota abaixo)
```

Nota: os testes de `tests/test_modelos.py` que avaliam as topologias leem
`config/satelite_28V_12V_100W.yaml` e `config/satelite_28V_50V_150W.yaml`, que
não estão no repositório. Por isso esses testes falham com `FileNotFoundError`;
os testes do MOPSO (`tests/test_mopso.py`) rodam normalmente.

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
