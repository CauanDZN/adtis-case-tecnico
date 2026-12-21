"""ETL do case ADTIS.

Lê os três CSVs brutos em data/raw, aplica as regras de limpeza, grava
db/adtis.sqlite e um log de qualidade em outputs/log_qualidade.csv.
Usa apenas a biblioteca padrão do Python.

Uso:  python src/etl.py
"""
import csv
import pathlib
import re
import sqlite3
import unicodedata
from datetime import datetime

RAIZ = pathlib.Path(__file__).resolve().parent.parent
RAW = RAIZ / "data" / "raw"
DB = RAIZ / "db" / "adtis.sqlite"
SCHEMA = RAIZ / "sql" / "schema.sql"
OUT = RAIZ / "outputs"
DATA_REF = "2027-01-15"  # "hoje" do case

LOG = []


def registra(tabela, id_, problema, decisao):
    LOG.append({"tabela": tabela, "id": id_, "problema": problema, "decisao": decisao})


def chave(texto):
    """Minúsculas, sem acento e sem espaços extras, para comparar textos."""
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t).strip().lower()


SEGMENTOS = {chave(s): s for s in [
    "Telemedicina", "Biotecnologia", "IA para Diagnóstico", "Gestão em Saúde",
    "Fármacos e Insumos", "Saúde Digital do Paciente", "Dispositivos Médicos",
]}
ESTAGIOS = {chave(s): s for s in ["Ideação", "Validação", "Operação", "Tração", "Escala"]}
MUNICIPIOS = {chave(m): m for m in [
    "Fortaleza", "Sobral", "Maracanaú", "Eusébio", "Caucaia", "Juazeiro do Norte",
]}
STATUS = {
    "aprovada": "Aprovada", "aprovado": "Aprovada",
    "reprovada": "Reprovada", "reprovado": "Reprovada",
    "indeferida": "Indeferida", "em analise": "Em análise",
}
SIM_NAO = {"sim": 1, "s": 1, "nao": 0, "n": 0}


