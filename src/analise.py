"""Análises do case ADTIS.

Lê o banco gerado por src/etl.py e produz:
  - perfil do portfólio (item 1 do painel)
  - captação por órgão e por edital (item 2)
  - oportunidades abertas em 15/01/2027 com prioridade (item 3)
  - simulação do efeito da mentoria (item 4)

Usa apenas a biblioteca padrão do Python.

Uso:  python src/analise.py [pontos_percentuais_da_mentoria]   (padrão: 10)
"""
import csv
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import date

from etl import DATA_REF, DB, OUT

# Premissas declaradas (ver README)
MIN_AMOSTRA = 5  # decisões mínimas para usar a taxa de um edital; senão usa a do órgão
FAIXA_TRL_ESPERADA = {  # faixa de TRL típica por estágio (premissa)
    "Ideação": (1, 3), "Validação": (3, 5), "Operação": (4, 6), "Tração": (6, 8), "Escala": (7, 9),
}
TRL_MENTORIA = (4, 6)  # faixa de TRL alvo da simulação do item 4
PONTOS_PADRAO = 10.0


def carrega():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    startups = {r["id_startup"]: dict(r) for r in con.execute("SELECT * FROM startups")}
    editais = {r["id_edital"]: dict(r) for r in con.execute("SELECT * FROM editais")}
    parts = [dict(r) for r in con.execute("SELECT * FROM participacoes")]
    con.close()
    return startups, editais, parts


def taxa(aprovadas, decididas):
    return aprovadas / decididas if decididas else None


# ---------- 1. Perfil do portfólio ----------

def perfil(startups):
    """Contagens por dimensão e o gargalo de maturidade (TRL abaixo da faixa do estágio)."""
    linhas = []
    total = len(startups)
    for campo in ("estagio", "segmento", "municipio", "trl"):
        cont = Counter(str(s[campo]) if s[campo] is not None else "Não informado" for s in startups.values())
        for cat, qtd in sorted(cont.items(), key=lambda x: (-x[1], x[0])):
            linhas.append({"dimensao": campo, "categoria": cat, "quantidade": qtd,
                           "percentual": round(qtd / total * 100, 1)})

    gargalo = []
    for est, (lo, hi) in FAIXA_TRL_ESPERADA.items():
        grupo = [s for s in startups.values() if s["estagio"] == est]
        abaixo = sum(1 for s in grupo if s["trl"] is not None and s["trl"] < lo)
        dentro = sum(1 for s in grupo if s["trl"] is not None and lo <= s["trl"] <= hi)
        acima = sum(1 for s in grupo if s["trl"] is not None and s["trl"] > hi)
        sem = sum(1 for s in grupo if s["trl"] is None)
        gargalo.append({"estagio": est, "faixa_trl_esperada": f"{lo}–{hi}", "total": len(grupo),
                        "abaixo_da_faixa": abaixo, "dentro_da_faixa": dentro,
                        "acima_da_faixa": acima, "sem_trl": sem})
    return linhas, gargalo


# ---------- 2. Captação ----------

def captacao(parts, editais, nivel):
    """nivel = 'orgao' ou 'edital'. Taxa = aprovadas / (aprovadas + reprovadas), conforme o enunciado;
    'Em análise' e 'Indeferida' ficam fora da taxa (contadas em colunas próprias)."""
    g = defaultdict(lambda: {"propostas": 0, "aprovadas": 0, "reprovadas": 0, "indeferidas": 0,
                             "em_analise": 0, "valor_aprovado": 0.0, "nome": ""})
    for p in parts:
        ed = editais[p["id_edital"]]
        k = ed["orgao"] if nivel == "orgao" else p["id_edital"]
        r = g[k]
        r["nome"] = ed["orgao"] if nivel == "orgao" else ed["nome_edital"]
        r["propostas"] += 1
        if p["status"] == "Aprovada":
            r["aprovadas"] += 1
            r["valor_aprovado"] += p["valor_aprovado"] or 0.0
        elif p["status"] == "Reprovada":
            r["reprovadas"] += 1
        elif p["status"] == "Indeferida":
            r["indeferidas"] += 1
        else:
            r["em_analise"] += 1
    linhas = []
    for k, r in g.items():
        decididas = r["aprovadas"] + r["reprovadas"]
        t = taxa(r["aprovadas"], decididas)
        linhas.append({"chave": k, "nome": r["nome"], "propostas": r["propostas"],
                       "aprovadas": r["aprovadas"], "reprovadas": r["reprovadas"],
                       "em_analise": r["em_analise"], "indeferidas": r["indeferidas"],
                       "decididas": decididas,
                       "taxa_aprovacao": round(t, 4) if t is not None else None,
                       "valor_aprovado": round(r["valor_aprovado"], 2)})
    return sorted(linhas, key=lambda x: -x["valor_aprovado"])


