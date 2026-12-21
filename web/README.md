# Radar DISEC · versão React (Vercel)

Mesmo painel do `app.py` (Streamlit), agora em React + Vite, pronto para a Vercel.

## Como funciona

- `src/exporta_web.py` roda a análise do projeto e grava `web/public/dados.json`.
  O site só lê esse arquivo; não há banco nem servidor de dados.
- A aba IA mostra as saídas já geradas (`outputs/ia` e `outputs/convites`).
- A pergunta em português chama `api/pergunta.js` (função serverless) quando você clica em
  "Interpretar com IA". Essa função usa a variável `GEMINI_API_KEY`, que fica só no servidor.
  Sem clique, a pergunta usa regras locais, sem chamar a API.

## Rodar localmente

```powershell
cd web
npm install
npm run dev
```

Para atualizar os números depois de mudar os dados:

```powershell
python src/exporta_web.py
```

## Deploy na Vercel

1. Na Vercel, importe o repositório `CauanDZN/adtis-case-tecnico`.
2. Em **Root Directory**, escolha `web`. O framework Vite é detectado sozinho.
3. Em **Settings > Environment Variables**, adicione `GEMINI_API_KEY` (opcional; sem ela, o botão
   "Interpretar com IA" fica indisponível e as regras locais continuam funcionando).
4. Faça o deploy. Cada `git push` na `master` publica de novo.

Observação: a função `/api/pergunta` é pública. Para evitar uso indevido da chave, a pergunta é limitada a 200 caracteres.
