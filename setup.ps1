# Cria o ambiente virtual (.venv) e instala as dependencias fixadas em requirements.txt.
# Uso (Windows PowerShell), na raiz do repositorio:
#   powershell -ExecutionPolicy Bypass -File setup.ps1
#   powershell -ExecutionPolicy Bypass -File setup.ps1 -Python "py -3.13"
param(
    [string]$Python = "",
    [string]$VenvDir = ".venv"
)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$MinMinor = 12

function Test-Versao([string]$cmd) {
    try {
        $partes = $cmd.Split(" ")
        & $partes[0] $partes[1..($partes.Length)] -c "import sys; sys.exit(0 if sys.version_info >= (3, $MinMinor) else 1)" 2>$null
        return $LASTEXITCODE -eq 0
    } catch { return $false }
}

if ($Python -eq "") {
    foreach ($cand in @("py -3.13", "py -3.12", "py -3.14", "py -3.15", "python")) {
        if (Test-Versao $cand) { $Python = $cand; break }
    }
    if ($Python -eq "") { throw "nenhum Python >= 3.$MinMinor encontrado (instale de python.org)" }
} elseif (-not (Test-Versao $Python)) {
    throw "$Python nao e Python >= 3.$MinMinor"
}
$partes = $Python.Split(" ")
Write-Host "Python: $(& $partes[0] $partes[1..($partes.Length)] --version)"

if (Test-Path $VenvDir) {
    Write-Host "Ambiente $VenvDir ja existe: reaproveitando (apague a pasta para recriar do zero)"
} else {
    & $partes[0] $partes[1..($partes.Length)] -m venv $VenvDir
}

$py = Join-Path $VenvDir "Scripts\python.exe"
& $py -m pip install --upgrade pip --quiet
& $py -m pip install -r requirements.txt --quiet
if ($LASTEXITCODE -ne 0) { throw "falha ao instalar as dependencias" }

Write-Host "Verificando a instalacao..."
& $py -c "from modelos.catalogo import Catalogo; import conversores.topologias, problema, graficos, mpso; c = Catalogo(); print(f'  catalogos: {len(c.mosfets)} MOSFETs, {len(c.capacitores)} capacitores, {len(c.nucleos)} nucleos, {len(c.materiais)} materiais')"
if ($LASTEXITCODE -ne 0) { throw "falha na verificacao" }

Write-Host ""
Write-Host "Pronto. Para usar:"
Write-Host "  $VenvDir\Scripts\Activate.ps1"
Write-Host "  python main.py --config config/tcp.yml --particulas 40 --iteracoes 40 --execucoes 1   # teste rapido"
