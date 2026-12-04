import json                                       # ler os arquivos .json da camada Silver
import os                                         # ler variáveis de ambiente (DATABASE_URL)
from datetime import date, datetime, timedelta    # trabalhar com datas
from pathlib import Path                          # montar caminhos de pastas e arquivos

# As duas bibliotecas abaixo já estão no requirements.txt do projeto
import psycopg2                                   # conversar com o PostgreSQL (Supabase)
from psycopg2.extras import execute_values        # enviar muitas linhas de uma só vez
from dotenv import load_dotenv                    # ler o arquivo .env


# ---------------------------------------------------------------------------
# CONFIGURAÇÃO: onde ficam os arquivos
# ---------------------------------------------------------------------------
# .parent sobe uma pasta: src/carga_supabase.py -> src -> raiz do projeto.
PASTA_RAIZ_DO_PROJETO = Path(__file__).resolve().parent.parent

# Pasta onde a Etapa 1 salvou os dados limpos
PASTA_SILVER = PASTA_RAIZ_DO_PROJETO / "data" / "silver"

# Arquivo SQL que cria/completa as tabelas da Etapa 2
ARQUIVO_SQL_ETAPA_2 = PASTA_RAIZ_DO_PROJETO / "sql" / "01_etapa2_supabase.sql"

# Quantas linhas mandamos ao Supabase em cada "pacote".
LINHAS_POR_PACOTE = 1000

# Nomes em português para preencher a coluna dia_semana da dim_tempo.
# A posição na lista segue o Python: weekday() devolve 0 para segunda ... 6 para domingo.
NOMES_DOS_DIAS_DA_SEMANA = [
    "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
    "sexta-feira", "sábado", "domingo",
]

load_dotenv()   # copia as variáveis do .env para o ambiente do Python


# ===========================================================================
# PARTE 1 — FUNÇÕES DE APOIO
# ===========================================================================

def ler_arquivo_silver(nome_do_arquivo):
    """
    Lê o arquivo da pasta data/silver e devolve uma lista de dicionários.

    Cada dicionário é um registro. Exemplo de um partido:
        {"id_partido": 36898, "sigla": "AVANTE", "nome": "Avante", ...}

    Se o arquivo não existir, o programa para.
    """
    caminho_do_arquivo = PASTA_SILVER / f"{nome_do_arquivo}.json"

    if not caminho_do_arquivo.exists():
        print(f"ERRO: o arquivo {caminho_do_arquivo} não foi encontrado.")
        print("Rode primeiro a Etapa 1 com o comando:  python src/etl_camara.py")
        raise SystemExit(1)   # encerra o programa

    texto_do_arquivo = caminho_do_arquivo.read_text(encoding="utf-8")
    lista_de_registros = json.loads(texto_do_arquivo)
    print(f"  Lido {caminho_do_arquivo.name}: {len(lista_de_registros)} registros")
    return lista_de_registros


def deixar_so_a_data(texto_com_data_e_hora):
    """
    Recebe um texto de data vindo do Silver e devolve só a data.

    Exemplo:  "2026-11-26T00:00:00.000"  ->  "2026-11-26"

    Se o valor estiver vazio (None), devolve None.
    """
    if texto_com_data_e_hora is None:
        return None
    # Os 10 primeiros caracteres são exatamente "AAAA-MM-DD"
    return texto_com_data_e_hora[:10]


def deixar_data_e_hora_no_formato_do_banco(texto_com_data_e_hora):
    """
    Recebe um texto de data e hora vindo do Silver e devolve no formato
    que o PostgreSQL entende.

    Exemplo:  "2026-11-23T01:38:00.000"  ->  "2026-11-23 01:38:00"

    Se o valor estiver vazio (None), devolve None.
    """
    if texto_com_data_e_hora is None:
        return None
    # Os 19 primeiros caracteres são "AAAA-MM-DDTHH:MM:SS"; trocamos o "T" por espaço
    return texto_com_data_e_hora[:19].replace("T", " ")


def esconder_senha(endereco_do_banco):
    """
    Devolve o endereço do banco sem a senha, para exibir na tela.

    Exemplo:
        "postgresql://usuario:SENHA@servidor:6543/postgres"
     -> "servidor:6543/postgres"
    """
    return endereco_do_banco.split("@")[-1]


def contar_linhas_da_tabela(cursor, nome_da_tabela):
    """
    Verificar quantas linhas tem na tabela.
    """
    cursor.execute(f"SELECT COUNT(*) FROM {nome_da_tabela}")
    quantidade_de_linhas = cursor.fetchone()[0]
    return quantidade_de_linhas


