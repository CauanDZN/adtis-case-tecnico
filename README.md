# Case técnico ADTIS — Coordenador(a) de Inovação, Dados e Produtos Digitais

Projeto de dados sobre o ecossistema do DISEC (Distrito de Inovação em Saúde do Ceará): base confiável, painel de decisão e proposta de produto digital. Todos os dados são fictícios.

Data de referência do case: **15/01/2027**.

## Como rodar

Requisitos: Python 3.10+. O ETL e a análise usam só a biblioteca padrão. O painel precisa de Streamlit e pandas.

```powershell
cd "D:\Projetos\adtis-case-tecnico"
python src/etl.py          # limpa as bases, grava db/adtis.sqlite e outputs/log_qualidade.csv
python src/analise.py 10   # gera as tabelas de análise em outputs/ (parâmetro = pontos pp da mentoria)
pip install -r requirements.txt
streamlit run app.py       # painel de decisão (versão Streamlit)
```

### Versão React (para publicar na Vercel)

O mesmo painel existe em React + Vite, na pasta `web/`. Ele não tem servidor de dados: lê um JSON gerado pela análise.

```powershell
python src/exporta_web.py  # gera web/public/dados.json a partir da análise e das saídas de IA
cd web
npm install
npm run dev                # abre o painel em http://localhost:5173
```

Publicação: na Vercel, importe o repositório e escolha `web` como Root Directory. A variável `GEMINI_API_KEY` é opcional: ela habilita o botão "Interpretar com IA" (perguntas) e "Gerar um novo rascunho com IA" (convites), ambos via funções em `web/api/`. Sem a chave, os botões ficam indisponíveis e o painel mostra as saídas já geradas. Detalhes em `web/README.md`.

## Testes

`python -m unittest discover -s tests -v`: valida CNPJ, a fórmula da taxa e as contagens da base limpa (110 startups, 155 propostas). `tests/test_ia.py` valida a conferência numérica da IA, o catálogo de consultas e o modo offline, sem chamar a API.

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `data/raw/` | Três CSVs originais, sem alteração |
| `src/etl.py` | Limpeza, deduplicação, validação de CNPJ, log de qualidade e carga no SQLite |
| `sql/schema.sql` | Modelo de dados (três tabelas com chaves e restrições) |
| `src/analise.py` | Perfil, captação, oportunidades com prioridade e simulação da mentoria |
| `app.py` | Painel Streamlit com as quatro abas do case e a aba de IA |
| `web/` | Mesmo painel em React + Vite, para publicar na Vercel |
| `src/exporta_web.py` | Gera `web/public/dados.json` para o painel React |
| `src/ia_recursos.py` | Cinco usos de IA: resumo, justificativas, perguntas, padronização e duplicatas |
| `outputs/` | Tabelas geradas (CSV, com BOM para abrir acentos no Excel) |
| `docs/` | Atividades, roteiro da proposta (Parte 3) e textos de e-mail |

## Parte 1 — Base de dados e qualidade

### Modelo de dados
Três tabelas, detalhadas em `sql/schema.sql`:
- `startups` (110 registros únicos): chave `id_startup`; CNPJ normalizado com status `valido`, `invalido` ou `ausente`.
- `editais` (24): chave `id_edital`; segmentos e estágios elegíveis normalizados.
- `participacoes` (155 válidas): chave `id_participacao`, com FK para startup e edital.

### Problemas encontrados e decisões
O log completo está em `outputs/log_qualidade.csv` (uma linha por ocorrência).

| Problema | Ocorrências | Decisão |
|---|---|---|
| Cadastros duplicados de startups (mesmo CNPJ, e-mail ou nome; alguns com "S.A."/"LTDA") | 8 | Unificados no código mais antigo; `ids_duplicados` guarda os originais |
| Participações apontando para cadastro duplicado | 6 | Redirecionadas para o código canônico |
| Participações com startup inexistente (ST199, ST205, ST230, ST248, ST260) | 6 | Excluídas das análises |
| Participações repetidas (PA0058, PA0063, PA0109) | 3 | Mantida a primeira ocorrência |
| Datas em formato dd/mm/aaaa, misturadas com ISO | 39 | Convertidas para aaaa-mm-dd |
| CNPJ ausente | 9 | Marcado como `ausente`; inelegível a editais que exigem CNPJ |
| CNPJ com dígitos verificadores inválidos | 5 | Marcado como `invalido`; inelegível a editais que exigem CNPJ |
| TRL ausente | 4 | Nulo; inelegível a editais com faixa de TRL |
| TRL fora da escala 1–9 (valor 12) | 2 | Nulo |
| Grafia fora do padrão em segmento, estágio ou município (caixa, acento, "Fortaleza - CE", "Eusebio") | 50 | Padronizada para a grafia oficial |
| Status com grafia diferente (reprovado, APROVADA, aprovado) | 13 | Padronizado para Aprovada / Reprovada / Indeferida / Em análise |
| Proposta aprovada sem valor aprovado | 3 | Mantida; não entra no total de recurso captado |
| Valor aprovado maior que o solicitado (PA0148) | 1 | Mantido e sinalizado para revisão |
| Submissão fora da janela do edital (PA0155 em ED24; PA0127 em ED21) | 2 | Mantidas e sinalizadas |
| Data de entrada no programa posterior à data de referência (ST039, 10/03/2027) | 1 | Mantida e sinalizada |

