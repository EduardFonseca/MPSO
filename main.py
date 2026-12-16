"""Otimizacao multiobjetivo (MOPSO) de conversores CC-CC: massa, volume e rendimento.

Uso:
    python main.py --config config/tcp.yml                  # varios casos (secao casos:)
    python main.py --config config/tcp.yml --casos cuk_isolado
    python main.py --config config/satelite_28V_12V_100W.yaml
    python main.py --config config/satelite_28V_50V_150W.yaml --topologias boost,flyback
    python main.py --config ... --particulas 60 --iteracoes 80 --semente 3

Para cada topologia compativel com a especificacao roda um MOPSO e grava em
resultados/<nome>/ a frente de Pareto (CSV), um resumo e as figuras. Um YAML com
a secao ``casos`` roda cada caso (especificacao propria e, opcionalmente,
derating/projeto/limites/otimizacao proprios) em resultados/<nome>/<caso>/.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

import graficos
from modelos.catalogo import Catalogo
from mpso import MOPSO, combinar
from problema import OBJETIVOS, ProblemaConversor

RAIZ = Path(__file__).resolve().parent


def otimizar_topologia(nome, config, catalogo, semente):
    """Roda o MOPSO para uma topologia. Devolve (problema, resultado) ou (problema, None)."""
    problema = ProblemaConversor(nome, config, catalogo)
    ok, motivo = problema.viavel()
    if not ok:
        print(f"  {nome:15s} ignorada: {motivo}")
        return problema, None
    ot = config["otimizacao"]
    inicio = time.time()
    execucoes = []
    for k in range(ot.get("execucoes", 1)):
        enxame = MOPSO(
            problema.avaliar, problema.lim_inf, problema.lim_sup,
            n_particulas=ot["particulas"], n_iteracoes=ot["iteracoes"], tam_arquivo=ot["tamanho_arquivo"],
            w_inicial=ot["w_inicial"], w_final=ot["w_final"], c1=ot["c1"], c2=ot["c2"],
            taxa_mutacao=ot["taxa_mutacao"], discretas=problema.discretas, semente=semente + k,
        )
        execucoes.append(enxame.otimizar())
    resultado = combinar(execucoes, ot["tamanho_arquivo"])
    duracao = time.time() - inicio
    if not resultado.viavel:
        print(f"  {nome:15s} sem projeto viavel (menor violacao = {resultado.viol.min():.3f})")
        _, _, det = problema.detalhar(resultado.X[int(np.argmin(resultado.viol))])
        violadas = sorted(((k, v) for k, v in det["restricoes"].items() if v > 0),
                          key=lambda kv: kv[1], reverse=True)
        for k, v in violadas:
            print(f"  {'':15s}   {k:35s} {v:8.3f}")
        return problema, None
    F = resultado.F
    print(f"  {nome:15s} {len(F):3d} projetos | massa {F[:, 0].min():7.1f}-{F[:, 0].max():7.1f} g | "
          f"volume {F[:, 1].min():6.1f}-{F[:, 1].max():6.1f} cm3 | "
          f"rendimento {100 - F[:, 2].max():5.2f}-{100 - F[:, 2].min():5.2f} % | {duracao:4.1f} s")
    return problema, resultado


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, help="arquivo YAML com especificacao e parametros")
    ap.add_argument("--topologias", help="lista separada por virgulas (padrao: as do YAML)")
    ap.add_argument("--particulas", type=int)
    ap.add_argument("--iteracoes", type=int)
    ap.add_argument("--execucoes", type=int, help="execucoes independentes fundidas em uma frente")
    ap.add_argument("--semente", type=int)
    ap.add_argument("--saida", help="pasta de saida (padrao: resultados/<nome>)")
    ap.add_argument("--casos", help="casos a rodar de um YAML com secao casos (padrao: todos)")
    args = ap.parse_args()

    config = yaml.safe_load(Path(args.config).read_text())
    saida = Path(args.saida) if args.saida else RAIZ / "resultados" / config["nome"]
    if "casos" not in config:
        rodar(config, args, saida)
        return
    casos = config["casos"]
    nomes = args.casos.split(",") if args.casos else list(casos)
    for caso in nomes:
        cfg = _mesclar({k: v for k, v in config.items() if k != "casos"}, casos[caso])
        cfg["nome"] = f"{config['nome']}/{caso}"
        print()
        rodar(cfg, args, saida / caso)


def _mesclar(base, extra):
    """Copia de base com as chaves de extra sobrepostas (recursivo em dicionarios)."""
    out = dict(base)
    for k, v in extra.items():
        out[k] = _mesclar(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def rodar(config, args, saida):
    """Roda as topologias de uma especificacao e grava os resultados em saida."""
    ot = dict(config["otimizacao"])
    config = dict(config, otimizacao=ot)
    for chave in ("particulas", "iteracoes", "execucoes", "semente"):
        if getattr(args, chave) is not None:
            ot[chave] = getattr(args, chave)

    catalogo = Catalogo(config["projeto"]["somente_rad_hard"], config["projeto"]["retificacao_sincrona"])
    ativas = [n for n, t in catalogo.topologias.items() if t.ativa == 1]
    if args.topologias:
        nomes = args.topologias.split(",")
    elif ot["topologias"] == "todas":
        nomes = ativas
    else:
        nomes = list(ot["topologias"])

    saida.mkdir(parents=True, exist_ok=True)
    esp = config["especificacao"]
    faixa_vo = f" ({esp['vout_min']}-{esp['vout_max']} V)" if "vout_min" in esp else ""
    print(f"{config['nome']}: Vin {esp['vin_min']}-{esp['vin_max']} V, Vout {esp['vout']} V{faixa_vo}, Pout {esp['pout']} W")
    print(f"MOPSO: {ot['particulas']} particulas x {ot['iteracoes']} iteracoes x "
          f"{ot.get('execucoes', 1)} execucoes, semente {ot['semente']}")

    frentes, resumo, tabelas = {}, [], []
    for k, nome in enumerate(nomes):
        problema, res = otimizar_topologia(nome, config, catalogo, ot["semente"] + 1000 * k)
        if res is None:
            continue
        ordem = np.argsort(res.F[:, 0])
        tabela = pd.DataFrame([problema.linha_resultado(res.X[i]) for i in ordem])
        tabela.to_csv(saida / f"pareto_{nome}.csv", index=False)
        tabelas.append(tabela)
        frentes[nome] = res.F[ordem]
        resumo.append({
            "topologia": nome, "projetos": len(res.F),
            "massa_min_g": res.F[:, 0].min(), "volume_min_cm3": res.F[:, 1].min(),
            "perdas_min_pct": res.F[:, 2].min(), "rendimento_max_pct": 100 - res.F[:, 2].min(),
            "avaliacoes": res.avaliacoes,
        })
        (saida / f"historico_{nome}.json").write_text(json.dumps(res.historico))
        graficos.convergencia(res.historico, saida / f"convergencia_{nome}.png",
                              f"Convergência do MOPSO — {graficos.ROTULOS.get(nome, nome)}")

    if not frentes:
        print("Nenhuma topologia produziu projeto viavel.")
        return
    pd.concat(tabelas, ignore_index=True).to_csv(saida / "pareto_todas.csv", index=False)
    pd.DataFrame(resumo).round(3).to_csv(saida / "resumo.csv", index=False)
    titulo = f"{esp['vin_min']:g}–{esp['vin_max']:g} V → {esp['vout']:g} V, {esp['pout']:g} W"
    graficos.pareto_por_topologia(frentes, saida / "pareto_por_topologia.png",
                                  f"Frentes de Pareto por topologia ({titulo})")
    graficos.comparacao_topologias(resumo, saida / "comparacao_topologias.png",
                                   f"Melhor valor de cada objetivo por topologia ({titulo})")
    print(f"Resultados em {saida}  (objetivos: {', '.join(OBJETIVOS)})")


if __name__ == "__main__":
    main()
