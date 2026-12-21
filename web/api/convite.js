// Função serverless da Vercel: gera um rascunho novo de convite com o Gemini.
// Só aceita o par (edital, startup) que existe nos dados; o texto é montado no servidor
// a partir desses fatos, então o visitante não consegue mandar um texto livre para o modelo.
// Espelha src/bonus_ia.py (INSTRUCOES, monta_prompt, confere).
import dados from "../public/dados.json" with { type: "json" };

const MODELO = process.env.GEMINI_MODEL || "gemini-3.5-flash-lite";
const INSTRUCOES =
  "Você escreve convites curtos e formais, em português do Brasil, da equipe de inovação " +
  "do DISEC (ADTIS) para uma startup. Use somente os fatos fornecidos. Não invente prazos, " +
  "valores, órgãos ou resultados. Máximo de 120 palavras. Termine com uma pergunta de " +
  "confirmação de interesse.";

// Limite simples por visitante (por instância da função): 8 rascunhos a cada 10 minutos.
const JANELA_MS = 10 * 60 * 1000;
const LIMITE = 8;
const usos = new Map();

function dentroDoLimite(ip) {
  const agora = Date.now();
  const recentes = (usos.get(ip) || []).filter((t) => agora - t < JANELA_MS);
  if (recentes.length >= LIMITE) {
    usos.set(ip, recentes);
    return false;
  }
  recentes.push(agora);
  usos.set(ip, recentes);
  return true;
}

const reais = (v) => `R$ ${Math.round(Number(v)).toLocaleString("pt-BR")}`;

function monta(o) {
  const fatos = {
    startup: o.nome_startup,
    segmento: o.segmento,
    estagio: o.estagio,
    trl: o.trl,
    municipio: o.municipio,
    edital: o.id_edital,
    nome_do_edital: o.nome_edital,
    orgao: o.orgao,
    valor_maximo_do_projeto: reais(o.valor_maximo_projeto),
    dias_ate_encerramento: Number.parseInt(o.dias_ate_encerramento, 10),
  };
  return "Escreva o convite para esta oportunidade, com base nestes fatos:\n" + JSON.stringify(fatos, null, 2);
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
  const ip = String(req.headers["x-forwarded-for"] || req.socket?.remoteAddress || "anon").split(",")[0].trim();
  if (!dentroDoLimite(ip)) {
    res.status(429).json({ erro: "Muitos rascunhos em pouco tempo. Tente de novo em alguns minutos." });
    return;
  }

  const { id_edital, id_startup } = req.body || {};
  const o = dados.oportunidades.find((x) => x.id_edital === id_edital && x.id_startup === id_startup);
  if (!o) {
    res.status(404).json({ erro: "Oportunidade não encontrada." });
    return;
  }

  try {
    const r = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${MODELO}:generateContent`, {
      method: "POST",
      headers: { "x-goog-api-key": chave, "content-type": "application/json" },
      body: JSON.stringify({
        systemInstruction: { parts: [{ text: INSTRUCOES }] },
        contents: [{ role: "user", parts: [{ text: monta(o) }] }],
        generationConfig: { maxOutputTokens: 400, temperature: 0.4 },
      }),
    });
    if (!r.ok) throw new Error(`Gemini respondeu ${r.status}`);
    const j = await r.json();
    const texto = j.candidates[0].content.parts.map((p) => p.text || "").join("").trim();
    // Mesma conferência do Python: o texto precisa citar o edital e o valor máximo.
    const confere = texto.includes(o.id_edital) && texto.includes(reais(o.valor_maximo_projeto));
    res.status(200).json({ texto, origem: `gemini (${MODELO})`, verificacao: confere ? "ok" : "revisar" });
  } catch (e) {
    res.status(502).json({ erro: "A IA não respondeu agora. Tente de novo." });
  }
}
