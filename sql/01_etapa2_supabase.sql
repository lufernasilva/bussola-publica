-- =============================================================================
-- Bússola Pública — Etapa 2: expansão do DDL no Supabase (PostgreSQL)
-- =============================================================================
--
-- Este arquivo é executado automaticamente pelo src/carga_supabase.py.
-- Também pode ser colado no SQL Editor do Supabase, se preferir.
--
-- Ele pode rodar quantas vezes for preciso sem erro e sem apagar dados:
--   * "CREATE TABLE IF NOT EXISTS"      -> só cria a tabela se ela não existir
--   * "ADD COLUMN IF NOT EXISTS"        -> só cria a coluna se ela não existir
--   * "CREATE INDEX IF NOT EXISTS"      -> só cria o índice se ele não existir
--
-- Modelo de dados (Star Schema) conforme o README.md:
--   * DIMENSÕES: dim_partidos, dim_deputados, dim_tempo
--   * FATOS:     fato_proposicoes, fato_votacoes, fato_despesas
-- =============================================================================


-- -----------------------------------------------------------------------------
-- PARTE 1 — Completar as tabelas que já existem desde a Fase 0
-- -----------------------------------------------------------------------------

-- dim_partidos: coluna prevista no README (a API /partidos não traz; fica vazia por enquanto)
ALTER TABLE dim_partidos  ADD COLUMN IF NOT EXISTS status   VARCHAR(50);

-- dim_deputados: colunas previstas no README que a Etapa 1 já entrega
ALTER TABLE dim_deputados ADD COLUMN IF NOT EXISTS url_foto TEXT;
ALTER TABLE dim_deputados ADD COLUMN IF NOT EXISTS email    VARCHAR(150);

-- fato_proposicoes: a API traz proposições sem ementa (ex.: requerimentos recém
-- protocolados). Com NOT NULL a carga falharia, então a coluna passa a aceitar vazio.
ALTER TABLE fato_proposicoes ALTER COLUMN ementa DROP NOT NULL;

-- fato_proposicoes: era DATE e perdia o horário da apresentação ("2026-11-23 01:38").
-- TIMESTAMP guarda data + hora. (Se já for TIMESTAMP, o comando não muda nada.)
ALTER TABLE fato_proposicoes ALTER COLUMN data_apresentacao TYPE TIMESTAMP;

-- fato_proposicoes: colunas reservadas para as próximas etapas.
-- A carga da Etapa 2 NÃO escreve nelas, para nunca apagar o trabalho dos colegas.
-- Etapa 3 (IA & FinOps):
ALTER TABLE fato_proposicoes ADD COLUMN IF NOT EXISTS tema_ia             VARCHAR(120);
ALTER TABLE fato_proposicoes ADD COLUMN IF NOT EXISTS similaridade_tema   NUMERIC(6,5);
ALTER TABLE fato_proposicoes ADD COLUMN IF NOT EXISTS is_tema_critico     BOOLEAN;
ALTER TABLE fato_proposicoes ADD COLUMN IF NOT EXISTS resumo_executivo    TEXT;
-- Etapa 4 (Automação & Alertas):
ALTER TABLE fato_proposicoes ADD COLUMN IF NOT EXISTS notificado_telegram BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE fato_proposicoes ADD COLUMN IF NOT EXISTS notificado_em       TIMESTAMPTZ;


-- -----------------------------------------------------------------------------
-- PARTE 2 — dim_tempo: um registro por dia do calendário
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dim_tempo (
    data_id     DATE        PRIMARY KEY,                             -- ex.: 2026-11-26
    ano         SMALLINT    NOT NULL,
    mes         SMALLINT    NOT NULL CHECK (mes BETWEEN 1 AND 12),
    dia         SMALLINT    NOT NULL CHECK (dia BETWEEN 1 AND 31),
    trimestre   SMALLINT    NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
    dia_semana  VARCHAR(15) NOT NULL                                 -- ex.: quinta-feira
);


-- -----------------------------------------------------------------------------
-- PARTE 3 — fato_votacoes: votações realizadas na Câmara
-- id_proposicao NÃO tem chave estrangeira: muitas votações se referem a
-- proposições antigas, que não estão na janela de datas extraída pela Etapa 1.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fato_votacoes (
    id_votacao     VARCHAR(50) PRIMARY KEY,                          -- texto, ex.: 2532113-40
    id_proposicao  BIGINT,                                           -- pode ser vazio
    data_votacao   DATE        NOT NULL REFERENCES dim_tempo (data_id),
    descricao      TEXT,
    aprovacao      BOOLEAN                                           -- vazio = sem informação
);


-- -----------------------------------------------------------------------------
-- PARTE 4 — fato_despesas: gastos da cota parlamentar
-- id_despesa é o código (hash MD5) que a Etapa 1 gera para cada lançamento.
-- cod_documento NÃO é UNIQUE: a API repete esse código (telefonia vem "0",
-- passagens aéreas repetem o mesmo código), como mostra o notebook 02.
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS fato_despesas (
    id_despesa           CHAR(32)      PRIMARY KEY,
    cod_documento        TEXT,
    id_deputado          INTEGER       NOT NULL REFERENCES dim_deputados (id_deputado),
    ano                  SMALLINT      NOT NULL,
    mes                  SMALLINT      NOT NULL CHECK (mes BETWEEN 1 AND 12),
    tipo_despesa         TEXT          NOT NULL,
    valor_documento      NUMERIC(12,2),
    valor_glosa          NUMERIC(12,2) NOT NULL DEFAULT 0,
    valor_liquido        NUMERIC(12,2) NOT NULL,
    data_documento       DATE          REFERENCES dim_tempo (data_id),   -- pode ser vazio
    nome_fornecedor      TEXT,
    cnpj_cpf_fornecedor  VARCHAR(14),                                    -- só números
    url_documento        TEXT
);


-- -----------------------------------------------------------------------------
-- PARTE 5 — Índices: deixam mais rápidas as consultas que filtram por essas colunas
-- -----------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_votacoes_data      ON fato_votacoes (data_votacao);
CREATE INDEX IF NOT EXISTS idx_votacoes_prop      ON fato_votacoes (id_proposicao);
CREATE INDEX IF NOT EXISTS idx_despesas_deputado  ON fato_despesas (id_deputado, ano, mes);
CREATE INDEX IF NOT EXISTS idx_despesas_data      ON fato_despesas (data_documento);


-- -----------------------------------------------------------------------------
-- PARTE 6 — Segurança (RLS) igual às tabelas da Fase 0
-- No Supabase, tabelas do schema "public" ficam expostas pela API REST.
-- Com RLS ligado e sem nenhuma política, a API pública não lê nem escreve nada.
-- O usuário "postgres" (usado pela carga) é o dono das tabelas e não é afetado.
-- -----------------------------------------------------------------------------
ALTER TABLE dim_tempo     ENABLE ROW LEVEL SECURITY;
ALTER TABLE fato_votacoes ENABLE ROW LEVEL SECURITY;
ALTER TABLE fato_despesas ENABLE ROW LEVEL SECURITY;
