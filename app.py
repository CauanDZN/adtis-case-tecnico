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
    [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] {display: none !important;}
    .block-container {padding-top: 2.5rem; padding-bottom: 3rem; max-width: 1280px;}
    [data-testid="stImage"] {padding: 14px 18px 6px 18px; overflow: visible;}
    [data-testid="stImage"] img {margin: 0; overflow: visible;}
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

st.info(
    "⏳ **Aguarde o carregamento.** Este painel roda em um servidor gratuito, que "
    "fica em repouso quando ninguém acessa. A primeira abertura pode levar cerca de "
    "1 minuto; depois disso, as telas respondem rápido.",
    icon=None,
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
    ["1 · Perfil", "2 · Captação", "3 · Oportunidades", "4 · Simulação", "5 · IA"])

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

# ---------- 5. IA ----------
import csv as _csv
import ia_recursos as IR

PASTA_IA = RAIZ / "outputs" / "ia"


@st.cache_data
def le_ia(nome):
    arq = PASTA_IA / nome
    if not arq.exists():
        return []
    with open(arq, encoding="utf-8-sig", newline="") as f:
        return list(_csv.DictReader(f))


@st.cache_data(show_spinner=False)
def pergunta_com_ia(pergunta, segs, ids_ed):
    """Só roda quando o usuário clica em 'Interpretar com IA'. Resultado fica em cache."""
    return IR.interpreta_pergunta(pergunta, list(segs), list(ids_ed))


