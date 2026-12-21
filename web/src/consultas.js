// Consultas da aba "Perguntas". Espelha src/ia_recursos.py: catálogo fixo, sem SQL.

export const NOMES_CONSULTA = {
  oportunidades_por_segmento: "oportunidades de um segmento",
  oportunidades_por_edital: "oportunidades de um edital",
  oportunidades_com_prazo: "oportunidades que encerram em breve",
  startups_por_faixa_trl: "startups por faixa de TRL",
  top_prioridade: "maior prioridade",
};

// Interpretação local (sem IA), igual ao fallback de ia_recursos.interpreta_offline.
export function interpretaOffline(pergunta, segmentos, municipios = []) {
  const q = pergunta.toLowerCase();
  const nums = (q.match(/\d+/g) || []).map(Number);
  for (const s of segmentos) {
    if (q.includes(s.toLowerCase())) {
      return { consulta: "oportunidades_por_segmento", parametros: { segmento: s } };
    }
  }
  const edital = q.match(/ed\d{2}/);
  if (edital) {
    return { consulta: "oportunidades_por_edital", parametros: { id_edital: edital[0].toUpperCase() } };
  }
  if (q.includes("trl") && nums.length >= 2) {
    // Usa o nome do município como está nos dados (ex.: "Fortaleza").
    const municipio = municipios.find((m) => q.includes(m.toLowerCase())) || "";
    return {
      consulta: "startups_por_faixa_trl",
      parametros: { trl_min: nums[0], trl_max: nums[1], municipio },
    };
  }
  if ((q.includes("encerr") || q.includes("fech") || q.includes("prazo")) && nums.length) {
    return { consulta: "oportunidades_com_prazo", parametros: { dias: nums[0] } };
  }
  return { consulta: "top_prioridade", parametros: { n: nums.length ? nums[0] : 10 } };
}

// Roda a consulta sobre as listas já carregadas. Não gera SQL.
export function executaConsulta(c, oportunidades, startups) {
  const p = c.parametros;
  const minusc = (s) => String(s || "").toLowerCase();
  switch (c.consulta) {
    case "oportunidades_por_segmento":
      return oportunidades.filter((o) => minusc(o.segmento) === minusc(p.segmento));
    case "oportunidades_por_edital":
      return oportunidades.filter((o) => o.id_edital === p.id_edital);
    case "oportunidades_com_prazo":
      return oportunidades.filter((o) => Number(o.dias_ate_encerramento) <= p.dias);
    case "startups_por_faixa_trl":
      return startups
        .filter((s) => s.trl !== null && s.trl !== "" && p.trl_min <= Number(s.trl) && Number(s.trl) <= p.trl_max
          && (!p.municipio || minusc(s.municipio) === minusc(p.municipio)));
    case "top_prioridade":
      return [...oportunidades].sort((a, b) => a.prioridade - b.prioridade).slice(0, p.n);
    default:
      return [];
  }
}
