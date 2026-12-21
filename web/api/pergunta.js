// Função serverless da Vercel: interpreta a pergunta com o Gemini e devolve uma consulta do catálogo.
// A chave GEMINI_API_KEY fica só no servidor (variável de ambiente da Vercel), nunca no navegador.
// Espelha src/ia_recursos.py: a IA escolhe uma consulta fixa, não escreve SQL.

const CATALOGO = {
  oportunidades_por_segmento: { descricao: "oportunidades abertas de um segmento", parametros: { segmento: "texto" } },
  oportunidades_por_edital: { descricao: "oportunidades abertas de um edital (ex.: ED03)", parametros: { id_edital: "texto" } },
  oportunidades_com_prazo: { descricao: "oportunidades que encerram em até N dias", parametros: { dias: "número" } },
  startups_por_faixa_trl: {
    descricao: "startups com TRL entre um mínimo e um máximo, opcionalmente num município",
    parametros: { trl_min: "número", trl_max: "número", municipio: "texto (opcional)" },
  },
  top_prioridade: { descricao: "as N oportunidades de maior prioridade", parametros: { n: "número" } },
};

const INSTRUCOES = "Responda somente com JSON válido.";
const MODELO = process.env.GEMINI_MODEL || "gemini-3.5-flash-lite";

function validaConsulta(dic) {
  if (!dic || !CATALOGO[dic.consulta]) return null;
  const p = dic.parametros || {};
  const nome = dic.consulta;
  if (nome === "oportunidades_por_segmento") return { consulta: nome, parametros: { segmento: String(p.segmento || "").trim() } };
  if (nome === "oportunidades_por_edital") return { consulta: nome, parametros: { id_edital: String(p.id_edital || "").trim().toUpperCase() } };
  if (nome === "oportunidades_com_prazo") {
    const dias = Number.parseInt(p.dias ?? 30, 10);
    return Number.isNaN(dias) ? null : { consulta: nome, parametros: { dias } };
  }
  if (nome === "startups_por_faixa_trl") {
    const min = Number.parseInt(p.trl_min ?? 1, 10);
    const max = Number.parseInt(p.trl_max ?? 9, 10);
    if (Number.isNaN(min) || Number.isNaN(max)) return null;
    return { consulta: nome, parametros: { trl_min: min, trl_max: max, municipio: String(p.municipio || "").trim() } };
  }
  const n = Number.parseInt(p.n ?? 10, 10);
  return Number.isNaN(n) ? null : { consulta: nome, parametros: { n: Math.max(1, Math.min(n, 50)) } };
}

export default async function handler(req, res) {
  if (req.method !== "POST") {
    res.status(405).json({ erro: "Use POST." });
    return;
  }
  const chave = process.env.GEMINI_API_KEY;
  if (!chave) {
    res.status(503).json({ erro: "IA indisponível: chave não configurada no servidor." });
    return;
  }
  const { pergunta = "", segmentos = [] } = req.body || {};
  const texto = String(pergunta).slice(0, 200);
  if (!texto.trim()) {
    res.status(400).json({ erro: "Pergunta vazia." });
    return;
  }

  const catalogoTxt = Object.entries(CATALOGO)
    .map(([k, v]) => `- ${k}: ${v.descricao} (parâmetros: ${JSON.stringify(v.parametros)})`)
    .join("\n");
  const prompt =
    "Converta a pergunta em UMA das consultas abaixo e responda somente com JSON no formato " +
    '{"consulta": "...", "parametros": {...}}.\n' +
    `Consultas:\n${catalogoTxt}\n` +
    `Segmentos válidos: ${segmentos.join(", ")}\n` +
    `Pergunta: ${texto}`;

  try {
    const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${MODELO}:generateContent`, {
      method: "POST",
      headers: { "x-goog-api-key": chave, "content-type": "application/json" },
      body: JSON.stringify({
        systemInstruction: { parts: [{ text: INSTRUCOES }] },
        contents: [{ role: "user", parts: [{ text: prompt }] }],
        generationConfig: { maxOutputTokens: 200, temperature: 0 },
      }),
    });
    if (!r.ok) throw new Error(`Gemini respondeu ${r.status}`);
    const dados = await r.json();
    const saida = dados.candidates[0].content.parts.map((p) => p.text || "").join("").trim();
    const limpa = validaConsulta(JSON.parse(saida.replace(/^```(json)?/, "").replace(/```$/, "").trim()));
    if (!limpa) throw new Error("consulta fora do catálogo");
    res.status(200).json({ ...limpa, origem: `gemini (${MODELO})` });
  } catch (e) {
    res.status(502).json({ erro: "A IA não respondeu uma consulta válida." });
  }
}
