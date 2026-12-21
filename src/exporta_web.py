"""Exporta os números do painel para web/public/dados.json (usado pelo site React na Vercel).

Roda a mesma análise do painel Streamlit (src/analise.py) e junta as saídas de IA já geradas
em outputs/ia e outputs/convites. Não chama API nenhuma.

Uso:  python src/exporta_web.py
"""
import csv
import json
import pathlib
import re
import shutil

import analise as A

RAIZ = pathlib.Path(__file__).resolve().parent.parent
WEB_PUBLIC = RAIZ / "web" / "public"
IA = RAIZ / "outputs" / "ia"
CONVITES = RAIZ / "outputs" / "convites"


def le_csv(caminho):
    if not caminho.exists():
        return []
    with open(caminho, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def convites():
    """Convites já gerados: chave 'ID_EDITAL-ID_STARTUP' -> texto (sem o cabeçalho de origem)."""
    saida = {}
    for arq in sorted(CONVITES.glob("*.md")):
        m = re.match(r"\d+_(.+?)_(ST\d+)\.md", arq.name)
        if not m:
            continue
        linhas = [l for l in arq.read_text(encoding="utf-8").splitlines() if not l.startswith("<!--")]
        saida[f"{m.group(1)}-{m.group(2)}"] = "\n".join(linhas).strip()
    return saida


def main():
    startups, editais, parts = A.carrega()
    parts_ok = [p for p in parts if p["id_startup"] in startups and p["id_edital"] in editais]
    ref = A.referencias(parts_ok, editais)
    perf_linhas, gargalo = A.perfil(startups)
    cap_o = A.captacao(parts_ok, editais, "orgao")
    cap_e = A.captacao(parts_ok, editais, "edital")
    opps = sorted(A.oportunidades(startups, editais, parts_ok, ref), key=lambda o: int(o["prioridade"]))

    decididas = sum(r["decididas"] for r in cap_o)
    aprovadas = sum(r["aprovadas"] for r in cap_o)
    total_aprov = sum(r["valor_aprovado"] for r in cap_o)

    # Simulação: uma linha por ponto percentual de 0 a 30, para o controle deslizante
    simulacao = [A.simula(opps, float(x)) for x in range(0, 31)]

    dados = {
        "data_referencia": A.DATA_REF,
        "kpis": {
            "startups": len(startups),
            "recurso_aprovado": total_aprov,
            "taxa_geral": (aprovadas / decididas) if decididas else None,
            "oportunidades": len(opps),
        },
        "perfil": {"linhas": perf_linhas, "gargalo": gargalo},
        "captacao": {"orgao": cap_o, "edital": cap_e},
        "oportunidades": opps,
        "startups": [{k: s[k] for k in ("id_startup", "nome_startup", "segmento", "estagio", "trl", "municipio")} for s in startups.values()],
        "simulacao": simulacao,
        "ia": {
            "resumo": le_csv(IA / "resumo_executivo.csv"),
            "justificativas": le_csv(IA / "justificativa_prioridade.csv"),
            "padronizacao": le_csv(IA / "padronizacao_proposta.csv"),
            "duplicatas": le_csv(IA / "duplicatas_proposta.csv"),
            "convites": convites(),
        },
    }

    WEB_PUBLIC.mkdir(parents=True, exist_ok=True)
    (WEB_PUBLIC / "dados.json").write_text(
        json.dumps(dados, ensure_ascii=False, default=lambda o: o.item() if hasattr(o, "item") else str(o)),
        encoding="utf-8")
    shutil.copy(RAIZ / "assets" / "logo_adtis.png", WEB_PUBLIC / "logo_adtis.png")
    print(f"dados.json: {len(opps)} oportunidades, {len(simulacao)} pontos de simulação, "
          f"{len(dados['ia']['convites'])} convites")


if __name__ == "__main__":
    main()
