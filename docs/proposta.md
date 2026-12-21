# Parte 3 — Proposta de produto digital (roteiro de 6 slides)

**Produto sugerido: Radar de Fomento DISEC.** Um painel e alerta que cruza startups e editais, mostra quem está pronto para concorrer e direciona a mentoria da ADTIS para quem está perto de ser aprovado.

Slides em PDF, até 6. Abaixo, o conteúdo de cada um, com os números já calculados em `outputs/`.

## Slide 1 — Problema e usuário
- **Problema:** cadastros de startups e editais estão espalhados em planilhas, com duplicados e grafias diferentes. A diretoria leva dias para responder perguntas simples de fomento.
- **Dado que sustenta:** 118 cadastros viraram 110 startups; 164 propostas viraram 155 válidas. Foram 8 cadastros duplicados e 50 grafias corrigidas.
- **Usuários:** gestão da ADTIS (decisão), analistas de captação (lista de ação) e startups do DISEC (alerta de edital).

## Slide 2 — Solução e escopo do MVP
- **MVP em 90 dias:**
  1. Base única de startups, editais e propostas, com validação de cadastro.
  2. Painel com perfil, captação por órgão e taxa de aprovação.
  3. Lista de oportunidades abertas com prioridade explicada.
  4. Alerta por e-mail para a startup e para o analista quando um edital abre para o perfil dela.
- **Fora do MVP:** integração com sistemas de órgãos, cobrança e portal de propostas.

## Slide 3 — Como os dados e o painel do case servem de base
- As três tabelas do case são o modelo de dados do produto (`sql/schema.sql`).
- As regras de elegibilidade (segmento, estágio, TRL, CNPJ) viram regras de alerta.
- O cálculo de taxa de aprovação e a prioridade pelo valor esperado viram o núcleo do ranking.
- Números de referência: **332 pares edital-startup elegíveis** em aberto em 15/01/2027, **R$ 4,59 mi** de recurso aprovado no histórico.

## Slide 4 — Modelo de receita e valor para a ADTIS
- **Valor para a ADTIS:** mais startups aprovadas em fomento e mais recurso captado pelo DISEC, o que reforça a missão de transferência de tecnologia.
- **Receita (opções para discutir):**
  - Assinatura anual cobrada de órgãos parceiros ou do próprio DISEC.
  - Mentoria paga pelas startups, com preço em função do ganho esperado de recurso.
  - Taxa de sucesso sobre o recurso captado com apoio da ADTIS (com teto por startup).
- **Efeito estimado da mentoria:** +10 pp de aprovação nas startups com TRL 4 a 6 gera **R$ 1,69 mi** de recurso adicional esperado (cenário do item 4).

## Slide 5 — Métrica principal de sucesso
- **Métrica principal:** recurso aprovado por startup ativa no DISEC, por ano.
- **Métricas de apoio:** taxa de aprovação das propostas apoiadas pela mentoria; tempo entre abertura do edital e submissão; percentual de cadastros válidos (CNPJ, TRL, segmento).
- **Meta sugerida para 12 meses:** dobrar a taxa de aprovação nas propostas apoiadas em relação à base de 34,6% do histórico. [Confirmar a meta com a diretoria.]

## Slide 6 — Próximos passos (primeiros 90 dias)
- **Dias 1–30:** validar o problema com 5 a 8 entrevistas (gestão, analistas e startups); acertar a fonte oficial de cadastro; corrigir a base com a equipe.
- **Dias 31–60:** entregar o MVP (painel + lista de oportunidades) para um grupo piloto de 10 startups e 2 órgãos.
- **Dias 61–90:** medir a métrica principal no piloto; decidir o modelo de receita; planejar a expansão para o restante do DISEC.
- **Riscos:** qualidade do cadastro na origem; dependência de dados de editais atualizados; LGPD (e-mail e dados de contato).

---

## Roteiro da apresentação (15 min, se a banca pedir)

1. **Problema (2 min):** cadastros espalhados e as três perguntas da diretoria.
2. **Base (3 min):** o que foi encontrado, as decisões e as premissas. Mostrar o log de qualidade.
3. **Painel (4 min):** perfil, captação, oportunidades e a simulação com o slider.
4. **Produto (4 min):** MVP, modelo de valor, métrica e próximos passos.
5. **Perguntas (15 min).**

## Perguntas prováveis da banca

- **Por que a taxa de referência usa o edital e não o órgão?** Porque o edital tem regras próprias; o órgão só é usado quando há menos de 5 decisões no edital.
- **Por que "Indeferida" conta como reprovada?** É uma rejeição formal. A premissa está no README; se a ADTIS considerar diferente, a taxa sobe, e o painel recalcula.
- **Por que 10 pp na simulação?** É um valor de referência para discutir. O slider do painel deixa testar qualquer valor de 0 a 30 pp.
- **O que faria com as 6 startups sem TRL?** Pediria o dado ao cadastro. Enquanto isso, elas não entram nas oportunidades, para não sugerir uma inscrição sem base.
- **Como lidaria com os dados de contato das startups?** Minimizaria o uso (só e-mail de contato, para alerta), registraria o consentimento e cumpriria a LGPD.
- **Quais partes foram feitas com IA?** Ver a declaração no README. Posso explicar qualquer trecho do código e das premissas.