chave_ok = bool(os.environ.get("GEMINI_API_KEY"))
with tab5:
    st.subheader("Usos de IA no case")
    st.markdown(
        "A IA ajuda em cinco pontos do case. **Ela nunca altera a base sozinha**: "
        "o que ela propõe passa por verificação automática ou por aprovação de uma pessoa."
    )
    if not chave_ok:
        st.caption("Esta versão publicada mostra os resultados já gerados. "
                   "As perguntas funcionam sem chave, com interpretação local.")

    # Só a seção escolhida é montada: evita carregar as seis de uma vez.
    secao = st.radio(
        "Seção", ["Convites", "Resumo", "Perguntas", "Prioridade", "Padronização", "Duplicatas"],
        horizontal=True, label_visibility="collapsed", key="ia_secao")

    # --- Convites (bônus original) ---
    if secao == "Convites":
        st.markdown(
            "**Convite personalizado por oportunidade.** A IA escreve o primeiro rascunho para a startup. "
            "Ela recebe só os dados do edital e da startup (sem e-mail nem CNPJ). Uma pessoa revisa antes do envio."
        )
        if df_op.empty:
            st.info("Não há oportunidades abertas para gerar convites.")
        else:
            top = df_op.sort_values("prioridade").head(30).copy()
            rotulos = {
                f"{r.prioridade:03d} · {r.nome_startup} → {r.id_edital}": r._asdict()
                for r in top.itertuples(index=False)
            }
            escolha = st.selectbox("Startup e edital (ordem de prioridade)", list(rotulos), key="conv_sel")
            oportunidade = {k: (v.item() if hasattr(v, "item") else v) for k, v in rotulos[escolha].items()}
            arquivos = sorted((RAIZ / "outputs" / "convites").glob(
                f"*_{oportunidade['id_edital']}_{oportunidade['id_startup']}.md"))
            texto_pronto = None
            if arquivos:
                linhas = [l for l in arquivos[0].read_text(encoding="utf-8").splitlines() if not l.startswith("<!--")]
                texto_pronto = "\n".join(linhas).strip()
            col_convite, col_dados = st.columns([3, 2])
            with col_convite:
                if st.button("Gerar um novo rascunho com IA", disabled=not chave_ok, key="conv_btn"):
                    with st.spinner("A IA está escrevendo o convite..."):
                        texto, origem = B.chama_modelo(B.monta_prompt(oportunidade))
                    if texto:
                        texto_pronto = texto
                        st.success("Rascunho novo gerado. Revise antes de usar.")
                    else:
                        st.warning(f"Não foi possível gerar agora ({origem}). Mostrando o rascunho salvo.")
                if texto_pronto:
                    st.markdown(
                        f"<div style='background:#fff;border:1px solid #e5ecec;border-left:5px solid #0f8a6a;"
                        f"border-radius:12px;padding:18px 22px;line-height:1.6;color:#1d2f33;'>"
                        f"{texto_pronto.replace(chr(10), '<br>')}</div>",
                        unsafe_allow_html=True,
                    )
                    if B.confere(texto_pronto, oportunidade):
                        st.caption("⚠ Revise: o texto pode não citar o edital ou o valor máximo.")
                    else:
                        st.caption("✔ O texto cita o edital e o valor máximo do projeto.")
                else:
                    st.info("Ainda não há rascunho para esta escolha.")
            with col_dados:
                st.markdown("**O que a IA recebeu**")
                st.markdown(
                    f"- **Startup:** {oportunidade['nome_startup']}\n"
                    f"- **Segmento:** {oportunidade['segmento']} · **Estágio:** {oportunidade['estagio']} · "
                    f"**TRL {oportunidade['trl']}**\n"
                    f"- **Edital:** {oportunidade['id_edital']} · {oportunidade['nome_edital']}\n"
                    f"- **Órgão:** {oportunidade['orgao']}\n"
                    f"- **Valor máximo:** {B.formata_valor(oportunidade['valor_maximo_projeto'])}\n"
                    f"- **Prazo:** faltam {int(oportunidade['dias_ate_encerramento'])} dias"
                )
                with st.expander("Ver o texto enviado ao modelo"):
                    st.code(B.monta_prompt(oportunidade), language="json", wrap_lines=True)

    # --- Resumo executivo ---
    if secao == "Resumo":
        st.markdown(
            "**Resumo para a diretoria.** A IA lê os indicadores do painel e escreve 4 a 5 frases. "
            "Cada número do texto é conferido contra os indicadores antes de aparecer."
        )
        resumo = le_ia("resumo_executivo.csv")
        if resumo:
            r0 = resumo[0]
            st.markdown(
                f"<div style='background:#fff;border:1px solid #e5ecec;border-left:5px solid #07384f;"
                f"border-radius:12px;padding:18px 22px;line-height:1.7;color:#1d2f33;font-size:1.02rem;'>"
                f"{r0['texto']}</div>", unsafe_allow_html=True)
            ok = r0["verificacao"] == "ok"
            st.caption(f"{'✔ Números conferidos' if ok else '⚠ ' + r0['verificacao']} · origem: {r0['origem']}")
        else:
            st.info("Resumo ainda não gerado.")

    # --- Perguntas em linguagem natural ---
    if secao == "Perguntas":
        st.markdown(
            "**Pergunte em português.** A IA escolhe uma consulta de uma lista fechada. "
            "Ela não escreve SQL nem mexe nos dados. Sem chave, a pergunta é interpretada por regras simples."
        )
        exemplos = ("oportunidades de telemedicina · o que encerra em 10 dias · o que fecha em 20 dias · "
                    "startups com TRL de 4 a 6 em Fortaleza · oportunidades do ED03 · top 5 prioridades")
        st.caption(f"Exemplos: {exemplos}")
        pergunta = st.text_input("Sua pergunta", value="startups com TRL de 4 a 6 em Fortaleza", key="perg")
        if pergunta.strip():
            segs = sorted({s["segmento"] for s in startups.values()})
            ids_ed = sorted(editais)
            pedir_ia = st.button("Interpretar com IA", disabled=not chave_ok, key="perg_ia")
            if pedir_ia and chave_ok:
                st.session_state["perg_ia_texto"] = pergunta
            usar_ia = chave_ok and st.session_state.get("perg_ia_texto") == pergunta
            if usar_ia:
                with st.spinner("A IA está interpretando a pergunta..."):
                    consulta = pergunta_com_ia(pergunta, tuple(segs), tuple(ids_ed))
            else:
                consulta = {**IR.interpreta_offline(pergunta, segs), "origem": "regras locais"}
            lista_op = [dict(o) for o in opps]
            lista_st = [dict(s) for s in startups.values()]
            resultado = IR.executa_consulta(consulta, lista_op, lista_st)
            nomes_consulta = {
                "oportunidades_por_segmento": "oportunidades de um segmento",
                "oportunidades_por_edital": "oportunidades de um edital",
                "oportunidades_com_prazo": "oportunidades que encerram em breve",
                "startups_por_faixa_trl": "startups por faixa de TRL",
                "top_prioridade": "maior prioridade",
            }
            st.markdown(
                f"**Consulta escolhida:** {nomes_consulta[consulta['consulta']]} · "
                f"parâmetros {consulta['parametros']} · origem: {consulta['origem']}")
            if resultado:
                st.dataframe(pd.DataFrame(resultado).head(50), hide_index=True)
                st.caption(f"{len(resultado)} resultado(s).")
            elif consulta["consulta"] == "oportunidades_com_prazo":
                prazo_min = min(int(float(o["dias_ate_encerramento"])) for o in opps) if opps else None
                st.info(f"Nenhuma oportunidade encerra em até {consulta['parametros']['dias']} dias. "
                        + (f"A mais próxima encerra em {prazo_min} dias." if prazo_min is not None else ""))
            else:
                st.info("Nenhum resultado para esta consulta.")

    # --- Justificativa da prioridade ---
    if secao == "Prioridade":
        st.markdown(
            "**Por que cada oportunidade está nesta posição.** A IA escreve uma frase por oportunidade, "
            "usando só os fatos do ranking. Os números são conferidos."
        )
        just = le_ia("justificativa_prioridade.csv")
        if just:
            st.dataframe(pd.DataFrame(just)[["prioridade", "id_edital", "id_startup", "justificativa", "verificacao"]],
                         hide_index=True, width="stretch")
        else:
            st.info("Justificativas ainda não geradas.")

    # --- Padronização ---
    if secao == "Padronização":
        st.markdown(
            "**Padronização de textos.** A IA agrupa grafias diferentes de segmento, município e estágio. "
            "Nada é gravado na base: cada proposta fica como **pendente** até uma pessoa aprovar."
        )
        padr = le_ia("padronizacao_proposta.csv")
        if padr:
            st.dataframe(pd.DataFrame(padr), hide_index=True, width="stretch")
        else:
            st.info("Propostas de padronização ainda não geradas.")

    # --- Duplicatas ---
    if secao == "Duplicatas":
        st.markdown(
            "**Possíveis cadastros duplicados.** A IA avalia pares com nomes parecidos. "
            "A decisão de unificar fica com a equipe, e o caso entra no relatório de qualidade."
        )
        dup = le_ia("duplicatas_proposta.csv")
        if dup:
            st.dataframe(pd.DataFrame(dup)[["nome_a", "nome_b", "similaridade", "avaliacao_ia", "motivo"]],
                         hide_index=True, width="stretch")
        else:
            st.info("Análise de duplicatas ainda não gerada.")

st.markdown(
    '<div class="rodape">Radar DISEC · case técnico ADTIS · '
    'dados fictícios; premissas no README</div>',
    unsafe_allow_html=True,
)
