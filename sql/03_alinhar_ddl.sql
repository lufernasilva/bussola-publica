-- =============================================================================
-- Bússola Pública — 03: alinhar os scripts ao banco real do Supabase
--
-- Rodado automaticamente pela Etapa 2 (src/carga_supabase.py), logo depois do
-- 01_etapa2_supabase.sql. Tudo aqui pode rodar de novo sem apagar dados.
-- =============================================================================

-- 1) fato_votacoes.id_proposicao NÃO deve ter chave estrangeira.
--    O desenho da Etapa 2 (ver 01_etapa2_supabase.sql, parte 3) já previa isso:
--    muitas votações se referem a proposições antigas, fora da janela de datas
--    extraída pela Etapa 1. Com a FK, a carga inteira era desfeita quando a
--    Câmara votava uma proposição antiga (ex.: id 2633467 em 04/12/2026).
ALTER TABLE fato_votacoes DROP CONSTRAINT IF EXISTS fato_votacoes_id_proposicao_fkey;

-- 2) Colunas que a carga grava em fato_proposicoes e já existem no banco real,
--    mas não estavam nos scripts.
ALTER TABLE fato_proposicoes ADD COLUMN IF NOT EXISTS uri           TEXT;
ALTER TABLE fato_proposicoes ADD COLUMN IF NOT EXISTS atualizado_em TIMESTAMP;
