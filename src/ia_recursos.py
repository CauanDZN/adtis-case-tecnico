"""Cinco usos de IA no case ADTIS, cada um com verificação e modo offline.

  1. resumo_executivo        : 4 a 5 frases para a diretoria, com números conferidos
  2. justifica_prioridade    : uma frase por oportunidade explicando o ranking
  3. interpreta_pergunta     : pergunta em português vira uma consulta de um catálogo fechado
  4. propoe_padronizacao     : agrupa grafias diferentes de segmento e município (aprovação humana)
  5. propoe_duplicatas       : pares de cadastros com nomes parecidos (aprovação humana)

Regras de segurança:
  - a IA nunca escreve SQL nem altera o banco; a consulta vem de um catálogo fixo;
  - toda saída com números é conferida contra os valores de origem;
  - sem chave da API (ou se a chamada falhar), cada função usa um fallback determinístico
    e marca a origem como "offline".

Saídas em cache: outputs/ia/ (usadas pelo painel publicado, que não tem a chave).
Uso:  python src/ia_recursos.py   (gera o cache com Gemini quando a chave existe)
"""
import csv
import difflib
import json
import os
import pathlib
import re
import urllib.error
import urllib.request

import bonus_ia as B  # reaproveita carrega_env, MODELO, API_URL e formata_valor

RAIZ = pathlib.Path(__file__).resolve().parent.parent
OUT_IA = RAIZ / "outputs" / "ia"
RAW = RAIZ / "data" / "raw"

INSTR_BASE = (
    "Você escreve em português do Brasil para a equipe de inovação do DISEC (ADTIS). "
    "Use somente os fatos fornecidos. Não invente números, nomes, prazos ou causas."
)


# ---------- chamada ao modelo (genérica) ----------