## Parte 2 — Painel de decisão

Respostas às três perguntas da diretoria, com os números atuais da base:

**1. Perfil das startups e gargalos de maturidade**
- Estágio: Operação 35 (31,8%), Tração 28 (25,5%), Validação 27 (24,5%), Ideação 13 (11,8%), Escala 7 (6,4%).
- Nenhuma startup está abaixo da faixa de TRL esperada para o seu estágio. Em Operação, 11 estão acima da faixa (TRL 7 a 9). Isso sugere que o gargalo não é maturidade técnica, e sim acesso a fomento e qualidade do cadastro.
- Seis startups não têm TRL informado e não entram nas contas de elegibilidade.

**2. Captação e conversão por edital**
- Recurso aprovado total: **R$ 4.590.000**.
- Taxa geral de aprovação: **36,5%** das decisões (46 aprovadas ÷ 126 decididas = aprovadas + reprovadas, conforme o enunciado).
- Por órgão: Sebrae tem a maior captação (R$ 1,60 mi, taxa de 45,7%). EMBRAPII tem a maior taxa (50%, com 14 decisões). FUNCAP tem a menor taxa entre os órgãos com volume (24,0%, com 25 decisões).
- Por edital, os resultados estão em `outputs/captacao_edital.csv`.

**3. Oportunidades abertas e startups a incentivar**
- Editais abertos em 15/01/2027: ED01 a ED07 (7 editais).
- **332 pares edital-startup elegíveis** que ainda não submeteram proposta ao edital.
- Critério de prioridade: **valor esperado = valor máximo do projeto × taxa de aprovação de referência**. Desempate: menos dias até o encerramento. O ranking privilegia o valor possível e o prazo curto.
- Lista completa e ordenada em `outputs/oportunidades_abertas.csv`.

**4. Simulação do programa de mentoria**
- Universo: 196 pares edital-startup com TRL de 4 a 6.
- Com +10 pp de aprovação: recurso adicional esperado de **R$ 1,69 mi** sobre uma base esperada de R$ 5,53 mi (+31%).
- O valor X é um controle do painel (aba 4) e também o argumento de `src/analise.py`. A tabela `outputs/simulacao_mentoria.csv` traz X de 0 a 25 pp.

## Premissas (registradas conforme o enunciado)

1. **Taxa de aprovação = aprovadas ÷ (aprovadas + reprovadas)**, como pede o enunciado. Propostas "Indeferida" e "Em análise" ficam fora da taxa e aparecem em colunas próprias.
2. **Faixa de TRL esperada por estágio** (usada só no gargalo de maturidade): Ideação 1–3, Validação 3–5, Operação 4–6, Tração 6–8, Escala 7–9.
3. **Taxa de referência por edital** só é usada com pelo menos 5 decisões. Abaixo disso, usa a do órgão e, se não houver, a geral.
4. **Valor médio por proposta** na simulação é o valor médio aprovado do edital (ou do órgão, ou geral).
5. **Elegibilidade:** segmento e estágio dentro da lista do edital ("Todos" aceita qualquer segmento), TRL dentro da faixa, CNPJ válido quando o edital exige. Startup sem TRL não é elegível.
6. **Datas dd/mm/aaaa** são lidas como dia/mês/ano (padrão brasileiro).
7. **Duplicatas** são detectadas por CNPJ com 14 dígitos, depois por e-mail, depois por nome normalizado (sem "S.A."/"LTDA").
8. **Valor esperado da simulação** não é recurso já contratado; é uma expectativa com base nas taxas históricas.

## Parte 3 — Proposta de produto digital

Roteiro de 6 slides em `docs/proposta.md`. Tema: **Radar de Fomento DISEC**, um painel e alerta que cruza startups e editais e direciona a mentoria para quem está perto de ser aprovado.

## Bônus de IA

Script `src/bonus_ia.py`: gera um rascunho de convite personalizado para cada uma das 5 primeiras oportunidades da lista (`outputs/oportunidades_abertas.csv`), usando o **Gemini** (modelo `gemini-3.5-flash-lite`, configurável por `GEMINI_MODEL`).