def referencias(parts, editais):
    """Taxa de aprovação e valor médio aprovado por edital, com fallback: edital -> órgão -> geral."""
    cap_e = {r["chave"]: r for r in captacao(parts, editais, "edital")}
    cap_o = {r["chave"]: r for r in captacao(parts, editais, "orgao")}
    total_aprov = sum(1 for p in parts if p["status"] == "Aprovada")
    total_dec = sum(1 for p in parts if p["status"] in ("Aprovada", "Reprovada"))
    taxa_geral = taxa(total_aprov, total_dec)

    vals = defaultdict(list)
    for p in parts:
        if p["status"] == "Aprovada" and p["valor_aprovado"] is not None:
            vals[("edital", p["id_edital"])].append(p["valor_aprovado"])
            vals[("orgao", editais[p["id_edital"]]["orgao"])].append(p["valor_aprovado"])
            vals[("geral", "")].append(p["valor_aprovado"])
    val_geral = sum(vals[("geral", "")]) / len(vals[("geral", "")])

    def ref(eid):
        ed = editais[eid]
        e = cap_e.get(eid)
        o = cap_o.get(ed["orgao"])
        if e and e["decididas"] >= MIN_AMOSTRA:
            tx, nv_t = e["taxa_aprovacao"], "edital"
        elif o and o["decididas"] >= MIN_AMOSTRA:
            tx, nv_t = o["taxa_aprovacao"], "órgão"
        else:
            tx, nv_t = taxa_geral, "geral"
        if vals[("edital", eid)]:
            v, nv_v = sum(vals[("edital", eid)]) / len(vals[("edital", eid)]), "edital"
        elif vals[("orgao", ed["orgao"])]:
            v, nv_v = sum(vals[("orgao", ed["orgao"])]) / len(vals[("orgao", ed["orgao"])]), "órgão"
        else:
            v, nv_v = val_geral, "geral"
        return {"taxa": tx, "nivel_taxa": nv_t, "valor_medio": v, "nivel_valor": nv_v}

    return ref


# ---------- 3. Oportunidades ----------

def editais_abertos(editais):
    return [e for e in editais.values() if e["data_abertura"] <= DATA_REF <= e["data_encerramento"]]


def motivo_inelegivel(s, e):
    """Motivo de inelegibilidade (segmento, estágio, TRL, CNPJ), ou None se elegível."""
    if e["segmentos_elegiveis"] != "Todos" and s["segmento"] not in e["segmentos_elegiveis"].split(";"):
        return "segmento"
    if s["estagio"] not in e["estagios_elegiveis"].split(";"):
        return "estágio"
    if s["trl"] is None:
        return "TRL ausente"
    if not e["trl_minimo"] <= s["trl"] <= e["trl_maximo"]:
        return "TRL fora da faixa"
    if e["exige_cnpj"] and s["cnpj_status"] != "valido":
        return "CNPJ inválido ou ausente"
    return None