def chama(prompt, instrucoes=INSTR_BASE, max_tokens=500, temperatura=0.2):
    """Devolve (texto, origem). Texto é None se não houver chave ou a chamada falhar."""
    chave = os.environ.get("GEMINI_API_KEY")
    if not chave:
        return None, "offline"
    corpo = json.dumps({
        "systemInstruction": {"parts": [{"text": instrucoes}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": max_tokens, "temperature": temperatura},
    }).encode("utf-8")
    req = urllib.request.Request(B.API_URL.format(modelo=B.MODELO), data=corpo, method="POST", headers={
        "x-goog-api-key": chave, "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            dados = json.loads(r.read().decode("utf-8"))
        partes = dados["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in partes).strip(), f"gemini ({B.MODELO})"
    except (urllib.error.URLError, KeyError, IndexError, ValueError) as e:
        return None, f"offline (falha na API: {type(e).__name__})"


def le_json(texto):
    """Lê JSON que pode vir com cercas de markdown."""
    limpo = texto.strip()
    limpo = re.sub(r"^```(json)?", "", limpo).strip()
    limpo = re.sub(r"```$", "", limpo).strip()
    return json.loads(limpo)


# ---------- verificação numérica ----------

TOKEN_NUM = re.compile(r"\d[\d.,]*\d|\d")


def numeros(texto):
    """Extrai números do texto como strings só com dígitos (27.589.211,26 -> 2758921126)."""
    return {re.sub(r"\D", "", t) for t in TOKEN_NUM.findall(texto) if re.sub(r"\D", "", t)}


def numeros_nao_conferidos(texto, fatos):
    """Números que aparecem no texto mas não estão nos fatos. Lista vazia = verificação ok."""
    permitidos = set()
    for f in fatos:
        permitidos |= numeros(str(f))
    return sorted(numeros(texto) - permitidos)


# ---------- 1. resumo executivo ----------

def resumo_executivo(m):
    """m: dict de indicadores já formatados como texto, ex.: {'recurso_aprovado': 'R$ 4.590.000'}."""
    fatos = [f"{k}: {v}" for k, v in m.items()]
    prompt = ("Escreva um resumo executivo de 4 a 5 frases para a diretoria, com estes indicadores "
              "do painel. Cite os números exatamente como aparecem. Sem saudação, sem despedida, "
              "sem título, sem listas e sem se apresentar (comece direto pelo panorama). 'Valor esperado' é uma estimativa, não recurso aprovado; "
              "não diga que um edital 'contemplou' propostas.\n\n"
              + "\n".join(fatos))
    texto, origem = chama(prompt, max_tokens=300)
    if texto is None:
        texto = (f"O portfólio tem {m['startups']} startups e já captou {m['recurso_aprovado']} em recursos "
                 f"aprovados, com taxa geral de aprovação de {m['taxa_geral']}. Hoje há "
                 f"{m['oportunidades']} oportunidades abertas, e o maior valor esperado está no edital "
                 f"{m['maior_edital']} ({m['maior_valor']}). O desafio é converter mais propostas nos "
                 "editais de maior valor.")
        origem = "offline"
    nao_conf = numeros_nao_conferidos(texto, [v for v in m.values()])
    return {"texto": texto, "origem": origem,
            "verificacao": "ok" if not nao_conf else "números fora dos indicadores: " + ", ".join(nao_conf)}


# ---------- 2. justificativa da prioridade ----------

def justifica_prioridade(o):
    """o: linha da oportunidade (dicionário com os campos do ranking)."""
    valor = B.formata_valor(o["valor_esperado"])
    teto = B.formata_valor(o["valor_maximo_projeto"])
    taxa = f"{float(o['taxa_referencia']) * 100:.1f}%".replace(".", ",")
    dias = int(float(o["dias_ate_encerramento"]))
    prompt = ("Explique em UMA frase curta, em português, por que esta oportunidade está nesta posição "
              "da lista de prioridade. Use apenas estes fatos:\n"
              f"- prioridade {o['prioridade']} (1 é a mais alta)\n"
              f"- valor esperado {valor}\n- valor máximo do projeto {teto}\n"
              f"- taxa de aprovação de referência {taxa}\n- faltam {dias} dias para encerrar\n"
              f"- TRL {o['trl']}")
    texto, origem = chama(prompt, max_tokens=120)
    if texto is None:
        texto = (f"Prioridade {o['prioridade']}: valor esperado de {valor}, taxa de referência de {taxa} "
                 f"e {dias} dias até o encerramento.")
        origem = "offline"
    fatos = [valor, teto, taxa, dias, o["trl"], o["prioridade"]]
    nao_conf = numeros_nao_conferidos(texto, fatos)
    return {"texto": " ".join(texto.split()), "origem": origem,
            "verificacao": "ok" if not nao_conf else "números fora dos fatos: " + ", ".join(nao_conf)}


# ---------- 3. pergunta em linguagem natural ----------

CATALOGO = {
    "oportunidades_por_segmento": {
        "descricao": "oportunidades abertas de um segmento", "parametros": {"segmento": "texto"}},
    "oportunidades_por_edital": {
        "descricao": "oportunidades abertas de um edital (ex.: ED03)", "parametros": {"id_edital": "texto"}},
    "oportunidades_com_prazo": {
        "descricao": "oportunidades que encerram em até N dias", "parametros": {"dias": "número"}},
    "startups_por_faixa_trl": {
        "descricao": "startups com TRL entre um mínimo e um máximo, opcionalmente num município",
        "parametros": {"trl_min": "número", "trl_max": "número", "municipio": "texto (opcional)"}},
    "top_prioridade": {
        "descricao": "as N oportunidades de maior prioridade", "parametros": {"n": "número"}},
}


def valida_consulta(dic):
    """Confere se o JSON da IA cita uma consulta do catálogo e normaliza os parâmetros."""
    if not isinstance(dic, dict) or dic.get("consulta") not in CATALOGO:
        return None
    par = dic.get("parametros") or {}
    nome = dic["consulta"]
    try:
        if nome == "oportunidades_por_segmento":
            limpo = {"segmento": str(par.get("segmento", "")).strip()}
        elif nome == "oportunidades_por_edital":
            limpo = {"id_edital": str(par.get("id_edital", "")).strip().upper()}
        elif nome == "oportunidades_com_prazo":
            limpo = {"dias": int(par.get("dias", 30))}
        elif nome == "startups_por_faixa_trl":
            limpo = {"trl_min": int(par.get("trl_min", 1)), "trl_max": int(par.get("trl_max", 9)),
                     "municipio": str(par.get("municipio") or "").strip()}
        else:
            limpo = {"n": max(1, min(int(par.get("n", 10)), 50))}
    except (TypeError, ValueError):
        return None
    return {"consulta": nome, "parametros": limpo}


def interpreta_offline(pergunta, segmentos):
    q = pergunta.lower()
    nums = [int(n) for n in re.findall(r"\d+", q)]
    for s in segmentos:
        if s.lower() in q:
            return {"consulta": "oportunidades_por_segmento", "parametros": {"segmento": s}}
    m_edital = re.search(r"ed\d{2}", q)
    if m_edital:
        return {"consulta": "oportunidades_por_edital", "parametros": {"id_edital": m_edital.group().upper()}}
    if "trl" in q and len(nums) >= 2:
        return {"consulta": "startups_por_faixa_trl",
                "parametros": {"trl_min": nums[0], "trl_max": nums[1], "municipio": ""}}
    if ("encerr" in q or "fech" in q or "prazo" in q) and nums:
        return {"consulta": "oportunidades_com_prazo", "parametros": {"dias": nums[0]}}
    return {"consulta": "top_prioridade", "parametros": {"n": nums[0] if nums else 10}}


def interpreta_pergunta(pergunta, segmentos, editais_ids):
    catalogo_txt = "\n".join(f"- {k}: {v['descricao']} (parâmetros: {v['parametros']})"
                             for k, v in CATALOGO.items())
    prompt = ("Converta a pergunta em UMA das consultas abaixo e responda somente com JSON no formato "
              '{"consulta": "...", "parametros": {...}}.\n'
              f"Consultas:\n{catalogo_txt}\n"
              f"Segmentos válidos: {', '.join(segmentos)}\n"
              f"Editais válidos: {', '.join(editais_ids)}\n"
              f"Pergunta: {pergunta}")
    texto, origem = chama(prompt, instrucoes="Responda somente com JSON válido.", max_tokens=200, temperatura=0)
    if texto:
        try:
            limpo = valida_consulta(le_json(texto))
            if limpo:
                return {**limpo, "origem": origem}
        except ValueError:
            pass
    return {**interpreta_offline(pergunta, segmentos), "origem": "offline"}


def executa_consulta(c, oportunidades, startups):
    """Roda a consulta do catálogo sobre listas de dicionários. Não gera SQL."""
    p = c["parametros"]
    nome = c["consulta"]
    if nome == "oportunidades_por_segmento":
        return [o for o in oportunidades if o["segmento"].lower() == p["segmento"].lower()]
    if nome == "oportunidades_por_edital":
        return [o for o in oportunidades if o["id_edital"] == p["id_edital"]]
    if nome == "oportunidades_com_prazo":
        return [o for o in oportunidades if int(float(o["dias_ate_encerramento"])) <= p["dias"]]
    if nome == "startups_por_faixa_trl":
        return [s for s in startups
                if s.get("trl") not in (None, "") and p["trl_min"] <= int(s["trl"]) <= p["trl_max"]
                and (not p["municipio"] or s["municipio"].lower() == p["municipio"].lower())]
    if nome == "top_prioridade":
        return sorted(oportunidades, key=lambda o: int(o["prioridade"]))[:p["n"]]
    return []


# ---------- 4. padronização de grafias ----------

def propoe_padronizacao(campo, valores_distintos):
    """Devolve linhas (campo, original, padronizado, origem, status) para aprovação humana."""
    if not valores_distintos:
        return []
    prompt = ("Estes são valores do campo '" + campo + "' escritos de formas diferentes. "
              "Agrupe os que se referem ao mesmo item e proponha uma grafia padrão (com acentos e "
              "maiúsculas corretos). Responda somente com JSON: uma lista com um objeto "
              '{"original": "...", "padronizado": "..."} para cada valor recebido.\n'
              "Valores: " + json.dumps(valores_distintos, ensure_ascii=False))
    texto, origem = chama(prompt, instrucoes="Responda somente com JSON válido.", max_tokens=600, temperatura=0)
    linhas = []
    if texto:
        try:
            for item in le_json(texto):
                if item.get("original") in valores_distintos and item.get("padronizado"):
                    linhas.append((campo, item["original"], item["padronizado"], origem, "pendente"))
        except (ValueError, TypeError, AttributeError):
            linhas = []
    if not linhas:  # fallback: só limpa espaços e capitaliza
        linhas = [(campo, v, " ".join(v.split()).capitalize(), "offline", "pendente") for v in valores_distintos]
    return linhas


# ---------- 5. possíveis duplicatas ----------

def pares_parecidos(nomes, limiar=0.6):
    """nomes: dict id -> nome. Devolve pares (a, b, similaridade) com nomes parecidos."""
    ids = sorted(nomes)
    pares = []
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            sim = difflib.SequenceMatcher(None, nomes[a].lower(), nomes[b].lower()).ratio()
            if sim >= limiar:
                pares.append((a, b, round(sim, 2)))
    return pares


def avalia_par(nome_a, nome_b):
    """Devolve (mesma_empresa ou None, motivo, origem)."""
    prompt = (f"Os cadastros de startups '{nome_a}' e '{nome_b}' são da mesma empresa? "
              'Responda somente com JSON: {"mesma_empresa": true ou false, "motivo": "frase curta"}.')
    texto, origem = chama(prompt, instrucoes="Responda somente com JSON válido.", max_tokens=150, temperatura=0)
    if texto:
        try:
            d = le_json(texto)
            return bool(d["mesma_empresa"]), str(d.get("motivo", "")), origem
        except (ValueError, KeyError, TypeError):
            pass
    return None, "sem avaliação (offline)", "offline"


# ---------- geração do cache ----------

def le_csv(nome):
    with open(RAW / nome, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def escreve_csv(nome, cabecalho, linhas):
    OUT_IA.mkdir(parents=True, exist_ok=True)
    with open(OUT_IA / nome, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cabecalho)
        w.writerows(linhas)


def gera_cache(max_pares=20, max_justificativas=30):
    """Gera outputs/ia/*.csv. Usa o modelo quando há chave; senão, o fallback determinístico."""
    import analise as A

    startups, editais, parts = A.carrega()
    ref = A.referencias([p for p in parts if p["id_startup"] in startups and p["id_edital"] in editais], editais)
    opps = sorted(A.oportunidades(startups, editais, parts, ref), key=lambda o: int(o["prioridade"]))

    just = []
    for o in opps[:max_justificativas]:
        r = justifica_prioridade(o)
        just.append((o["prioridade"], o["id_edital"], o["id_startup"], r["texto"], r["origem"], r["verificacao"]))
    escreve_csv("justificativa_prioridade.csv",
                ["prioridade", "id_edital", "id_startup", "justificativa", "origem", "verificacao"], just)

    padr = []
    for campo in ("segmento", "municipio", "estagio"):
        valores = sorted({r[campo].strip() for r in le_csv("startups.csv") if r[campo].strip()})
        padr += propoe_padronizacao(campo, valores)
    escreve_csv("padronizacao_proposta.csv", ["campo", "original", "padronizado", "origem", "status"], padr)

    cap_o = A.captacao(parts, editais, "orgao")
    total_aprov = sum(r["valor_aprovado"] for r in cap_o)
    decididas = sum(r["decididas"] for r in cap_o)
    aprovadas = sum(r["aprovadas"] for r in cap_o)
    maior = max(opps, key=lambda o: float(o["valor_esperado"])) if opps else None
    metricas = {
        "startups": str(len(startups)),
        "recurso_aprovado": B.formata_valor(total_aprov),
        "taxa_geral": f"{aprovadas / decididas:.1%}".replace(".", ",") if decididas else "—",
        "oportunidades": str(len(opps)),
        "maior_edital": maior["id_edital"] if maior else "—",
        "maior_valor": B.formata_valor(maior["valor_esperado"]) if maior else "—",
    }
    res = resumo_executivo(metricas)
    escreve_csv("resumo_executivo.csv", ["texto", "origem", "verificacao"],
                [(res["texto"], res["origem"], res["verificacao"])])

    nomes = {sid: s["nome_startup"] for sid, s in startups.items()}
    dup = []
    for a, b, sim in pares_parecidos(nomes)[:max_pares]:
        mesma, motivo, origem = avalia_par(nomes[a], nomes[b])
        dup.append((a, nomes[a], b, nomes[b], sim,
                    "sim" if mesma else ("não" if mesma is False else "sem avaliação"), motivo, origem, "pendente"))
    escreve_csv("duplicatas_proposta.csv",
                ["id_a", "nome_a", "id_b", "nome_b", "similaridade", "avaliacao_ia", "motivo", "origem", "status"],
                dup)
    return {"justificativas": len(just), "padronizacao": len(padr), "duplicatas": len(dup)}


if __name__ == "__main__":
    B.carrega_env()
    print(gera_cache())