def gravar_e_mostrar_resultado(cursor, nome_da_tabela, comando_sql, modelo_da_linha, lista_de_registros):
    """
    Executa o comando de UPSERT para todos os registros e mostra na tela
    quantos registros eram novos e quantos já existiam no banco.

    Parâmetros:
        comando_sql      -> o INSERT ... ON CONFLICT, com "VALUES %s" no lugar dos valores
        modelo_da_linha  -> diz em que ordem pegar os campos de cada dicionário,
                            ex.: "(%(id_partido)s, %(sigla)s, %(nome)s)"
                            "%(sigla)s" significa: "coloque aqui o valor da chave 'sigla'"

    A função execute_values monta um único INSERT com até LINHAS_POR_PACOTE
    linhas de uma vez. Isso é bem mais rápido do que mandar uma linha por vez.

    Como descobrimos quantos são novos? Contamos as linhas ANTES e DEPOIS:
        registros novos            = depois - antes
        registros que já existiam  = total enviado - registros novos
    """
    linhas_antes = contar_linhas_da_tabela(cursor, nome_da_tabela)

    execute_values(
        cursor,
        comando_sql,
        lista_de_registros,
        template=modelo_da_linha,
        page_size=LINHAS_POR_PACOTE,
    )

    linhas_depois = contar_linhas_da_tabela(cursor, nome_da_tabela)
    registros_novos = linhas_depois - linhas_antes
    registros_que_ja_existiam = len(lista_de_registros) - registros_novos

    print(f"  {nome_da_tabela:<17} {len(lista_de_registros):>7} enviados | "
          f"{registros_novos:>7} novos | {registros_que_ja_existiam:>7} já existiam")


# ===========================================================================
# PARTE 2 — PREPARAR O BANCO
# ===========================================================================

def abrir_conexao_com_o_supabase():
    """
    Lê a variável DATABASE_URL do arquivo .env e conecta no Supabase.

    Configurar o banco para que os horários estejam no fuso de Brasília.
    Sem isso, o Supabase (que trabalha em UTC) guardaria os
    horários com 3 horas de diferença.
    """
    endereco_do_banco = os.getenv("DATABASE_URL", "").strip()

    if not endereco_do_banco or endereco_do_banco == "sua_url_aqui":
        print("ERRO: a variável DATABASE_URL não está preenchida no arquivo .env")
        raise SystemExit(1)

    try:
        conexao = psycopg2.connect(endereco_do_banco, connect_timeout=30)
    except psycopg2.OperationalError as erro:
        print("ERRO: não foi possível conectar no Supabase. Confira a DATABASE_URL e a internet.")
        print(f"Detalhe do erro: {erro}")
        raise SystemExit(1)

    with conexao.cursor() as cursor:
        cursor.execute("SET TIME ZONE 'America/Sao_Paulo'")

    print(f"Conectado em: {esconder_senha(endereco_do_banco)}")
    return conexao


def preparar_tabelas(conexao):
    """
    Executa o arquivo sql/01_etapa2_supabase.sql, que cria as tabelas novas
    (dim_tempo, fato_votacoes, fato_despesas) e completa as da Fase 0.

    Os comandos usam "IF NOT EXISTS", então rodar de novo não apaga nada.
    O commit() no final confirma essas mudanças de estrutura antes da carga.
    """
    comandos_sql = ARQUIVO_SQL_ETAPA_2.read_text(encoding="utf-8")
    with conexao.cursor() as cursor:
        cursor.execute(comandos_sql)
    conexao.commit()
    print("Tabelas verificadas/criadas.")


# ===========================================================================
# PARTE 3 — UMA FUNÇÃO PARA CADA TABELA
# Todas seguem o mesmo roteiro:
#   1) ajustar os valores que precisam de conversão (datas e horários)
#   2) escrever o comando de UPSERT e o modelo da linha
#   3) gravar e mostrar o resultado
# ===========================================================================