def oportunidades(startups, editais, parts, ref):
    """Pares (edital aberto, startup elegível) sem proposta já submetida àquele edital.

    Prioridade: valor esperado = valor máximo do projeto x taxa de aprovação de referência.
    Desempate: menos dias até o encerramento primeiro.
    """
    ja = {(p["id_startup"], p["id_edital"]) for p in parts}
    ref_dt = date.fromisoformat(DATA_REF)
    linhas = []
    for e in editais_abertos(editais):
        r = ref(e["id_edital"])
        dias = (date.fromisoformat(e["data_encerramento"]) - ref_dt).days
        for s in startups.values():
            if (s["id_startup"], e["id_edital"]) in ja:
                continue
            if motivo_inelegivel(s, e) is not None:
                continue
            linhas.append({
                "id_edital": e["id_edital"], "nome_edital": e["nome_edital"], "orgao": e["orgao"],
                "id_startup": s["id_startup"], "nome_startup": s["nome_startup"],
                "segmento": s["segmento"], "estagio": s["estagio"], "trl": s["trl"],
                "municipio": s["municipio"], "valor_maximo_projeto": e["valor_maximo_projeto"],
                "taxa_referencia": round(r["taxa"], 4), "nivel_taxa": r["nivel_taxa"],
                "valor_medio_referencia": round(r["valor_medio"], 2),
                "valor_esperado": round(e["valor_maximo_projeto"] * r["taxa"], 2),
                "dias_ate_encerramento": dias,
                "trl_na_faixa_mentoria": TRL_MENTORIA[0] <= s["trl"] <= TRL_MENTORIA[1],
            })
    linhas.sort(key=lambda x: (-x["valor_esperado"], x["dias_ate_encerramento"]))
    for i, l in enumerate(linhas, 1):
        l["prioridade"] = i
    return linhas


# ---------- 4. Simulação da mentoria ----------

def simula(opps, pontos):
    """Recurso adicional esperado se a mentoria somar `pontos` pp à taxa de aprovação
    das startups com TRL 4–6 nas oportunidades do item 3.

    Por proposta: adicional = (min(1, p + pontos/100) - p) x valor_medio_referencia.
    """
    base = adic = 0.0
    n = 0
    for o in opps:
        if not o["trl_na_faixa_mentoria"]:
            continue
        p = o["taxa_referencia"]
        v = o["valor_medio_referencia"]
        n += 1
        base += p * v
        adic += (min(1.0, p + pontos / 100) - p) * v
    return {"pontos_pp": pontos, "pares_edital_startup": n,
            "recurso_esperado_sem_mentoria": round(base, 2),
            "recurso_adicional": round(adic, 2),
            "recurso_esperado_com_mentoria": round(base + adic, 2)}


# ---------- saída ----------

def escreve(nome, linhas):
    OUT.mkdir(parents=True, exist_ok=True)
    if not linhas:
        return
    with open(OUT / nome, "w", encoding="utf-8-sig", newline="") as f:  # BOM: Excel lê acentos
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)


def main(pontos=PONTOS_PADRAO):
    startups, editais, parts = carrega()
    parts_ok = [p for p in parts if p["id_startup"] in startups and p["id_edital"] in editais]
    ref = referencias(parts_ok, editais)

    perf, gargalo = perfil(startups)
    cap_o = captacao(parts_ok, editais, "orgao")
    cap_e = captacao(parts_ok, editais, "edital")
    opps = oportunidades(startups, editais, parts_ok, ref)
    sims = [simula(opps, x) for x in (0, 5, 10, 15, 20, 25)]

    escreve("perfil_startups.csv", perf)
    escreve("gargalo_maturidade.csv", gargalo)
    escreve("captacao_orgao.csv", cap_o)
    escreve("captacao_edital.csv", cap_e)
    escreve("oportunidades_abertas.csv", opps)
    escreve("simulacao_mentoria.csv", sims)

    total_aprov = sum(r["valor_aprovado"] for r in cap_o)
    print(f"Startups únicas: {len(startups)} | Propostas válidas: {len(parts_ok)}")
    print(f"Recurso aprovado total: R$ {total_aprov:,.2f}")
    print(f"Oportunidades abertas em {DATA_REF}: {len(opps)} pares edital-startup")
    print(f"Simulação com {pontos:g} pp (TRL 4–6): {simula(opps, pontos)}")
    print(f"Saídas em: {OUT}")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else PONTOS_PADRAO)
