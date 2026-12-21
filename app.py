"""Painel de decisão do case ADTIS (Streamlit).

Pré-requisito: rodar `python src/etl.py` (gera db/adtis.sqlite).
Execução:      streamlit run app.py
"""
import os
import pathlib
import sys

import pandas as pd
import streamlit as st

RAIZ = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))
import analise as A  # noqa: E402
import bonus_ia as B  # noqa: E402

st.set_page_config(page_title="Radar DISEC · ADTIS", page_icon=None, layout="wide")

st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1280px;}
    .hero {
        background: linear-gradient(120deg, #07384f 0%, #0b5b6e 55%, #0f8a6a 100%);
        border-radius: 18px; padding: 28px 32px; margin-bottom: 18px; color: #fff;
    }
    .hero h1 {color: #fff; margin: 0 0 6px 0; font-size: 2.1rem; letter-spacing: -0.5px;}
    .hero p {margin: 0; opacity: .9; font-size: 0.98rem;}
    .kpi {
        background: #ffffff; border: 1px solid #e5ecec; border-radius: 14px;
        padding: 16px 18px; box-shadow: 0 1px 3px rgba(14,59,67,.06);
    }
    .kpi .rotulo {font-size: .78rem; text-transform: uppercase; letter-spacing: .6px; color: #5b7478;}
    .kpi .valor {font-size: 1.7rem; font-weight: 700; color: #07384f; margin-top: 4px;}
    .secao-titulo {font-size: 1.25rem; font-weight: 700; color: #07384f; margin: 6px 0 4px 0;}
    .rodape {color: #6b7f82; font-size: .8rem; margin-top: 28px; text-align: center;}
    </style>
    """,
    unsafe_allow_html=True,
)

COL_CAPTACAO = {
    "nome": "Órgão de fomento",
    "propostas": st.column_config.NumberColumn("Propostas"),
    "aprovadas": st.column_config.NumberColumn("Aprovadas"),
    "reprovadas": st.column_config.NumberColumn("Reprovadas"),
    "indeferidas": st.column_config.NumberColumn("Indeferidas"),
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

st.image(str(RAIZ / "assets" / "logo_adtis.png"), width=280)
st.markdown(
    f"""
    <div class="hero">
        <h1>Radar DISEC · Painel de fomento</h1>
        <p>Onde estão as startups, quanto já foi captado e quais editais abertos
        valem a pena agora. Data de referência: {A.DATA_REF} · dados fictícios do case.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------- KPIs ----------
total_aprov = sum(r["valor_aprovado"] for r in cap_o)
decididas = sum(r["decididas"] for r in cap_o)
aprovadas = sum(r["aprovadas"] for r in cap_o)
kpis = [
    ("Startups únicas", f"{len(startups)}"),
    ("Recurso aprovado", f"R$ {total_aprov:,.0f}".replace(",", ".")),
    ("Taxa geral de aprovação", f"{aprovadas / decididas:.1%}" if decididas else "—"),
    ("Oportunidades abertas", f"{len(opps)}"),
]
for col, (rotulo, valor) in zip(st.columns(4), kpis):
    col.markdown(
        f'<div class="kpi"><div class="rotulo">{rotulo}</div>'
        f'<div class="valor">{valor}</div></div>',
        unsafe_allow_html=True,
    )
st.write("")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["1 · Perfil", "2 · Captação", "3 · Oportunidades", "4 · Simulação", "5 · Bônus IA"])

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
    st.dataframe(df_o[["nome", "propostas", "aprovadas", "reprovadas", "indeferidas", "em_analise",
                       "taxa_aprovacao", "valor_aprovado"]], hide_index=True, width='stretch',
                 column_config=COL_CAPTACAO)
    st.bar_chart(df_o.set_index("nome")["valor_aprovado"])

    st.markdown("**Por edital**")
    df_e = pd.DataFrame(cap_e)[["chave", "nome", "propostas", "aprovadas", "reprovadas",
                                "em_analise", "taxa_aprovacao", "valor_aprovado"]]
    st.dataframe(df_e, hide_index=True, width='stretch',
                 column_config={**COL_CAPTACAO, "chave": "Edital", "nome": "Nome do edital"})
    st.caption("Taxa = aprovadas ÷ (aprovadas + reprovadas), como pede o enunciado. 'Em análise' e 'Indeferida' ficam fora. "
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

# ---------- 5. Bônus IA ----------
with tab5:
    st.subheader("Bônus: convites gerados com IA")
    st.markdown(
        "Fluxo: **fatos do edital e da startup** → **prompt** (sem e-mail nem CNPJ) → "
        "**Gemini** gera o rascunho → **conferência automática** (cita o edital e o valor máximo). "
        "Um humano revisa antes de qualquer envio."
    )
    chave_ok = bool(os.environ.get("GEMINI_API_KEY"))
    if chave_ok:
        st.success("Chave da API configurada: é possível gerar um convite novo ao vivo.")
    else:
        st.info("Chave da API não configurada neste ambiente. Os convites abaixo foram gerados "
                "antes com o Gemini (ver cabeçalho de cada um).")

    if df_op.empty:
        st.info("Sem oportunidades abertas para gerar convites.")
    else:
        top = df_op.sort_values("prioridade").head(30).copy()
        rotulos = {
            f"{r.prioridade:03d} · {r.nome_startup} → {r.id_edital}": r._asdict()
            for r in top.itertuples(index=False)
        }
        escolha = st.selectbox("Escolha uma oportunidade (ordem de prioridade)", list(rotulos))
        oportunidade = {k: (v.item() if hasattr(v, "item") else v) for k, v in rotulos[escolha].items()}

        col_fatos, col_texto = st.columns([1, 1])
        with col_fatos:
            st.markdown("**1 · Fatos enviados ao modelo**")
            st.code(B.monta_prompt(oportunidade), language="json", wrap_lines=True)
        with col_texto:
            st.markdown("**2 · Rascunho**")
            if st.button("Gerar convite com IA agora", disabled=not chave_ok):
                with st.spinner("Gerando com o Gemini..."):
                    texto, origem = B.chama_modelo(B.monta_prompt(oportunidade))
                if texto:
                    ok = B.confere(texto, oportunidade)
                    st.caption(f"origem: {origem} · verificação: {'ok' if ok else 'revisar'}")
                    st.write(texto)
                else:
                    st.warning(f"Não foi possível gerar agora: {origem}")
            else:
                arquivos = sorted((RAIZ / "outputs" / "convites").glob(f"*_{oportunidade['id_edital']}_{oportunidade['id_startup']}.md"))
                if arquivos:
                    conteudo = arquivos[0].read_text(encoding="utf-8")
                    linhas = [l for l in conteudo.splitlines() if not l.startswith("<!--")]
                    st.caption(f"Arquivo: outputs/convites/{arquivos[0].name}")
                    st.write("\n".join(linhas).strip())
                else:
                    st.caption("Ainda não há convite gerado para esta combinação. Use o botão ao lado (com chave configurada).")

        st.caption("Premissas: o modelo só recebe fatos do edital e da startup; a instrução pede tom "
                   "formal, até 120 palavras e uma pergunta de interesse no fim. Os rascunhos ainda "
                   "passam por revisão humana.")

st.markdown(
    '<div class="rodape">Radar DISEC · case técnico ADTIS · '
    'dados fictícios; premissas no README</div>',
    unsafe_allow_html=True,
)