def salvar_partidos(cursor, lista_de_partidos):
    """
    Grava a tabela dim_partidos. Chave primária: id_partido.
    """
    for partido in lista_de_partidos:
        partido["atualizado_em"] = deixar_data_e_hora_no_formato_do_banco(partido["atualizado_em"])

    # "nome = EXCLUDED.nome" quer dizer: troque o nome antigo pelo nome novo.
    comando_upsert = """
        INSERT INTO dim_partidos (id_partido, sigla, nome, atualizado_em)
        VALUES %s
        ON CONFLICT (id_partido) DO UPDATE SET
            sigla         = EXCLUDED.sigla,
            nome          = EXCLUDED.nome,
            atualizado_em = EXCLUDED.atualizado_em
    """
    modelo_da_linha = "(%(id_partido)s, %(sigla)s, %(nome)s, %(atualizado_em)s)"

    gravar_e_mostrar_resultado(cursor, "dim_partidos", comando_upsert, modelo_da_linha, lista_de_partidos)


def salvar_deputados(cursor, lista_de_deputados):
    """
    Grava a tabela dim_deputados. Chave primária: id_deputado.
    """
    for deputado in lista_de_deputados:
        deputado["atualizado_em"] = deixar_data_e_hora_no_formato_do_banco(deputado["atualizado_em"])

    comando_upsert = """
        INSERT INTO dim_deputados
            (id_deputado, nome, sigla_partido, sigla_uf, url_foto, email, atualizado_em)
        VALUES %s
        ON CONFLICT (id_deputado) DO UPDATE SET
            nome          = EXCLUDED.nome,
            sigla_partido = EXCLUDED.sigla_partido,
            sigla_uf      = EXCLUDED.sigla_uf,
            url_foto      = EXCLUDED.url_foto,
            email         = EXCLUDED.email,
            atualizado_em = EXCLUDED.atualizado_em
    """
    modelo_da_linha = """(
        %(id_deputado)s, %(nome)s, %(sigla_partido)s, %(sigla_uf)s,
        %(url_foto)s, %(email)s, %(atualizado_em)s
    )"""
    gravar_e_mostrar_resultado(cursor, "dim_deputados", comando_upsert, modelo_da_linha, lista_de_deputados)


def salvar_proposicoes(cursor, lista_de_proposicoes, momento_da_carga):
    """
    Grava a tabela fato_proposicoes. Chave primária: id_proposicao.
    """
    for proposicao in lista_de_proposicoes:
        proposicao["data_apresentacao"] = deixar_data_e_hora_no_formato_do_banco(
            proposicao["data_apresentacao"]
        )
        # O Silver não traz atualizado_em para proposições: usamos o horário desta carga
        proposicao["atualizado_em"] = momento_da_carga

    comando_upsert = """
        INSERT INTO fato_proposicoes
            (id_proposicao, sigla_tipo, numero, ano, ementa, data_apresentacao, uri, atualizado_em)
        VALUES %s
        ON CONFLICT (id_proposicao) DO UPDATE SET
            sigla_tipo        = EXCLUDED.sigla_tipo,
            numero            = EXCLUDED.numero,
            ano               = EXCLUDED.ano,
            ementa            = EXCLUDED.ementa,
            data_apresentacao = EXCLUDED.data_apresentacao,
            uri               = EXCLUDED.uri,
            atualizado_em     = EXCLUDED.atualizado_em
    """
    modelo_da_linha = """(
        %(id_proposicao)s, %(sigla_tipo)s, %(numero)s, %(ano)s,
        %(ementa)s, %(data_apresentacao)s, %(uri)s, %(atualizado_em)s
    )"""
    gravar_e_mostrar_resultado(cursor, "fato_proposicoes", comando_upsert, modelo_da_linha, lista_de_proposicoes)


