-- Modelo de dados do case ADTIS (SQLite).
-- Gerado e preenchido por src/etl.py.

DROP TABLE IF EXISTS participacoes;
DROP TABLE IF EXISTS editais;
DROP TABLE IF EXISTS startups;

CREATE TABLE startups (
    id_startup           TEXT PRIMARY KEY,          -- código canônico (duplicados unificados)
    nome_startup         TEXT NOT NULL,
    cnpj                 TEXT,                      -- somente dígitos, 14 posições ou NULL
    cnpj_status          TEXT NOT NULL CHECK (cnpj_status IN ('valido', 'invalido', 'ausente')),
    segmento             TEXT,
    estagio              TEXT,                      -- Ideação, Validação, Operação, Tração, Escala
    trl                  INTEGER CHECK (trl BETWEEN 1 AND 9),
    municipio            TEXT,
    ano_fundacao         INTEGER,
    num_colaboradores    INTEGER,
    residente_disec      INTEGER CHECK (residente_disec IN (0, 1) OR residente_disec IS NULL),
    data_entrada_programa TEXT,                     -- ISO aaaa-mm-dd
    email_contato        TEXT,
    ids_duplicados       TEXT                       -- códigos originais unificados neste registro
);

CREATE TABLE editais (
    id_edital            TEXT PRIMARY KEY,
    nome_edital          TEXT NOT NULL,
    orgao                TEXT,
    valor_maximo_projeto REAL,
    trl_minimo           INTEGER,
    trl_maximo           INTEGER,
    segmentos_elegiveis  TEXT,                      -- 'Todos' ou lista separada por ';'
    estagios_elegiveis   TEXT,                      -- lista separada por ';'
    exige_cnpj           INTEGER CHECK (exige_cnpj IN (0, 1) OR exige_cnpj IS NULL),
    data_abertura        TEXT,
    data_encerramento    TEXT,
    contrapartida_pct    REAL
);

CREATE TABLE participacoes (
    id_participacao      TEXT PRIMARY KEY,
    id_startup           TEXT NOT NULL REFERENCES startups(id_startup),
    id_edital            TEXT NOT NULL REFERENCES editais(id_edital),
    data_submissao       TEXT,
    status               TEXT NOT NULL CHECK (status IN ('Aprovada', 'Reprovada', 'Indeferida', 'Em análise')),
    valor_solicitado     REAL,
    valor_aprovado       REAL
);

CREATE INDEX idx_part_startup ON participacoes(id_startup);
CREATE INDEX idx_part_edital  ON participacoes(id_edital);
