"""Painel de decisão do case ADTIS (Streamlit).

Pré-requisito: rodar `python src/etl.py` (gera db/adtis.sqlite).
Execução:      streamlit run app.py
"""
import pathlib
import sys

import pandas as pd
import streamlit as st

RAIZ = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))
import analise as A  # noqa: E402

st.set_page_config(page_title="DISEC · Painel de decisão", layout="wide")

COL_CAPTACAO = {
    "nome": "Órgão de fomento",
    "propostas": st.column_config.NumberColumn("Propostas"),
    "aprovadas": st.column_config.NumberColumn("Aprovadas"),
    "reprovadas": st.column_config.NumberColumn("Reprovadas"),
    "em_analise": st.column_config.NumberColumn("Em análise"),
    "taxa_aprovacao": st.column_config.ProgressColumn(
        "Taxa de aprovação", format="percent", min_value=0, max_value=1),
    "valor_aprovado": st.column_config.NumberColumn("Valor aprovado", format="R$ %.0f"),
}

COL_OPORTUNIDADES = {
    "prioridade": st.column_config.NumberColumn("Prioridade", help="Valor máximo × taxa de referência"),
    "id_edital": "Edital",
    "nome_edital": "Nome do edital",
    "id_startup": "Startup",
    "nome_startup": "Nome da startup",
    "segmento": "Segmento",
    "estagio": "Estágio",
    "trl": st.column_config.NumberColumn("TRL"),
    "municipio": "Município",
    "valor_esperado": st.column_config.NumberColumn("Valor esperado", format="R$ %.0f"),
    "taxa_referencia": st.column_config.ProgressColumn(
        "Taxa de referência", format="percent", min_value=0, max_value=1),
    "nivel_taxa": "Nível da taxa",
    "dias_ate_encerramento": st.column_config.NumberColumn("Dias até encerramento"),
}


@st.cache_data
def dados():
    startups, editais, parts = A.carrega()
    parts_ok = [p for p in parts if p["id_startup"] in startups and p["id_edital"] in editais]
    return startups, editais, parts_ok


startups, editais, parts = dados()
ref = A.referencias(parts, editais)
perf_linhas, gargalo = A.perfil(startups)
cap_o = A.captacao(parts, editais, "orgao")
cap_e = A.captacao(parts, editais, "edital")
opps = A.oportunidades(startups, editais, parts, ref)

st.title("DISEC · Painel de decisão de fomento")
st.caption(f"Data de referência: {A.DATA_REF} · dados fictícios do case")

# ---------- KPIs ----------
total_aprov = sum(r["valor_aprovado"] for r in cap_o)
decididas = sum(r["decididas"] for r in cap_o)
aprovadas = sum(r["aprovadas"] for r in cap_o)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Startups únicas", len(startups))
c2.metric("Recurso aprovado", f"R$ {total_aprov:,.0f}".replace(",", "."))
c3.metric("Taxa geral de aprovação", f"{aprovadas / decididas:.1%}" if decididas else "—")
c4.metric("Oportunidades abertas", len(opps))

tab1, tab2, tab3, tab4 = st.tabs(["1 · Perfil", "2 · Captação", "3 · Oportunidades", "4 · Simulação"])

# ---------- 1. Perfil ----------
with tab1:
    st.subheader("Perfil do portfólio")
    df_perf = pd.DataFrame(perf_linhas)
    col_a, col_b = st.columns(2)
    for col, dim, titulo in ((col_a, "estagio", "Startups por estágio"),
                             (col_b, "segmento", "Startups por segmento")):
        sub = df_perf[df_perf["dimensao"] == dim].set_index("categoria")["quantidade"]
        col.markdown(f"**{titulo}**")
        col.bar_chart(sub)
    col_c, col_d = st.columns(2)
    sub = df_perf[df_perf["dimensao"] == "municipio"].set_index("categoria")["quantidade"]
    col_c.markdown("**Startups por município**")
    col_c.bar_chart(sub)
    col_d.markdown("**Gargalo de maturidade (TRL vs. faixa esperada por estágio)**")
    col_d.dataframe(pd.DataFrame(gargalo), hide_index=True, width='stretch')
    st.caption("Faixa esperada por estágio é premissa do case (ver README). "
               "Startups sem TRL aparecem na coluna 'sem_trl'.")