def salvar_votacoes(cursor, lista_de_votacoes):
    """
    Grava a tabela fato_votacoes. Chave primária: id_votacao.

    A coluna aprovacao já vem como verdadeiro/falso (True/False) do Silver,
    e o PostgreSQL tem o tipo BOOLEAN, então não precisa converter.
    """
    for votacao in lista_de_votacoes:
        votacao["data_votacao"] = deixar_so_a_data(votacao["data_votacao"])

    # A Câmara vota hoje projetos apresentados antes da janela de 30 dias da
    # Etapa 1, e esses projetos não estão em fato_proposicoes. Sem este cuidado,
    # a chave estrangeira derruba a carga inteira. A votação é gravada mesmo
    # assim, só que sem o vínculo (id_proposicao = NULL, a coluna aceita nulo).
    # Roda depois de salvar_proposicoes, então já enxerga as proposições novas.
    cursor.execute("SELECT id_proposicao FROM fato_proposicoes")
    proposicoes_no_banco = {linha[0] for linha in cursor.fetchall()}
    sem_proposicao_no_banco = set()
    votacoes_desvinculadas = 0
    for votacao in lista_de_votacoes:
        id_proposicao = votacao.get("id_proposicao")
        if id_proposicao is not None and id_proposicao not in proposicoes_no_banco:
            sem_proposicao_no_banco.add(id_proposicao)
            votacao["id_proposicao"] = None
            votacoes_desvinculadas += 1
    if sem_proposicao_no_banco:
        print(f"  AVISO: {votacoes_desvinculadas} votação(ões) de {len(sem_proposicao_no_banco)} proposição(ões) "
              f"apresentadas antes da janela de extração foram gravadas sem id_proposicao. "
              f"Ex.: {sorted(sem_proposicao_no_banco)[:5]}")

    comando_upsert = """
        INSERT INTO fato_votacoes
            (id_votacao, id_proposicao, data_votacao, descricao, aprovacao)
        VALUES %s
        ON CONFLICT (id_votacao) DO UPDATE SET
            id_proposicao = EXCLUDED.id_proposicao,
            data_votacao  = EXCLUDED.data_votacao,
            descricao     = EXCLUDED.descricao,
            aprovacao     = EXCLUDED.aprovacao
    """
    modelo_da_linha = """(
        %(id_votacao)s, %(id_proposicao)s, %(data_votacao)s, %(descricao)s, %(aprovacao)s
    )"""
    gravar_e_mostrar_resultado(cursor, "fato_votacoes", comando_upsert, modelo_da_linha, lista_de_votacoes)


def salvar_despesas(cursor, lista_de_despesas):
    """
    Grava a tabela fato_despesas. Chave primária: id_despesa.

    O id_despesa não vem da API: ele é um código (hash) que a Etapa 1 calcula
    a partir dos dados do lançamento.
    """
    for despesa in lista_de_despesas:
        despesa["data_documento"] = deixar_so_a_data(despesa["data_documento"])

    comando_upsert = """
        INSERT INTO fato_despesas
            (id_despesa, cod_documento, id_deputado, ano, mes, tipo_despesa,
             valor_documento, valor_glosa, valor_liquido, data_documento,
             nome_fornecedor, cnpj_cpf_fornecedor, url_documento)
        VALUES %s
        ON CONFLICT (id_despesa) DO UPDATE SET
            cod_documento       = EXCLUDED.cod_documento,
            id_deputado         = EXCLUDED.id_deputado,
            ano                 = EXCLUDED.ano,
            mes                 = EXCLUDED.mes,
            tipo_despesa        = EXCLUDED.tipo_despesa,
            valor_documento     = EXCLUDED.valor_documento,
            valor_glosa         = EXCLUDED.valor_glosa,
            valor_liquido       = EXCLUDED.valor_liquido,
            data_documento      = EXCLUDED.data_documento,
            nome_fornecedor     = EXCLUDED.nome_fornecedor,
            cnpj_cpf_fornecedor = EXCLUDED.cnpj_cpf_fornecedor,
            url_documento       = EXCLUDED.url_documento
    """
    modelo_da_linha = """(
        %(id_despesa)s, %(cod_documento)s, %(id_deputado)s, %(ano)s, %(mes)s, %(tipo_despesa)s,
        %(valor_documento)s, %(valor_glosa)s, %(valor_liquido)s, %(data_documento)s,
        %(nome_fornecedor)s, %(cnpj_cpf_fornecedor)s, %(url_documento)s
    )"""
    gravar_e_mostrar_resultado(cursor, "fato_despesas", comando_upsert, modelo_da_linha, lista_de_despesas)


# ===========================================================================
# PARTE 4 — A TABELA DE CALENDÁRIO (dim_tempo)
# Ela não vem da API.
# ===========================================================================

def descobrir_anos_usados(lista_de_votacoes, lista_de_despesas, lista_de_proposicoes):
    """
    Olha todas as datas dos dados e devolve os anos que aparecem nelas.
    Exemplo de retorno: [2025, 2026]

    Essa função é para que votações e despesas apontam para a dim_tempo.
    """
    anos_encontrados = set()   # "set" é uma coleção que não guarda repetidos

    for votacao in lista_de_votacoes:
        if votacao["data_votacao"]:
            anos_encontrados.add(int(votacao["data_votacao"][:4]))

    for despesa in lista_de_despesas:
        if despesa["data_documento"]:
            anos_encontrados.add(int(despesa["data_documento"][:4]))

    for proposicao in lista_de_proposicoes:
        if proposicao["data_apresentacao"]:
            anos_encontrados.add(int(proposicao["data_apresentacao"][:4]))

    return sorted(anos_encontrados)