def le(nome):
    with open(RAW / nome, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def normaliza(mapa, valor, tabela, id_, campo):
    canon = mapa.get(chave(valor))
    if canon is None:
        if (valor or "").strip():
            registra(tabela, id_, f"{campo} não reconhecido: '{valor}'", "definido como nulo")
        else:
            registra(tabela, id_, f"{campo} ausente", "definido como nulo")
        return None
    if (valor or "").strip() != canon:
        registra(tabela, id_, f"{campo} com grafia fora do padrão: '{valor.strip()}'",
                 f"padronizado para '{canon}'")
    return canon


def sim_nao(valor, tabela, id_, campo):
    k = chave(valor)
    if k in SIM_NAO:
        return SIM_NAO[k]
    registra(tabela, id_, f"{campo} não reconhecido: '{valor}'", "definido como nulo")
    return None


def data_iso(valor, tabela, id_, campo):
    s = (valor or "").strip()
    if not s:
        registra(tabela, id_, f"{campo} ausente", "definida como nula")
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            d = datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
        if fmt == "%d/%m/%Y":
            registra(tabela, id_, f"{campo} em formato dd/mm/aaaa: '{s}'", "convertida para aaaa-mm-dd")
        return d
    registra(tabela, id_, f"{campo} inválida: '{s}'", "definida como nula")
    return None


def inteiro(valor):
    s = (valor or "").strip()
    return int(s) if re.fullmatch(r"\d+", s) else None


def decimal(valor):
    s = (valor or "").strip().replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def cnpj_valido(d):
    """Valida os dígitos verificadores do CNPJ (14 dígitos)."""
    if len(d) != 14 or d == d[0] * 14:
        return False

    def dv(base, pesos):
        r = sum(int(a) * p for a, p in zip(base, pesos)) % 11
        return 0 if r < 2 else 11 - r

    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    p2 = [6] + p1
    return dv(d[:12], p1) == int(d[12]) and dv(d[:13], p2) == int(d[13])


def limpa_startups():
    registros = sorted(le("startups.csv"), key=lambda r: r["id_startup"].strip())
    canon_de = {}     # código original -> código canônico
    por_chave = {}    # chave de deduplicação -> código canônico
    saida = {}
    for r in registros:
        id_ = r["id_startup"].strip()
        nome = re.sub(r"\s+", " ", r["nome_startup"]).strip()
        dig = re.sub(r"\D", "", r["cnpj"] or "")
        email = (r["email_contato"] or "").strip().lower()
        base = re.sub(r"\s+(s\.?\s?a\.?|ltda\.?)$", "", nome, flags=re.I)

        chaves = []
        if len(dig) == 14:
            chaves.append(("cnpj", dig))
        if email:
            chaves.append(("email", email))
        chaves.append(("nome", chave(base)))

        dono = next((por_chave[c] for c in chaves if c in por_chave), None)
        if dono:
            canon_de[id_] = dono
            saida[dono]["ids_duplicados"].append(id_)
            registra("startups", id_, f"cadastro duplicado de {dono} ('{nome}')",
                     f"removido; registro unificado em {dono}")
            continue

        canon_de[id_] = id_
        for c in chaves:
            por_chave[c] = id_

        if not dig:
            cnpj_status = "ausente"
            registra("startups", id_, "CNPJ ausente", "marcada como ausente; não elegível a editais que exigem CNPJ")
        elif cnpj_valido(dig):
            cnpj_status = "valido"
        else:
            cnpj_status = "invalido"
            registra("startups", id_, f"CNPJ com dígitos verificadores inválidos: '{r['cnpj']}'",
                     "marcada como inválida; não elegível a editais que exigem CNPJ")

        trl_txt = (r["trl"] or "").strip()
        trl = inteiro(trl_txt)
        if trl is None or not 1 <= trl <= 9:
            if trl_txt:
                registra("startups", id_, f"TRL fora da escala 1–9: '{trl_txt}'", "definido como nulo")
            else:
                registra("startups", id_, "TRL ausente", "definido como nulo; não elegível a editais com faixa de TRL")
            trl = None

        data_entrada = data_iso(r["data_entrada_programa"], "startups", id_, "data_entrada_programa")
        if data_entrada and data_entrada > DATA_REF:
            registra("startups", id_, f"data de entrada posterior à data de referência ({DATA_REF})",
                     "mantida; marcada para revisão")

        municipio_txt = re.sub(r"\s*-\s*ce$", "", (r["municipio"] or "").strip(), flags=re.I)
        saida[id_] = {
            "id_startup": id_,
            "nome_startup": base,
            "cnpj": dig if dig else None,
            "cnpj_status": cnpj_status,
            "segmento": normaliza(SEGMENTOS, r["segmento"], "startups", id_, "segmento"),
            "estagio": normaliza(ESTAGIOS, r["estagio"], "startups", id_, "estágio"),
            "trl": trl,
            "municipio": normaliza(MUNICIPIOS, municipio_txt, "startups", id_, "município"),
            "ano_fundacao": inteiro(r["ano_fundacao"]),
            "num_colaboradores": inteiro(r["num_colaboradores"]),
            "residente_disec": sim_nao(r["residente_disec"], "startups", id_, "residente_disec"),
            "data_entrada_programa": data_entrada,
            "email_contato": email or None,
            "ids_duplicados": [],
        }
    for s in saida.values():
        s["ids_duplicados"] = ",".join(s["ids_duplicados"]) or None
    return saida, canon_de


def limpa_editais():
    saida = {}
    for r in le("editais.csv"):
        id_ = r["id_edital"].strip()
        segs_txt = (r["segmentos_elegiveis"] or "").strip()
        if chave(segs_txt) == "todos":
            segs = "Todos"
        else:
            lista = [normaliza(SEGMENTOS, s, "editais", id_, "segmento elegível")
                     for s in segs_txt.split(";") if s.strip()]
            segs = ";".join(x for x in lista if x)
        ests = [normaliza(ESTAGIOS, e, "editais", id_, "estágio elegível")
                for e in (r["estagios_elegiveis"] or "").split(";") if e.strip()]
        saida[id_] = {
            "id_edital": id_,
            "nome_edital": r["nome_edital"].strip(),
            "orgao": r["orgao"].strip(),
            "valor_maximo_projeto": decimal(r["valor_maximo_projeto"]),
            "trl_minimo": inteiro(r["trl_minimo"]),
            "trl_maximo": inteiro(r["trl_maximo"]),
            "segmentos_elegiveis": segs,
            "estagios_elegiveis": ";".join(x for x in ests if x),
            "exige_cnpj": sim_nao(r["exige_cnpj"], "editais", id_, "exige_cnpj"),
            "data_abertura": data_iso(r["data_abertura"], "editais", id_, "data_abertura"),
            "data_encerramento": data_iso(r["data_encerramento"], "editais", id_, "data_encerramento"),
            "contrapartida_pct": decimal(r["contrapartida_pct"]),
        }
    return saida


def limpa_participacoes(canon_de, editais):
    vistos = {}
    saida = []
    for r in le("participacoes.csv"):
        pid = r["id_participacao"].strip()
        if pid in vistos:
            igual = vistos[pid] == r
            registra("participacoes", pid,
                     "registro repetido" + ("" if igual else " com conteúdo diferente"),
                     "mantida a primeira ocorrência")
            continue
        vistos[pid] = r

        sid_orig = r["id_startup"].strip()
        sid = canon_de.get(sid_orig)
        if sid is None:
            registra("participacoes", pid, f"startup inexistente no cadastro: {sid_orig}", "excluída das análises")
            continue
        if sid != sid_orig:
            registra("participacoes", pid, f"aponta para cadastro duplicado {sid_orig}", f"redirecionada para {sid}")

        eid = r["id_edital"].strip()
        if eid not in editais:
            registra("participacoes", pid, f"edital inexistente: {eid}", "excluída das análises")
            continue

        status_txt = r["status"] or ""
        status = STATUS.get(chave(status_txt))
        if status is None:
            registra("participacoes", pid, f"status não reconhecido: '{status_txt}'", "excluída das análises")
            continue
        if status_txt.strip() != status:
            registra("participacoes", pid, f"status com grafia fora do padrão: '{status_txt.strip()}'",
                     f"padronizado para '{status}'")

        ds = data_iso(r["data_submissao"], "participacoes", pid, "data_submissao")
        ed = editais[eid]
        if ds and ed["data_abertura"] and ed["data_encerramento"] and not (
                ed["data_abertura"] <= ds <= ed["data_encerramento"]):
            registra("participacoes", pid, f"submissão em {ds} fora da janela do edital {eid}",
                     "mantida; marcada para revisão")

        vs = decimal(r["valor_solicitado"])
        va = decimal(r["valor_aprovado"])
        if status != "Aprovada" and va is not None:
            registra("participacoes", pid, f"valor aprovado informado em proposta com status '{status}'",
                     "valor ignorado")
            va = None
        if status == "Aprovada" and va is None:
            registra("participacoes", pid, "proposta aprovada sem valor aprovado informado",
                     "mantida; não entra no total de recurso captado")
        if va is not None and vs is not None and va > vs:
            registra("participacoes", pid, f"valor aprovado ({va:,.0f}) maior que o solicitado ({vs:,.0f})",
                     "mantido; marcado para revisão")

        saida.append({
            "id_participacao": pid,
            "id_startup": sid,
            "id_edital": eid,
            "data_submissao": ds,
            "status": status,
            "valor_solicitado": vs,
            "valor_aprovado": va,
        })
    return saida


def grava(startups, editais, participacoes):
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA.read_text(encoding="utf-8"))
    tabelas = [("startups", list(startups.values())),
               ("editais", list(editais.values())),
               ("participacoes", participacoes)]
    for nome, linhas in tabelas:
        cols = list(linhas[0].keys())
        sql = f"INSERT INTO {nome} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})"
        con.executemany(sql, [tuple(l[c] for c in cols) for l in linhas])
    con.commit()
    con.close()


def escreve_log():
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "log_qualidade.csv", "w", encoding="utf-8-sig", newline="") as f:  # BOM: Excel lê acentos
        w = csv.DictWriter(f, fieldnames=["tabela", "id", "problema", "decisao"])
        w.writeheader()
        w.writerows(LOG)


def main():
    LOG.clear()
    brutas_startups = len(le("startups.csv"))
    brutas_parts = len(le("participacoes.csv"))
    startups, canon_de = limpa_startups()
    editais = limpa_editais()
    participacoes = limpa_participacoes(canon_de, editais)
    grava(startups, editais, participacoes)
    escreve_log()

    print(f"Startups: {brutas_startups} brutas -> {len(startups)} únicas")
    print(f"Editais: {len(editais)}")
    print(f"Participações: {brutas_parts} brutas -> {len(participacoes)} válidas")
    por_tabela = {}
    for l in LOG:
        por_tabela[l["tabela"]] = por_tabela.get(l["tabela"], 0) + 1
    print("Ocorrências no log de qualidade:", por_tabela)
    print(f"Banco: {DB}")
    print(f"Log: {OUT / 'log_qualidade.csv'}")


if __name__ == "__main__":
    main()