# ---------- 2. Captação ----------
with tab2:
    st.subheader("Recurso captado e taxa de aprovação")
    df_o = pd.DataFrame(cap_o)
    st.markdown("**Por órgão de fomento**")
    st.dataframe(df_o[["nome", "propostas", "aprovadas", "reprovadas", "em_analise",
                       "taxa_aprovacao", "valor_aprovado"]], hide_index=True, width='stretch',
                 column_config=COL_CAPTACAO)
    st.bar_chart(df_o.set_index("nome")["valor_aprovado"])

    st.markdown("**Por edital**")
    df_e = pd.DataFrame(cap_e)[["chave", "nome", "propostas", "aprovadas", "reprovadas",
                                "em_analise", "taxa_aprovacao", "valor_aprovado"]]
    st.dataframe(df_e, hide_index=True, width='stretch',
                 column_config={**COL_CAPTACAO, "chave": "Edital", "nome": "Nome do edital"})
    st.caption("Taxa = aprovadas ÷ (aprovadas + reprovadas + indeferidas). 'Em análise' fica fora. "
               "Sem decisões, a taxa aparece vazia.")

# ---------- 3. Oportunidades ----------
with tab3:
    st.subheader("Oportunidades abertas por startup elegível")
    df_op = pd.DataFrame(opps)
    if df_op.empty:
        st.info("Nenhuma oportunidade elegível em aberto na data de referência.")
    else:
        editais_sel = st.multiselect("Editais", sorted(df_op["id_edital"].unique()),
                                     default=sorted(df_op["id_edital"].unique()))
        mostra = df_op[df_op["id_edital"].isin(editais_sel)]
        st.caption("Prioridade = valor máximo do projeto x taxa de aprovação de referência. "
                   "Desempate: menos dias até o encerramento.")
        st.dataframe(mostra[["prioridade", "id_edital", "nome_edital", "id_startup", "nome_startup",
                             "segmento", "estagio", "trl", "municipio", "valor_esperado",
                             "taxa_referencia", "nivel_taxa", "dias_ate_encerramento"]],
                     hide_index=True, width='stretch', column_config=COL_OPORTUNIDADES)
        st.download_button("Baixar lista (CSV)", mostra.to_csv(index=False).encode("utf-8-sig"),
                           "oportunidades_filtradas.csv", "text/csv")

# ---------- 4. Simulação ----------
with tab4:
    st.subheader("Efeito da mentoria nas startups com TRL 4 a 6")
    pontos = st.slider("Aumento na taxa de aprovação (pontos percentuais)", 0, 30, 10, step=1)
    sim = A.simula(opps, float(pontos))
    s1, s2, s3 = st.columns(3)
    s1.metric("Pares edital-startup no alvo", sim["pares_edital_startup"])
    s2.metric("Recurso esperado sem mentoria", f"R$ {sim['recurso_esperado_sem_mentoria']:,.0f}".replace(",", "."))
    s3.metric("Recurso adicional com mentoria", f"R$ {sim['recurso_adicional']:,.0f}".replace(",", "."))
    curva = pd.DataFrame([A.simula(opps, x) for x in range(0, 31, 5)]).set_index("pontos_pp")
    st.line_chart(curva[["recurso_esperado_com_mentoria"]])
    st.caption("Premissas: taxa de base do edital (com pelo menos 5 decisões; senão do órgão ou geral); "
               "valor médio aprovado do edital como valor por proposta; teto de 100% na taxa.")
