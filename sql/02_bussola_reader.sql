-- =============================================================================
-- Bússola Pública — usuário somente leitura para avaliação (bussola_reader)
-- =============================================================================
--
-- Como aplicar: cole no SQL Editor do Supabase, logado como "postgres", e rode.
-- Pode rodar quantas vezes for preciso: nenhum comando apaga dados e todos
-- verificam antes o que já existe.
--
-- POR QUE ESTE USUÁRIO EXISTE
--   O projeto precisa ter um acesso de leitura ao banco publicado no README.md,
--   para os avaliadores. Por isso a senha dele é PÚBLICA DE PROPÓSITO. A
--   segurança não depende de esconder a senha, e sim do que o usuário pode
--   fazer:
--     * só SELECT, e só nas 6 tabelas do Star Schema;
--     * nada de INSERT/UPDATE/DELETE, nada de criar objetos;
--     * consultas com tempo máximo e número de conexões limitado.
--
-- A SENHA NÃO FICA NESTE ARQUIVO
--   Se o usuário ainda não existir, ele é criado com uma senha provisória.
--   Defina a senha de verdade em seguida, no SQL Editor (fora do Git):
--     ALTER ROLE bussola_reader PASSWORD 'nova_senha_forte';
--   e atualize a seção "Acesso Somente Leitura ao Banco" do README.md.
-- =============================================================================


-- -----------------------------------------------------------------------------
-- PARTE 1 — Criar o usuário (só se ainda não existir)
-- -----------------------------------------------------------------------------
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'bussola_reader') THEN
        CREATE ROLE bussola_reader LOGIN PASSWORD 'TROQUE_ESTA_SENHA_NO_SQL_EDITOR';
        RAISE NOTICE 'bussola_reader criado. Defina a senha com ALTER ROLE ... PASSWORD.';
    END IF;
END
$$;


-- -----------------------------------------------------------------------------
-- PARTE 2 — Permissões: só leitura, só nas tabelas do projeto
-- A lista de tabelas é explícita de propósito (e não "ALL TABLES"): uma tabela
-- criada no futuro NÃO fica visível sem que alguém decida liberá-la.
-- -----------------------------------------------------------------------------
GRANT USAGE ON SCHEMA public TO bussola_reader;
REVOKE CREATE ON SCHEMA public FROM bussola_reader;

-- Tira qualquer permissão de escrita que possa ter sido dada antes...
REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER
    ON dim_partidos, dim_deputados, dim_tempo,
       fato_proposicoes, fato_votacoes, fato_despesas
    FROM bussola_reader;

-- ...e libera só a leitura.
GRANT SELECT
    ON dim_partidos, dim_deputados, dim_tempo,
       fato_proposicoes, fato_votacoes, fato_despesas
    TO bussola_reader;

-- Schemas internos do Supabase (login, arquivos): nenhum acesso.
-- O IF evita erro em bancos que não são Supabase (Neon, PostgreSQL local).
DO $$
DECLARE
    nome_schema TEXT;
BEGIN
    FOREACH nome_schema IN ARRAY ARRAY['auth', 'storage', 'vault', 'realtime']
    LOOP
        IF EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = nome_schema) THEN
            EXECUTE format('REVOKE ALL ON SCHEMA %I FROM bussola_reader', nome_schema);
        END IF;
    END LOOP;
END
$$;


-- -----------------------------------------------------------------------------
-- PARTE 3 — RLS: política de leitura para o bussola_reader
-- As tabelas têm Row Level Security ligado (ver 01_etapa2_supabase.sql). Sem
-- política, um usuário que não é dono da tabela vê ZERO linhas. Esta política
-- libera a leitura de todas as linhas só para o bussola_reader; a API pública
-- do Supabase (anon/authenticated) continua sem acesso.
-- -----------------------------------------------------------------------------
DO $$
DECLARE
    nome_tabela TEXT;
BEGIN
    FOREACH nome_tabela IN ARRAY ARRAY['dim_partidos', 'dim_deputados', 'dim_tempo',
                                       'fato_proposicoes', 'fato_votacoes', 'fato_despesas']
    LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', nome_tabela);
        EXECUTE format('DROP POLICY IF EXISTS leitura_bussola_reader ON %I', nome_tabela);
        EXECUTE format('CREATE POLICY leitura_bussola_reader ON %I '
                       'FOR SELECT TO bussola_reader USING (true)', nome_tabela);
    END LOOP;
END
$$;


-- -----------------------------------------------------------------------------
-- PARTE 4 — Proteção contra abuso
-- * CONNECTION LIMIT: no máximo 10 conexões simultâneas deste usuário. O pooler
--   do Supabase abre mais de uma conexão por usuário, então um limite muito
--   baixo (ex.: 2) causaria erros "too many connections" para os avaliadores.
--   Este limite o próprio usuário NÃO consegue mudar.
-- * As configurações abaixo são o padrão de cada sessão. São uma segunda
--   barreira: quem conhece PostgreSQL pode alterá-las com SET na própria
--   sessão, mas a barreira principal (sem permissão de escrita) não muda.
-- -----------------------------------------------------------------------------
ALTER ROLE bussola_reader CONNECTION LIMIT 10;
ALTER ROLE bussola_reader SET default_transaction_read_only = on;
ALTER ROLE bussola_reader SET statement_timeout = '15s';
ALTER ROLE bussola_reader SET idle_in_transaction_session_timeout = '30s';


-- -----------------------------------------------------------------------------
-- PARTE 5 — Conferência (rode e confira os resultados)
-- -----------------------------------------------------------------------------

-- 5.1 Deve listar só SELECT, e só nas 6 tabelas do projeto.
SELECT table_schema, table_name, privilege_type
FROM information_schema.role_table_grants
WHERE grantee = 'bussola_reader'
ORDER BY table_name, privilege_type;

-- 5.2 Configurações do usuário. Esperado: rolcanlogin = true, rolconnlimit = 10,
--     rolsuper/rolcreaterole/rolcreatedb = false e as 3 configurações acima.
--     Se rolbypassrls = true, o usuário ignora o RLS (lê tudo mesmo sem a
--     política); isso não dá permissão de escrita, mas o ideal é false.
SELECT rolname, rolcanlogin, rolconnlimit, rolsuper, rolcreaterole, rolcreatedb,
       rolbypassrls, rolconfig
FROM pg_roles
WHERE rolname = 'bussola_reader';

-- 5.3 Políticas de leitura criadas (deve listar as 6 tabelas).
SELECT tablename, policyname, cmd, roles
FROM pg_policies
WHERE policyname = 'leitura_bussola_reader'
ORDER BY tablename;

-- 5.4 Teste final, conectado COMO bussola_reader (psql, DBeaver etc.):
--   SELECT COUNT(*) FROM fato_proposicoes;          -- deve funcionar
--   UPDATE fato_proposicoes SET ementa = ementa
--   WHERE id_proposicao = 0;                         -- deve falhar