def montar_calendario(lista_de_anos):
    """
    Cria um registro para CADA dia dos anos informados (de 1º de janeiro a 31 de dezembro).

    Cada registro fica assim:
        {"data_id": "2026-11-26", "ano": 2026, "mes": 11, "dia": 26,
         "trimestre": 4, "dia_semana": "quinta-feira"}
    """
    lista_de_dias = []
    if not lista_de_anos:
        return lista_de_dias

    dia_atual = date(lista_de_anos[0], 1, 1)       # primeiro dia do primeiro ano
    ultimo_dia = date(lista_de_anos[-1], 12, 31)   # último dia do último ano

    while dia_atual <= ultimo_dia:
        trimestre = (dia_atual.month - 1) // 3 + 1   # meses 1-3 -> 1, 4-6 -> 2, 7-9 -> 3, 10-12 -> 4
        lista_de_dias.append({
            "data_id": dia_atual.isoformat(),          # isoformat() gera "AAAA-MM-DD"
            "ano": dia_atual.year,
            "mes": dia_atual.month,
            "dia": dia_atual.day,
            "trimestre": trimestre,
            "dia_semana": NOMES_DOS_DIAS_DA_SEMANA[dia_atual.weekday()],
        })
        dia_atual = dia_atual + timedelta(days=1)    # avança para o dia seguinte

    return lista_de_dias


def salvar_calendario(cursor, lista_de_dias):
    """
    Grava a tabela dim_tempo. Chave primária: data_id.
    """
    comando_upsert = """
        INSERT INTO dim_tempo (data_id, ano, mes, dia, trimestre, dia_semana)
        VALUES %s
        ON CONFLICT (data_id) DO NOTHING
    """
    modelo_da_linha = "(%(data_id)s, %(ano)s, %(mes)s, %(dia)s, %(trimestre)s, %(dia_semana)s)"
    gravar_e_mostrar_resultado(cursor, "dim_tempo", comando_upsert, modelo_da_linha, lista_de_dias)


# ===========================================================================
# PARTE 5 — junta todas as partes, na ordem certa
# ===========================================================================

def main():
    momento_do_inicio = datetime.now()
    momento_da_carga = momento_do_inicio.strftime("%Y-%m-%d %H:%M:%S")
    print("=" * 70)
    print("Bússola Pública — Etapa 2: carga no Supabase")
    print("=" * 70)

    # Passo 1: ler os arquivos gerados pela Etapa 1
    print("\n[1/3] Lendo os arquivos da camada Silver...")
    partidos = ler_arquivo_silver("dim_partidos")
    deputados = ler_arquivo_silver("dim_deputados")
    proposicoes = ler_arquivo_silver("fato_proposicoes")
    votacoes = ler_arquivo_silver("fato_votacoes")
    despesas = ler_arquivo_silver("fato_despesas")

    # Passo 2: conectar no Supabase e garantir que as tabelas existem
    print("\n[2/3] Preparando o banco de dados...")
    conexao = abrir_conexao_com_o_supabase()
    preparar_tabelas(conexao)

    # Passo 3: gravar tudo dentro de UMA transação
    print("\n[3/3] Gravando os dados (UPSERT)... isso pode levar alguns minutos.")
    try:
        
        with conexao.cursor() as cursor:
            # A ORDEM IMPORTA por causa das chaves estrangeiras:
            #   - o calendário vem antes das votações e despesas (elas apontam para ele);
            #   - os deputados vêm antes das despesas (cada despesa aponta para um deputado).
            anos_usados = descobrir_anos_usados(votacoes, despesas, proposicoes)
            calendario = montar_calendario(anos_usados)
            salvar_calendario(cursor, calendario)

            salvar_partidos(cursor, partidos)
            salvar_deputados(cursor, deputados)
            salvar_proposicoes(cursor, proposicoes, momento_da_carga)
            salvar_votacoes(cursor, votacoes)
            salvar_despesas(cursor, despesas)

        conexao.commit()

    except Exception as erro:
        # rollback = "desfazer": volta o banco para como estava antes desta carga
        conexao.rollback()
        print("\nERRO durante a carga. Nada foi gravado (todas as alterações foram desfeitas).")
        print(f"Detalhe do erro: {erro}")
        raise

    finally:
        conexao.close()

    segundos_gastos = (datetime.now() - momento_do_inicio).total_seconds()
    print(f"\nCarga concluída com sucesso em {segundos_gastos:.1f} segundos.")


if __name__ == "__main__":
    main()