- **Fluxo:** para cada oportunidade, o script monta um prompt só com fatos do edital e da startup (sem e-mail nem CNPJ), pede o rascunho à API e confere se o texto cita o edital e o valor máximo. O resultado vai para `outputs/convites/`, com a origem e a verificação no cabeçalho de cada arquivo.
- **Sem chave:** o script gera um rascunho por modelo fixo (offline), marcado como tal.
- **Chave:** `GEMINI_API_KEY` em `.env` (não versionar nem incluir no `.zip` de entrega) ou no ambiente.
- **Exemplo de saída:** `outputs/convites/001_ED03_ST001.md`, gerado pelo `gemini-3.5-flash-lite`. Revisão humana feita: um erro de digitação ("convita") foi corrigido para "convida". Os rascunhos ainda precisam de leitura antes de qualquer envio.

### Outros cinco usos de IA (`src/ia_recursos.py`)

Todos seguem a mesma regra: a IA propõe, a verificação automática ou uma pessoa decide. Nada altera o banco.

| Uso | O que a IA faz | Verificação / limite | Saída |
|---|---|---|---|
| Resumo executivo | Escreve 4 a 5 frases para a diretoria a partir dos indicadores do painel | Cada número do texto é conferido contra os indicadores | `outputs/ia/resumo_executivo.csv` |
| Justificativa da prioridade | Uma frase por oportunidade explicando a posição no ranking | Números conferidos contra valor, teto, taxa, prazo e TRL; o ranking continua sendo a regra de `src/analise.py` | `outputs/ia/justificativa_prioridade.csv` |
| Pergunta em português (aba Perguntas) | Escolhe uma consulta de um catálogo fixo e com parâmetros validados | Sem SQL gerado; sem chave, interpreta por regras simples | exibido no painel |
| Padronização de textos | Agrupa grafias diferentes de segmento, município e estágio | Nada é gravado: cada proposta fica **pendente** para aprovação humana | `outputs/ia/padronizacao_proposta.csv` |
| Possíveis duplicatas | Avalia pares de nomes parecidos (ex.: "ImunoScan" / "Imunoscan") | Pares pré-filtrados por similaridade de texto; decisão humana | `outputs/ia/duplicatas_proposta.csv` |

- **Sem chave:** o painel publicado mostra as saídas já geradas (`outputs/ia/`). As perguntas funcionam sem chave, por regras simples. O resumo e as justificativas usam texto fixo, marcado como `offline`.
- **Gerar de novo:** `python src/ia_recursos.py` (usa `GEMINI_API_KEY`).
- **Testes:** `tests/test_ia.py` cobre a conferência numérica, o catálogo de consultas e o modo offline, sem chamar a API.

## Uso de IA (declaração)

Este projeto foi desenvolvido com apoio do assistente de IA Claude (Claude Code), usado para:

- estruturar o código e escrever os scripts de ETL, análise e o painel Streamlit;
- redigir e revisar os documentos (README, roteiro da proposta, rascunhos de e-mail);
- conferir os resultados (testes de execução e capturas de tela do painel).

O bônus usa a API do Gemini como recurso do próprio projeto: gera rascunhos de convite a partir de fatos do edital e da startup, sempre com conferência automática. Na versão React, a mesma API responde às perguntas em português (consulta de um catálogo fixo) e gera novos rascunhos de convite, por funções serverless que só aceitam dados do próprio case. As decisões de limpeza de dados, as premissas e a leitura dos resultados são de responsabilidade do candidato, que deve revisá-las e defendê-las na apresentação.

## Status

| Item | Status |
|---|---|
| ETL e log de qualidade | Pronto (`python src/etl.py`) |
| Análises e tabelas de saída | Pronto (`python src/analise.py`) |
| Painel Streamlit | Pronto e publicado em https://adtis-case-tecnico.onrender.com/ (Render, plano gratuito: a primeira abertura pode demorar) |
| Painel React (Vercel) | Pronto e publicado em https://adtis-teste-tecnico.vercel.app/ (mesmos números do Streamlit; IA ao vivo pelos botões da aba IA) |
| Capturas de tela (3 a 5) | Feitas a partir do painel (`outputs/capturas/`) |
| Proposta de produto (PDF, até 6 slides) | Pronta: `docs/proposta_produto.pdf` (6 slides) |
| Bônus de IA | Pronto (`python src/bonus_ia.py`), com exemplos gerados pelo Gemini |
| Envio por e-mail | Pendente; prazo 24/12/2026 às 14h. Rascunhos em `docs/emails.md` |
