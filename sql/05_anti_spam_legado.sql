-- ============================================================================
-- Bússola Pública — Etapa 5.3: controle anti-spam do histórico
--
-- Marca como "já notificado" o legado da carga histórica: proposições
-- críticas apresentadas ANTES de 01/12/2026 (os primeiros alertas saíram na
-- noite de 30/11) que ainda não tinham sido enviadas. Assim o Telegram só recebe
-- proposições novas, que chegam pelo pipeline diário.
--
-- Convenção: as linhas marcadas aqui ficam com notificado_em = NULL.
--   notificado_telegram = TRUE  e notificado_em preenchido -> enviado pelo n8n
--   notificado_telegram = TRUE  e notificado_em NULL       -> legado suprimido
--
-- Aplicado em 04/12/2026: 649 proposições críticas marcadas (48 delas eram
-- PL/PLP/PEC/MPV e estavam na fila do Telegram). Pode rodar de novo sem
-- efeito colateral: só toca o que ainda está com notificado_telegram = FALSE.
-- Requer o usuário de escrita (postgres), não o bussola_reader.
-- ============================================================================

-- 1. Prévia: o que será marcado
SELECT COUNT(*) AS criticas_legado,
       COUNT(*) FILTER (WHERE sigla_tipo IN ('PL', 'PLP', 'PEC', 'MPV')
                          AND resumo_executivo IS NOT NULL) AS estavam_na_fila
FROM fato_proposicoes
WHERE is_tema_critico
  AND NOT notificado_telegram
  AND data_apresentacao < DATE '2026-12-01';

-- 2. Marcação (notificado_em fica NULL de propósito)
UPDATE fato_proposicoes
SET notificado_telegram = TRUE
WHERE is_tema_critico
  AND NOT notificado_telegram
  AND data_apresentacao < DATE '2026-12-01';

-- Para desfazer (volta o legado para a fila do Telegram):
-- UPDATE fato_proposicoes
-- SET notificado_telegram = FALSE
-- WHERE notificado_telegram AND notificado_em IS NULL;
