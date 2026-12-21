"""Bônus de IA: rascunhos de convite personalizados por oportunidade.

Para cada oportunidade do ranking (outputs/oportunidades_abertas.csv), monta um
prompt só com fatos do edital e da startup (sem e-mail nem CNPJ) e pede um
rascunho ao modelo. Depois confere se o rascunho cita o edital e o valor.

Modos:
  - Com GEMINI_API_KEY definida: chama a Gemini API (HTTP, sem SDK).
  - Sem chave, ou se a chamada falhar: usa um rascunho por modelo fixo (offline),
    marcado como tal no cabeçalho do arquivo.

Uso:
  python src/bonus_ia.py [quantidade]        (padrão: 5 primeiras da prioridade)
Variáveis opcionais:
  GEMINI_MODEL  (padrão: gemini-2.5-flash; confira o nome atual do modelo no Google AI Studio)
"""
import csv
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent.parent


def carrega_env(arquivo=RAIZ / ".env"):
    """Lê pares CHAVE=valor de .env para o ambiente, sem sobrescrever variáveis já definidas."""
    if not arquivo.exists():
        return
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


carrega_env()
ENTRADA = RAIZ / "outputs" / "oportunidades_abertas.csv"
SAIDA = RAIZ / "outputs" / "convites"
MODELO = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent"

INSTRUCOES = (
    "Você escreve convites curtos e formais, em português do Brasil, da equipe de inovação "
    "do DISEC (ADTIS) para uma startup. Use somente os fatos fornecidos. Não invente prazos, "
    "valores, órgãos ou resultados. Máximo de 120 palavras. Termine com uma pergunta de "
    "confirmação de interesse."
)


def formata_valor(v):
    return f"R$ {float(v):,.0f}".replace(",", ".")


def monta_prompt(o):
    fatos = {
        "startup": o["nome_startup"],
        "segmento": o["segmento"],
        "estagio": o["estagio"],
        "trl": o["trl"],
        "municipio": o["municipio"],
        "edital": o["id_edital"],
        "nome_do_edital": o["nome_edital"],
        "orgao": o["orgao"],
        "valor_maximo_do_projeto": formata_valor(o["valor_maximo_projeto"]),
        "dias_ate_encerramento": int(o["dias_ate_encerramento"]),
    }
    return "Escreva o convite para esta oportunidade, com base nestes fatos:\n" + json.dumps(
        fatos, ensure_ascii=False, indent=2)


def chama_modelo(prompt):
    chave = os.environ.get("GEMINI_API_KEY")
    if not chave:
        return None, "offline"
    corpo = json.dumps({
        "systemInstruction": {"parts": [{"text": INSTRUCOES}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": 400, "temperature": 0.4},
    }).encode("utf-8")
    req = urllib.request.Request(API_URL.format(modelo=MODELO), data=corpo, method="POST", headers={
        "x-goog-api-key": chave,
        "content-type": "application/json",
    })
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            dados = json.loads(r.read().decode("utf-8"))
        partes = dados["candidates"][0]["content"]["parts"]
        texto = "".join(p.get("text", "") for p in partes)
        return texto.strip(), f"gemini ({MODELO})"
    except (urllib.error.URLError, KeyError, IndexError, ValueError) as e:
        return None, f"offline (falha na API: {type(e).__name__})"


def rascunho_offline(o):
    return (
        f"Olá, {o['nome_startup']}.\n\n"
        f"A equipe de inovação do DISEC identificou que o edital {o['id_edital']} "
        f"({o['nome_edital']}), do órgão {o['orgao']}, está aberto e pode se encaixar no perfil "
        f"da {o['nome_startup']} (segmento {o['segmento']}, estágio {o['estagio']}, TRL {o['trl']}). "
        f"O valor máximo por projeto é de {formata_valor(o['valor_maximo_projeto'])}, e as "
        f"inscrições encerram em {o['dias_ate_encerramento']} dias.\n\n"
        "Podemos marcar uma conversa para avaliar a candidatura? Tem interesse?"
    )


def confere(texto, o):
    """Verificação mínima: o rascunho cita o edital e o valor máximo."""
    problemas = []
    if o["id_edital"] not in texto:
        problemas.append("não cita o edital")
    if formata_valor(o["valor_maximo_projeto"]) not in texto:
        problemas.append("não cita o valor máximo")
    return problemas


def main(quantidade=5):
    with open(ENTRADA, encoding="utf-8-sig", newline="") as f:
        oportunidades = list(csv.DictReader(f))
    oportunidades = sorted(oportunidades, key=lambda o: int(o["prioridade"]))[:quantidade]
    SAIDA.mkdir(parents=True, exist_ok=True)

    indice = []
    for o in oportunidades:
        texto, origem = chama_modelo(monta_prompt(o))
        if texto is None:
            motivo = origem
            texto, origem = rascunho_offline(o), motivo
        problemas = confere(texto, o)
        nome = f"{o['prioridade'].zfill(3)}_{o['id_edital']}_{o['id_startup']}.md"
        cabecalho = (f"<!-- origem: {origem} | prioridade {o['prioridade']} | "
                     f"verificação: {'ok' if not problemas else '; '.join(problemas)} -->\n\n")
        (SAIDA / nome).write_text(cabecalho + texto + "\n", encoding="utf-8")
        indice.append((o["prioridade"], o["id_edital"], o["nome_startup"], origem,
                       "ok" if not problemas else "; ".join(problemas)))

    print(f"{len(indice)} rascunhos em {SAIDA}")
    for linha in indice:
        print(" | ".join(linha))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
