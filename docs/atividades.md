# Plano de atividades — Case técnico ADTIS

Prazo de entrega: **quinta-feira, 24/12/2026, até 14h** (entregas depois disso não são avaliadas).
Dúvidas: enviar até **terça, 22/12, 9h**. Respostas da ADTIS até **22/12, meio-dia**.
Estimativa do enunciado: 6 a 8 horas de dedicação. Trabalho individual.

## Cronograma

| # | Atividade | Data limite | Entregável / critério de pronto | Status |
|---|---|---|---|---|
| 1 | Confirmar recebimento do e-mail da ADTIS | 21/12 | Resposta enviada (texto em `docs/emails.md`) | Pendente (ação do candidato) |
| 2 | Estruturar o projeto e ler o enunciado | 21/12 | Pasta criada, requisitos mapeados | Feito |
| 3 | ETL: carga, deduplicação, validação de CNPJ, log de qualidade | 21/12 | `python src/etl.py` roda sem erro; log gerado | Feito |
| 4 | Análises: perfil, captação, oportunidades, simulação | 21/12 | `python src/analise.py` gera as tabelas em `outputs/` | Feito |
| 5 | Enviar dúvidas sobre as regras do case | 22/12, 9h | E-mail com as perguntas de `docs/emails.md` | Pendente |
| 6 | Revisar premissas à luz das respostas da ADTIS | 22/12, 12h | README atualizado se alguma premissa mudar | Pendente |
| 7 | Rodar o painel localmente, conferir números e capturas | 22/12 | `streamlit run app.py` abre; 3 a 5 capturas salvas | Pendente |
| 8 | Publicar o painel (Streamlit Community Cloud ou Looker Studio) | 23/12 | Link público funcionando em aba anônima | Pendente |
| 9 | Montar a proposta de produto em até 6 slides, a partir de `docs/proposta.md` | 23/12 | PDF com 6 slides | Pendente |
| 10 | Bônus de IA (opcional): rascunho de convite por oportunidade | 23/12 | Código ou fluxo + um exemplo de saída no README | Pendente (opcional) |
| 11 | Revisar README: qualidade, premissas, declaração de uso de IA | 23/12 | README completo; declaração de IA preenchida | Pendente |
| 12 | Ensaio da apresentação de 15 min e preparação das perguntas da banca | 23/12 | Ensaio cronometrado; respostas para as perguntas de `docs/proposta.md` | Pendente |
| 13 | Montar o e-mail de entrega e enviar | 24/12, até 12h (margem) | Anexos: link do repositório ou .zip, link do painel, PDF da proposta | Pendente |

## Entregáveis (enunciado)

1. Código e banco de dados (Parte 1): repositório (GitHub/GitLab) ou `.zip` do projeto.
2. README com relatório de qualidade, modelo de dados e instruções de execução: dentro do repositório ou do `.zip`.
3. Painel (Parte 2): link público, ou arquivo `.pbix`, com 3 a 5 capturas de tela.
4. Proposta de produto (Parte 3): PDF com até 6 slides.

Assunto do e-mail de entrega: **Case Técnico ADTIS — [seu nome completo]**, enviado em resposta ao e-mail do processo.

## Checklist antes de enviar

- [ ] `python src/etl.py` e `python src/analise.py` rodam do zero em uma pasta limpa.
- [ ] Números do README conferem com `outputs/` (rodar de novo se algo mudou).
- [ ] Premissas registradas no README, incluindo as respostas da ADTIS.
- [ ] Declaração de uso de IA preenchida com o que foi efetivamente feito.
- [ ] Painel abre pelo link público, em aba anônima.
- [ ] Proposta em PDF com até 6 slides.
- [ ] Arquivo `.zip` ou link de repositório testado.
- [ ] Nenhum dado fora do case publicado (confidencialidade: o enunciado e as bases ficam no repositório do case).
- [ ] E-mail enviado antes de 14h de 24/12, com o assunto no formato pedido.
