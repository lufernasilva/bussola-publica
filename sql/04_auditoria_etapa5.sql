-- ============================================================================
-- Bússola Pública — Auditoria de fechamento da Etapa 5 (somente leitura)
--
-- Só usa SELECT: pode ser executado com o usuário bussola_reader.
-- Resultado registrado em 05/12/2026, após o alerta das 06h e a carga manual das 08h47 (README, seção "Métricas & FinOps"):
--   5.1 -> 8.976 proposições (29/10 a 04/12 18h12), 2.290 votações, 170.038 despesas,
--          0 duplicatas e 0 órfãos nas chaves estrangeiras.
--   5.2 -> 0 proposições pendentes de classificação e 0 de resumo.
--   5.3 -> legado anterior a 01/12 marcado como notificado (sql/05);
--          60 alertas enviados em 6 execuções de 10 (3 testes de 30/11 a 02/12 e as
--          06h de 03, 04 e 05/12), nenhum repetido, 7 novos na fila.
-- Enviado de verdade = notificado_em preenchido; legado suprimido = notificado_em NULL.
-- ============================================================================

-- 5.1 — Volume e período coberto (meta: 30+ dias)
SELECT
    (SELECT COUNT(*) FROM fato_proposicoes)                     AS proposicoes,
    (SELECT COUNT(*) FROM fato_votacoes)                        AS votacoes,
    (SELECT COUNT(*) FROM fato_despesas)                        AS despesas,
    (SELECT COUNT(*) FROM dim_deputados)                        AS deputados,
    (SELECT COUNT(*) FROM dim_partidos)                         AS partidos,
    (SELECT COUNT(*) FROM dim_tempo)                            AS dias_dim_tempo,
    (SELECT MIN(data_apresentacao)::date FROM fato_proposicoes) AS data_inicial,
    (SELECT MAX(data_apresentacao)::date FROM fato_proposicoes) AS data_final;

-- 5.1 — Duplicatas (esperado: tudo 0)
SELECT
    (SELECT COUNT(*) - COUNT(DISTINCT id_proposicao) FROM fato_proposicoes) AS dup_proposicoes,
    (SELECT COUNT(*) - COUNT(DISTINCT id_votacao)    FROM fato_votacoes)    AS dup_votacoes,
    (SELECT COUNT(*) - COUNT(DISTINCT id_despesa)    FROM fato_despesas)    AS dup_despesas;

-- 5.1 — Integridade referencial (esperado: tudo 0)
SELECT
    (SELECT COUNT(*) FROM fato_despesas d
       LEFT JOIN dim_deputados x USING (id_deputado)
      WHERE d.id_deputado IS NOT NULL AND x.id_deputado IS NULL)            AS despesa_sem_deputado,
    (SELECT COUNT(*) FROM fato_despesas d
       LEFT JOIN dim_tempo t ON t.data_id = d.data_documento
      WHERE d.data_documento IS NOT NULL AND t.data_id IS NULL)             AS despesa_sem_data,
    (SELECT COUNT(*) FROM fato_votacoes v
       LEFT JOIN dim_tempo t ON t.data_id = v.data_votacao
      WHERE v.data_votacao IS NOT NULL AND t.data_id IS NULL)               AS votacao_sem_data,
    (SELECT COUNT(*) FROM dim_deputados d
       LEFT JOIN dim_partidos p ON p.sigla = d.sigla_partido
      WHERE d.sigla_partido IS NOT NULL AND p.sigla IS NULL)                AS deputado_sem_partido;

-- 5.1 — Votações de proposições fora da janela extraída (informativo, não é erro:
-- a Câmara vota proposições antigas; por isso o sql/03 removeu essa FK)
SELECT COUNT(*) AS votacoes_de_proposicoes_antigas
FROM fato_votacoes v
LEFT JOIN fato_proposicoes p USING (id_proposicao)
WHERE v.id_proposicao IS NOT NULL AND p.id_proposicao IS NULL;

-- 5.2 — Cobertura da IA sobre todo o histórico (esperado: pendentes = 0)
SELECT
    (SELECT COUNT(*) FROM fato_proposicoes WHERE tema_ia IS NOT NULL)              AS classificadas,
    (SELECT COUNT(*) FROM fato_proposicoes
      WHERE tema_ia IS NULL AND ementa IS NOT NULL AND btrim(ementa) <> '')        AS pendentes_classificacao,
    (SELECT COUNT(*) FROM fato_proposicoes WHERE ementa IS NULL OR btrim(ementa) = '') AS sem_ementa,
    (SELECT COUNT(*) FROM fato_proposicoes WHERE is_tema_critico)                  AS criticas,
    (SELECT COUNT(*) FROM fato_proposicoes WHERE resumo_executivo IS NOT NULL)     AS com_resumo,
    (SELECT COUNT(*) FROM fato_proposicoes
      WHERE is_tema_critico AND resumo_executivo IS NULL)                          AS pendentes_resumo;

-- 5.3 — Alertas: elegíveis, enviados e fila (anti-spam: no máximo 10 por execução)
SELECT
    COUNT(*)                                     AS elegiveis,
    COUNT(*) FILTER (WHERE notificado_em IS NOT NULL)                   AS enviados,
    COUNT(*) FILTER (WHERE notificado_telegram AND notificado_em IS NULL) AS legado_suprimido,
    COUNT(*) FILTER (WHERE NOT notificado_telegram)                     AS na_fila
FROM fato_proposicoes
WHERE is_tema_critico
  AND resumo_executivo IS NOT NULL
  AND sigla_tipo IN ('PL', 'PLP', 'PEC', 'MPV');

-- 5.3 — Alertas enviados por execução, no horário de Brasília (prova do agendamento
-- recorrente). notificado_em é gravado em UTC: sem o AT TIME ZONE, os testes da noite
-- caem no dia seguinte.
SELECT to_char(notificado_em AT TIME ZONE 'America/Sao_Paulo', 'DD/MM/YYYY HH24:MI') AS execucao,
       COUNT(*) AS alertas
FROM fato_proposicoes
WHERE notificado_em IS NOT NULL
GROUP BY 1
ORDER BY MIN(notificado_em);
