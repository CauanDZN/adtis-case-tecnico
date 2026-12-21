import { useMemo, useState } from "react";
import {
  Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import dados from "../public/dados.json";
import { interpretaOffline, executaConsulta, NOMES_CONSULTA } from "./consultas.js";

// ---------- formatação ----------
const brl = (v) => (v == null ? "—" : "R$ " + Math.round(v).toLocaleString("pt-BR"));
const pct = (v, casas = 1) => (v == null ? "—" : (v * 100).toFixed(casas).replace(".", ",") + "%");
const num = (v) => (v == null || v === "" ? "—" : Number(v).toLocaleString("pt-BR"));
const milhoes = (v) => (v / 1e6).toFixed(1).replace(".", ",") + " mi";

const SECOES = ["Perfil", "Captação", "Oportunidades", "Simulação", "IA"];

// ---------- componentes simples ----------
function Tabela({ colunas, linhas, chave }) {
  return (
    <div className="tabela-wrap">
      <table className="tabela">
        <thead>
          <tr>{colunas.map((c) => <th key={c.campo}>{c.rotulo}</th>)}</tr>
        </thead>
        <tbody>
          {linhas.map((l, i) => (
            <tr key={chave ? l[chave] + "-" + i : i}>
              {colunas.map((c) => (
                <td key={c.campo} className={c.classe || ""}>
                  {c.formata ? c.formata(l[c.campo]) : (l[c.campo] ?? "")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Barras({ pontos, campo, categoria, formata = num }) {
  return (
    <div className="grafico">
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={pontos} margin={{ top: 8, right: 12, left: 0, bottom: 60 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e5ecec" vertical={false} />
          <XAxis dataKey={categoria} interval={0} angle={-25} textAnchor="end" height={80}
                 tick={{ fontSize: 12, fill: "#5b7478" }} />
          <YAxis tickFormatter={formata} tick={{ fontSize: 12, fill: "#5b7478" }} width={90} />
          <Tooltip formatter={(v) => formata(v)} />
          <Bar dataKey={campo} fill="#0f8a6a" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function Cartao({ rotulo, valor }) {
  return (
    <div className="kpi">
      <div className="rotulo">{rotulo}</div>
      <div className="valor">{valor}</div>
    </div>
  );
}

function Aviso({ tipo = "", children }) {
  return <div className={"aviso " + tipo}>{children}</div>;
}

// ---------- abas 1 a 4 ----------
function AbaPerfil() {
  const { linhas, gargalo } = dados.perfil;
  const por = (dim) => linhas.filter((l) => l.dimensao === dim)
    .map((l) => ({ categoria: l.categoria, quantidade: l.quantidade }));
  return (
    <>
      <h2>Perfil do portfólio</h2>
      <div className="duas">
        <div><h3>Startups por estágio</h3><Barras pontos={por("estagio")} campo="quantidade" categoria="categoria" /></div>
        <div><h3>Startups por segmento</h3><Barras pontos={por("segmento")} campo="quantidade" categoria="categoria" /></div>
      </div>
      <div className="duas">
        <div><h3>Startups por município</h3><Barras pontos={por("municipio")} campo="quantidade" categoria="categoria" /></div>
        <div>
          <h3>Gargalo de maturidade (TRL vs. faixa esperada por estágio)</h3>
          <Tabela
            linhas={gargalo}
            chave="estagio"
            colunas={[
              { campo: "estagio", rotulo: "Estágio" },
              { campo: "faixa_trl_esperada", rotulo: "Faixa TRL" },
              { campo: "total", rotulo: "Total", classe: "num" },
              { campo: "abaixo_da_faixa", rotulo: "Abaixo", classe: "num" },
              { campo: "dentro_da_faixa", rotulo: "Dentro", classe: "num" },
              { campo: "acima_da_faixa", rotulo: "Acima", classe: "num" },
              { campo: "sem_trl", rotulo: "Sem TRL", classe: "num" },
            ]}
          />
        </div>
      </div>
      <p className="nota">Faixa esperada por estágio é premissa do case (ver README). Startups sem TRL aparecem na coluna "Sem TRL".</p>
    </>
  );
}

const COLUNAS_CAPTACAO = [
  { campo: "propostas", rotulo: "Propostas", classe: "num" },
  { campo: "aprovadas", rotulo: "Aprovadas", classe: "num" },
  { campo: "reprovadas", rotulo: "Reprovadas", classe: "num" },
  { campo: "em_analise", rotulo: "Em análise", classe: "num" },
  { campo: "taxa_aprovacao", rotulo: "Taxa", formata: (v) => pct(v), classe: "num" },
  { campo: "valor_aprovado", rotulo: "Valor aprovado", formata: brl, classe: "num" },
];

function AbaCaptacao() {
  const { orgao, edital } = dados.captacao;
  return (
    <>
      <h2>Recurso captado e taxa de aprovação</h2>
      <h3>Por órgão de fomento</h3>
      <Tabela linhas={orgao} chave="nome" colunas={[{ campo: "nome", rotulo: "Órgão de fomento" }, ...COLUNAS_CAPTACAO]} />
      <h3>Valor aprovado por órgão</h3>
      <Barras pontos={orgao} campo="valor_aprovado" categoria="nome" formata={milhoes} />
      <h3>Por edital</h3>
      <Tabela linhas={edital} chave="chave"
              colunas={[{ campo: "chave", rotulo: "Edital" }, { campo: "nome", rotulo: "Nome do edital" }, ...COLUNAS_CAPTACAO]} />
      <p className="nota">Taxa = aprovadas ÷ (aprovadas + reprovadas), como pede o enunciado. "Em análise" e "Indeferida" ficam fora. Sem decisões, a taxa aparece vazia.</p>
    </>
  );
}

function AbaOportunidades() {
  const todos = useMemo(() => [...new Set(dados.oportunidades.map((o) => o.id_edital))].sort(), []);
  const [escolhidos, setEscolhidos] = useState(todos);
  const linhas = dados.oportunidades.filter((o) => escolhidos.includes(o.id_edital));

  const baixar = () => {
    const cab = ["prioridade", "id_edital", "nome_edital", "id_startup", "nome_startup", "valor_esperado", "dias_ate_encerramento"];
    const corpo = linhas.map((o) => cab.map((c) => `"${String(o[c] ?? "").replace(/"/g, '""')}"`).join(";"));
    const blob = new Blob(["\ufeff" + [cab.join(";"), ...corpo].join("\n")], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "oportunidades_filtradas.csv";
    a.click();
  };

  return (
    <>
      <h2>Oportunidades abertas por startup elegível</h2>
      <div className="filtro">
        <span>Editais:</span>
        {todos.map((e) => (
          <label key={e} className="chip">
            <input
              type="checkbox"
              checked={escolhidos.includes(e)}
              onChange={() => setEscolhidos((s) => (s.includes(e) ? s.filter((x) => x !== e) : [...s, e]))}
            />
            {e}
          </label>
        ))}
        <button className="botao" onClick={baixar}>Baixar lista (CSV)</button>
      </div>
      <p className="nota">Prioridade = valor máximo do projeto × taxa de aprovação de referência. Desempate: menos dias até o encerramento.</p>
      <Tabela
        linhas={linhas}
        chave="id_startup"
        colunas={[
          { campo: "prioridade", rotulo: "Prioridade", classe: "num" },
          { campo: "id_edital", rotulo: "Edital" },
          { campo: "nome_edital", rotulo: "Nome do edital" },
          { campo: "nome_startup", rotulo: "Startup" },
          { campo: "segmento", rotulo: "Segmento" },
          { campo: "estagio", rotulo: "Estágio" },
          { campo: "trl", rotulo: "TRL", classe: "num" },
          { campo: "municipio", rotulo: "Município" },
          { campo: "valor_esperado", rotulo: "Valor esperado", formata: brl, classe: "num" },
          { campo: "taxa_referencia", rotulo: "Taxa ref.", formata: (v) => pct(v), classe: "num" },
          { campo: "dias_ate_encerramento", rotulo: "Dias até encerrar", classe: "num" },
        ]}
      />
    </>
  );
}

function AbaSimulacao() {
  const [pontos, setPontos] = useState(10);
  const sim = dados.simulacao[pontos];
  const curva = dados.simulacao.filter((_, i) => i % 5 === 0);
  return (
    <>
      <h2>Efeito da mentoria nas startups com TRL 4 a 6</h2>
      <label className="controle">
        Aumento na taxa de aprovação: <strong>{pontos} pp</strong>
        <input type="range" min="0" max="30" step="1" value={pontos}
               onChange={(e) => setPontos(Number(e.target.value))} />
      </label>
      <div className="trio">
        <Cartao rotulo="Pares edital-startup no alvo" valor={num(sim.pares_edital_startup)} />
        <Cartao rotulo="Recurso esperado sem mentoria" valor={brl(sim.recurso_esperado_sem_mentoria)} />
        <Cartao rotulo="Recurso adicional com mentoria" valor={brl(sim.recurso_adicional)} />
      </div>
      <h3>Recurso esperado com mentoria, por ponto percentual</h3>
      <div className="grafico">
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={curva} margin={{ top: 8, right: 12, left: 0, bottom: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5ecec" vertical={false} />
            <XAxis dataKey="pontos_pp" tick={{ fontSize: 12, fill: "#5b7478" }} />
            <YAxis tickFormatter={milhoes} tick={{ fontSize: 12, fill: "#5b7478" }} width={90} />
            <Tooltip formatter={(v) => brl(v)} />
            <Line type="monotone" dataKey="recurso_esperado_com_mentoria" stroke="#07384f" strokeWidth={3} dot={{ r: 3 }} />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <p className="nota">Premissas: taxa de base do edital (com pelo menos 5 decisões; senão do órgão ou geral); valor médio aprovado do edital como valor por proposta; teto de 100% na taxa.</p>
    </>
  );
}

// ---------- aba IA ----------
function Convite() {
  const top = useMemo(() => dados.oportunidades.slice(0, 30), []);
  const [chave, setChave] = useState(top.length ? `${top[0].id_edital}-${top[0].id_startup}` : "");
  const o = top.find((x) => `${x.id_edital}-${x.id_startup}` === chave);
  const salvo = dados.ia.convites[chave];
  const [novo, setNovo] = useState(null);
  const [gerando, setGerando] = useState(false);
  const [erro, setErro] = useState("");
  const texto = novo ? novo.texto : salvo;

  function trocaChave(v) {
    setChave(v);
    setNovo(null);
    setErro("");
  }

  async function gera() {
    setGerando(true);
    setErro("");
    try {
      const r = await fetch("/api/convite", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ id_edital: o.id_edital, id_startup: o.id_startup }),
      });
      const j = await r.json();
      if (!r.ok) throw new Error(j.erro || "falha");
      setNovo(j);
    } catch (e) {
      setErro(e.message || "Não foi possível gerar agora.");
    } finally {
      setGerando(false);
    }
  }

  return (
    <>
      <p className="nota">Convite personalizado por oportunidade. A IA escreve o primeiro rascunho para a startup, com dados do edital e da startup (sem e-mail nem CNPJ). Uma pessoa revisa antes do envio.</p>
      <label className="controle">
        Startup e edital (ordem de prioridade)
        <select value={chave} onChange={(e) => trocaChave(e.target.value)}>
          {top.map((x) => (
            <option key={`${x.id_edital}-${x.id_startup}`} value={`${x.id_edital}-${x.id_startup}`}>
              {String(x.prioridade).padStart(3, "0")} · {x.nome_startup} → {x.id_edital}
            </option>
          ))}
        </select>
      </label>
      <div className="duas">
        <div>
          <button className="botao" onClick={gera} disabled={gerando || !o}>
            {gerando ? "A IA está escrevendo..." : "Gerar um novo rascunho com IA"}
          </button>
          {erro && <Aviso tipo="erro">{erro}</Aviso>}
          {texto ? (
            <>
              <div className="cartao-texto" style={{ marginTop: 12 }}>
                {texto.split("\n").map((l, i) => <p key={i}>{l}</p>)}
              </div>
              <p className="nota">
                {novo
                  ? `Rascunho gerado agora · origem: ${novo.origem} · ${novo.verificacao === "ok" ? "✔ cita o edital e o valor máximo" : "⚠ revisar: não cita o edital ou o valor"}`
                  : "Rascunho salvo na última geração do projeto. Clique no botão para gerar outro."}
              </p>
            </>
          ) : (
            <Aviso>Ainda não há rascunho salvo para esta escolha. Clique no botão para gerar um.</Aviso>
          )}
        </div>
        {o && (
          <div>
            <h3>O que a IA recebeu</h3>
            <ul className="lista-dados">
              <li><b>Startup:</b> {o.nome_startup}</li>
              <li><b>Segmento:</b> {o.segmento} · <b>Estágio:</b> {o.estagio} · <b>TRL {o.trl}</b></li>
              <li><b>Edital:</b> {o.id_edital} · {o.nome_edital}</li>
              <li><b>Órgão:</b> {o.orgao}</li>
              <li><b>Valor máximo:</b> {brl(o.valor_maximo_projeto)}</li>
              <li><b>Prazo:</b> faltam {num(o.dias_ate_encerramento)} dias</li>
            </ul>
          </div>
        )}
      </div>
    </>
  );
}

function Resumo() {
  const r = dados.ia.resumo[0];
  if (!r) return <Aviso>Resumo ainda não gerado.</Aviso>;
  return (
    <>
      <p className="nota">Resumo para a diretoria. A IA lê os indicadores do painel e escreve 4 a 5 frases. Cada número do texto é conferido contra os indicadores antes de aparecer.</p>
      <div className="cartao-texto destaque">{r.texto}</div>
      <p className="nota">{r.verificacao === "ok" ? "✔ Números conferidos" : "⚠ " + r.verificacao} · origem: {r.origem}</p>
    </>
  );
}

function Perguntas() {
  const exemplos = "oportunidades de telemedicina · o que encerra em 10 dias · o que fecha em 20 dias · startups com TRL de 4 a 6 em Fortaleza · oportunidades do ED03 · top 5 prioridades";
  const [pergunta, setPergunta] = useState("startups com TRL de 4 a 6 em Fortaleza");
  const [consultaIA, setConsultaIA] = useState(null);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState("");
  const segmentos = useMemo(() => [...new Set(dados.startups.map((s) => s.segmento))], []);
  const municipios = useMemo(() => [...new Set(dados.startups.map((s) => s.municipio))], []);

  // Sem clique, a pergunta é interpretada localmente. Com clique, a função /api/pergunta usa o modelo.
  const local = pergunta.trim()
    ? { ...interpretaOffline(pergunta, segmentos, municipios), origem: "regras locais" }
    : null;
  const ativa = carregando ? null : consultaIA && consultaIA.pergunta === pergunta ? consultaIA : local;
  const resultado = ativa ? executaConsulta(ativa, dados.oportunidades, dados.startups) : [];

  async function interpretaComIA() {
    setCarregando(true);
    setErro("");
    try {
      const r = await fetch("/api/pergunta", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ pergunta, segmentos }),
      });
      const j = await r.json();
      if (!r.ok) throw new Error(j.erro || "falha");
      setConsultaIA({ ...j, pergunta });
    } catch (e) {
      setErro("Não foi possível usar a IA agora. Mostrando a interpretação local.");
    } finally {
      setCarregando(false);
    }
  }

  const menorPrazo = Math.min(...dados.oportunidades.map((o) => Number(o.dias_ate_encerramento)));

  return (
    <>
      <p className="nota">Pergunte em português. A IA escolhe uma consulta de uma lista fechada. Ela não escreve SQL nem mexe nos dados. Sem clique, a pergunta é interpretada por regras simples.</p>
      <p className="nota">Exemplos: {exemplos}</p>
      <div className="linha-pergunta">
        <input className="entrada" value={pergunta} onChange={(e) => setPergunta(e.target.value)} placeholder="Sua pergunta" />
        <button className="botao" onClick={interpretaComIA} disabled={carregando || !pergunta.trim()}>
          {carregando ? "Interpretando..." : "Interpretar com IA"}
        </button>
      </div>
      {erro && <Aviso tipo="erro">{erro}</Aviso>}
      {ativa && (
        <>
          <p><b>Consulta escolhida:</b> {NOMES_CONSULTA[ativa.consulta]} · parâmetros {JSON.stringify(ativa.parametros)} · origem: {ativa.origem}</p>
          {resultado.length ? (
            <>
              {ativa.consulta === "startups_por_faixa_trl" ? (
                <Tabela
                  linhas={resultado.slice(0, 50)}
                  chave="id_startup"
                  colunas={[
                    { campo: "nome_startup", rotulo: "Startup" },
                    { campo: "segmento", rotulo: "Segmento" },
                    { campo: "estagio", rotulo: "Estágio" },
                    { campo: "trl", rotulo: "TRL", classe: "num" },
                    { campo: "municipio", rotulo: "Município" },
                  ]}
                />
              ) : (
                <Tabela
                  linhas={resultado.slice(0, 50)}
                  chave="id_startup"
                  colunas={[
                    { campo: "prioridade", rotulo: "Prioridade", classe: "num" },
                    { campo: "nome_startup", rotulo: "Startup" },
                    { campo: "id_edital", rotulo: "Edital" },
                    { campo: "dias_ate_encerramento", rotulo: "Dias até encerrar", classe: "num" },
                  ]}
                />
              )}
              <p className="nota">{resultado.length} resultado(s).</p>
            </>
          ) : ativa.consulta === "oportunidades_com_prazo" ? (
            <Aviso>
              Nenhuma oportunidade encerra em até {ativa.parametros.dias} dias. A mais próxima encerra em {menorPrazo} dias.
            </Aviso>
          ) : (
            <Aviso>Nenhum resultado para esta consulta.</Aviso>
          )}
        </>
      )}
    </>
  );
}

function Prioridade() {
  return (
    <>
      <p className="nota">Por que cada oportunidade está nesta posição. A IA escreve uma frase por oportunidade, usando só os fatos do ranking. Os números são conferidos.</p>
      <Tabela
        linhas={dados.ia.justificativas}
        chave="id_startup"
        colunas={[
          { campo: "prioridade", rotulo: "Prioridade", classe: "num" },
          { campo: "id_edital", rotulo: "Edital" },
          { campo: "id_startup", rotulo: "Startup" },
          { campo: "justificativa", rotulo: "Justificativa" },
          { campo: "verificacao", rotulo: "Verificação" },
        ]}
      />
    </>
  );
}

function Padronizacao() {
  return (
    <>
      <p className="nota">Padronização de textos. A IA agrupa grafias diferentes de segmento, município e estágio. Nada é gravado na base: cada proposta fica pendente até uma pessoa aprovar.</p>
      <Tabela
        linhas={dados.ia.padronizacao}
        colunas={[
          { campo: "campo", rotulo: "Campo" },
          { campo: "original", rotulo: "Original" },
          { campo: "padronizado", rotulo: "Padronizado" },
          { campo: "status", rotulo: "Status" },
        ]}
      />
    </>
  );
}

function Duplicatas() {
  return (
    <>
      <p className="nota">Possíveis cadastros duplicados. A IA avalia pares com nomes parecidos. A decisão de unificar fica com a equipe e o caso entra no relatório de qualidade.</p>
      <Tabela
        linhas={dados.ia.duplicatas}
        colunas={[
          { campo: "nome_a", rotulo: "Nome A" },
          { campo: "nome_b", rotulo: "Nome B" },
          { campo: "similaridade", rotulo: "Similaridade", classe: "num" },
          { campo: "avaliacao_ia", rotulo: "Avaliação da IA" },
          { campo: "motivo", rotulo: "Motivo" },
        ]}
      />
    </>
  );
}

function AbaIA() {
  const [secao, setSecao] = useState("Convites");
  const SUB = { Convites: Convite, Resumo, Perguntas, Prioridade, Padronização: Padronizacao, Duplicatas };
  const Corpo = SUB[secao];
  return (
    <>
      <h2>Usos de IA no case</h2>
      <p className="nota">A IA ajuda em cinco pontos do case. <b>Ela nunca altera a base sozinha</b>: o que ela propõe passa por verificação automática ou por aprovação de uma pessoa.</p>
      <p className="nota"><b>Experimente:</b> gere um convite novo na aba Convites, ou faça uma pergunta em português na aba Perguntas. Os botões chamam a IA ao vivo.</p>
      <div className="subabas">
        {Object.keys(SUB).map((s) => (
          <button key={s} className={"subaba" + (s === secao ? " ativa" : "")} onClick={() => setSecao(s)}>{s}</button>
        ))}
      </div>
      <Corpo />
    </>
  );
}

// ---------- página ----------
const CORPO = { Perfil: AbaPerfil, Captação: AbaCaptacao, Oportunidades: AbaOportunidades, Simulação: AbaSimulacao, IA: AbaIA };

export default function App() {
  const [aba, setAba] = useState("Perfil");
  const k = dados.kpis;
  const Corpo = CORPO[aba];
  return (
    <div className="pagina">
      <header className="topo">
        <img src="/logo_adtis.png" alt="ADTIS" className="logo" />
        <div className="hero">
          <h1>Radar DISEC · Painel de fomento</h1>
          <p>Onde estão as startups, quanto já foi captado e quais editais abertos valem a pena agora. Data de referência: {dados.data_referencia} · dados fictícios do case.</p>
        </div>
      </header>

      <div className="kpis">
        <Cartao rotulo="Startups únicas" valor={num(k.startups)} />
        <Cartao rotulo="Recurso aprovado" valor={brl(k.recurso_aprovado)} />
        <Cartao rotulo="Taxa geral de aprovação" valor={pct(k.taxa_geral)} />
        <Cartao rotulo="Oportunidades abertas" valor={num(k.oportunidades)} />
      </div>

      <nav className="abas">
        {SECOES.map((s) => (
          <button key={s} className={"aba" + (s === aba ? " ativa" : "")} onClick={() => setAba(s)}>
            {s === "Perfil" ? "1 · " : s === "Captação" ? "2 · " : s === "Oportunidades" ? "3 · " : s === "Simulação" ? "4 · " : "5 · "}{s}
          </button>
        ))}
      </nav>

      <main className="conteudo">
        <Corpo />
      </main>

      <footer className="rodape">Radar DISEC · case técnico ADTIS · dados fictícios; premissas no README</footer>
    </div>
  );
}
