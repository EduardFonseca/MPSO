#!/usr/bin/env bash
# Cria o ambiente virtual (.venv) e instala as dependencias fixadas em requirements.txt.
# Uso (Linux/macOS), na raiz do repositorio:
#   ./setup.sh                 # usa o primeiro python3 >= 3.12 encontrado
#   PYTHON=python3.13 ./setup.sh
#   VENV_DIR=outro_venv ./setup.sh
set -euo pipefail

cd "$(dirname "$0")"
VENV_DIR="${VENV_DIR:-.venv}"
MIN_MINOR=12

versao_ok() {
    "$1" -c "import sys; sys.exit(0 if sys.version_info >= (3, $MIN_MINOR) else 1)" 2>/dev/null
}

if [ -n "${PYTHON:-}" ]; then
    versao_ok "$PYTHON" || { echo "erro: $PYTHON nao e Python >= 3.$MIN_MINOR"; exit 1; }
else
    PYTHON=""
    for cand in python3.13 python3.12 python3.14 python3.15 python3 python; do
        if command -v "$cand" >/dev/null 2>&1 && versao_ok "$cand"; then
            PYTHON="$cand"
            break
        fi
    done
    [ -n "$PYTHON" ] || { echo "erro: nenhum Python >= 3.$MIN_MINOR encontrado (instale com o gerenciador do sistema, pyenv, mise ou uv)"; exit 1; }
fi
echo "Python: $("$PYTHON" --version) ($(command -v "$PYTHON"))"

if [ -d "$VENV_DIR" ]; then
    echo "Ambiente $VENV_DIR ja existe: reaproveitando (apague a pasta para recriar do zero)"
else
    "$PYTHON" -m venv "$VENV_DIR"
fi

"$VENV_DIR/bin/python" -m pip install --upgrade pip --quiet
"$VENV_DIR/bin/python" -m pip install -r requirements.txt --quiet

echo "Verificando a instalacao..."
"$VENV_DIR/bin/python" - <<'EOF'
from modelos.catalogo import Catalogo
import conversores.topologias, problema, graficos, mpso  # noqa: F401
c = Catalogo()
print(f"  catalogos: {len(c.mosfets)} MOSFETs, {len([r for r in c.retificadores if r.tipo == 'diodo'])} diodos, "
      f"{len(c.capacitores)} capacitores, {len(c.nucleos)} nucleos, {len(c.materiais)} materiais")
EOF

echo
echo "Pronto. Para usar:"
echo "  source $VENV_DIR/bin/activate"
echo "  python main.py --config config/tcp.yml --particulas 40 --iteracoes 40 --execucoes 1   # teste rapido"
