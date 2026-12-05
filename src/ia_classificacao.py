"""
Bússola Pública — Etapa 3: camada de IA (classificação temática + resumo executivo)

O que este script faz:
  1) Busca no Supabase as proposições que AINDA NÃO têm tema (tema_ia IS NULL).
  2) Gera um embedding (vetor de números) da ementa de cada uma com o
     text-embedding-3-small da OpenAI.
  3) Compara esse vetor com o vetor de cada tema (similaridade de cosseno).
     O tema mais parecido vira a classificação.
  4) Grava tema_ia, similaridade_tema e is_tema_critico no banco.
  5) Para as proposições de TEMA CRÍTICO que ainda não têm resumo, pede ao
     gpt-4o-mini um resumo executivo de 3 linhas e grava em resumo_executivo.
  6) Mostra quantos itens foram processados, tokens gastos e custo estimado.

Como rodar (a partir da raiz do projeto):
  python src/ia_classificacao.py --amostra-teste           # mede 10 e projeta o custo, NÃO grava nada
  python src/ia_classificacao.py --limite 10 --simulacao   # testa com 10, NÃO grava nada
  python src/ia_classificacao.py --limite 10               # classifica 10 e grava
  python src/ia_classificacao.py                           # processa tudo o que falta

Idempotência (FinOps): só entram proposições sem tema e só são resumidas as
que ainda não têm resumo. Rodar de novo não gasta de novo.
"""

import argparse                                   # ler as opções da linha de comando (--limite etc.)
import os                                         # ler variáveis de ambiente (OPENAI_API_KEY)
from datetime import datetime                     # medir o tempo de execução

import numpy as np                                # contas com vetores (similaridade de cosseno)
from openai import OpenAI                         # cliente oficial da OpenAI
from psycopg2.extras import execute_values        # enviar muitas linhas de uma só vez

# Reaproveitamos a conexão da Etapa 2 (mesmo .env, mesmo fuso horário).
# Importar carga_supabase também executa o load_dotenv() de lá.
from carga_supabase import abrir_conexao_com_o_supabase


# ---------------------------------------------------------------------------
# CONFIGURAÇÃO
# ---------------------------------------------------------------------------
MODELO_EMBEDDING = "text-embedding-3-small"
MODELO_RESUMO = "gpt-4o-mini"

# Preço em dólares por 1 milhão de tokens. Conferir em https://openai.com/api/pricing
PRECO_EMBEDDING_POR_MILHAO = 0.02
PRECO_RESUMO_ENTRADA_POR_MILHAO = 0.15
PRECO_RESUMO_SAIDA_POR_MILHAO = 0.60

# Quantas ementas mandamos para a OpenAI em cada chamada de embedding.
EMENTAS_POR_LOTE = 100

# Lista de temas. A "descricao" é o que vira embedding: quanto mais palavras
# típicas do tema, melhor a comparação com as ementas.
# "critico": True -> a proposição recebe resumo do gpt-4o-mini e vira alerta no Telegram.
TEMAS = [
    {
        "nome": "Tributário e Fiscal",
        "critico": True,
        "descricao": "Impostos, tributos e contribuições: imposto de renda, ICMS, IPI, ISS, "
                     "PIS/Cofins, IBS, CBS, reforma tributária, isenção, alíquota, benefício "
                     "fiscal, Simples Nacional, dívida pública, renegociação de dívidas dos "
                     "Estados, responsabilidade fiscal, arrecadação e orçamento federal.",
    },
    {
        "nome": "Tecnologia e Inteligência Artificial",
        "critico": True,
        "descricao": "Inteligência artificial, algoritmos, plataformas digitais, redes sociais, "
                     "internet, proteção de dados pessoais (LGPD), cibersegurança, crimes "
                     "cibernéticos, telecomunicações, 5G, inovação, startups, governo digital, "
                     "criptoativos e transformação digital.",
    },
    {
        "nome": "Saúde Pública",
        "critico": True,
        "descricao": "Sistema Único de Saúde (SUS), hospitais, médicos, enfermagem, "
                     "medicamentos, vacinas, Anvisa, planos de saúde, doenças, tratamento, "
                     "saúde mental, atenção básica, vigilância sanitária e epidemias.",
    },
    {
        "nome": "Trabalho e Previdência",
        "critico": False,
        "descricao": "Direito do trabalho, CLT, emprego, salário mínimo, jornada de trabalho, "
                     "sindicatos, FGTS, seguro-desemprego, aposentadoria, INSS, previdência "
                     "social e benefícios previdenciários.",
    },
    {
        "nome": "Economia, Finanças e Consumidor",
        "critico": False,
        "descricao": "Sistema financeiro, bancos, crédito, juros, Banco Central, mercado de "
                     "capitais, empresas, comércio, indústria, defesa do consumidor, Código de "
                     "Defesa do Consumidor, concorrência e regulação econômica.",
    },
    {
        "nome": "Educação",
        "critico": False,
        "descricao": "Escolas, ensino básico, ensino superior, universidades, professores, "
                     "alunos, currículo escolar, MEC, Fundeb, merenda escolar, alfabetização "
                     "e educação profissional.",
    },
    {
        "nome": "Meio Ambiente e Energia",
        "critico": False,
        "descricao": "Meio ambiente, desmatamento, queimadas, incêndios florestais, mudanças "
                     "climáticas, recursos hídricos, saneamento, resíduos sólidos, mineração, "
                     "petróleo, gás, energia elétrica, energia renovável e licenciamento ambiental.",
    },
    {
        "nome": "Agropecuária",
        "critico": False,
        "descricao": "Agricultura, pecuária, agronegócio, produtor rural, agricultura familiar, "
                     "Pronaf, crédito rural, defensivos agrícolas, terras e reforma agrária.",
    },
    {
        "nome": "Segurança Pública e Justiça",
        "critico": False,
        "descricao": "Segurança pública, polícia, crimes, Código Penal, processo penal, penas, "
                     "sistema prisional, armas, violência, tráfico de drogas, Poder Judiciário "
                     "e Ministério Público.",
    },
    {
        "nome": "Direitos Sociais e Assistência",
        "critico": False,
        "descricao": "Direitos humanos, mulheres, violência contra a mulher, crianças e "
                     "adolescentes, idosos, pessoas com deficiência, igualdade racial, "
                     "assistência social, Bolsa Família, BPC, habitação e combate à fome.",
    },
    {
        "nome": "Transporte, Cidades e Infraestrutura",
        "critico": False,
        "descricao": "Trânsito, Código de Trânsito Brasileiro, rodovias, transporte público, "
                     "aviação, portos, ferrovias, mobilidade urbana, obras públicas, Estatuto "
                     "da Cidade e infraestrutura urbana.",
    },
    {
        "nome": "Comunicação e Radiodifusão",
        "critico": False,
        "descricao": "Outorga, concessão, permissão e renovação de serviço de radiodifusão, "
                     "rádio comunitária, rádio FM, onda média, televisão, emissoras, "
                     "classificação indicativa e imprensa.",
    },
    {
        "nome": "Cultura, Esporte e Homenagens",
        "critico": False,
        "descricao": "Cultura, patrimônio cultural, manifestação da cultura nacional, festas "
                     "populares, turismo, esporte, datas comemorativas, dia nacional, "
                     "homenagens, denominação de rodovias, prêmios e títulos honoríficos.",
    },
    {
        "nome": "Administração Pública e Política",
        "critico": False,
        "descricao": "Servidores públicos, órgãos do governo, ministérios, eleições, partidos "
                     "políticos, transparência, controle e fiscalização do Poder Executivo, "
                     "requerimento de informações a Ministro de Estado e relações exteriores.",
    },
    {
        "nome": "Tramitação e Procedimentos Internos",
        "critico": False,
        "descricao": "Atos de tramitação da Câmara: requerimento de retirada de pauta, "
                     "adiamento da votação, inversão de pauta, votação nominal, destaque para "
                     "votação em separado, parecer do relator pela aprovação, parecer de "
                     "comissão, redação final, ata de sessão, apensação e arquivamento.",
    },
]

# Prompt do resumo executivo (é o mesmo documentado no README).
PROMPT_DO_SISTEMA = (
    "Você é um analista legislativo sênior. Resuma a proposição legislativa abaixo em "
    "exatamente 3 linhas curtas, em linguagem clara e objetiva para um tomador de decisão "
    "executivo, destacando o objetivo principal e o possível impacto prático. "
    "Escreva cada linha separada por uma quebra de linha. Use apenas as informações "
    "fornecidas; não invente números, datas ou efeitos que não estejam no texto."
)


# ===========================================================================
# PARTE 1 — CONTADOR DE CUSTO (FinOps)
# ===========================================================================

class ContadorDeCusto:
    """Vai somando os tokens gastos para mostrar o custo no final."""

    def __init__(self):
        self.tokens_embedding = 0
        self.tokens_embedding_temas = 0   # parte fixa (15 temas), fora da média por proposição
        self.tokens_resumo_entrada = 0
        self.tokens_resumo_saida = 0
        self.chamadas_resumo = 0

    def custo_em_dolares(self):
        return (
            self.tokens_embedding * PRECO_EMBEDDING_POR_MILHAO
            + self.tokens_resumo_entrada * PRECO_RESUMO_ENTRADA_POR_MILHAO
            + self.tokens_resumo_saida * PRECO_RESUMO_SAIDA_POR_MILHAO
        ) / 1_000_000

    def mostrar(self):
        print(f"  Tokens de embedding:          {self.tokens_embedding:>10,}")
        print(f"  Tokens de resumo (entrada):   {self.tokens_resumo_entrada:>10,}")
        print(f"  Tokens de resumo (saída):     {self.tokens_resumo_saida:>10,}")
        print(f"  Resumos gerados:              {self.chamadas_resumo:>10,}")
        print(f"  Custo estimado:               US$ {self.custo_em_dolares():.6f}")

    def projetar(self, classificadas, resumidas, alvos):
        """
        Teste antes de escalar: usa a média de tokens medida nesta execução
        para projetar o custo de rodar `alvos` proposições (ex.: 1.000).
        """
        if not classificadas:
            return
        tokens_por_ementa = (self.tokens_embedding - self.tokens_embedding_temas) / classificadas
        custo_embedding_por_item = tokens_por_ementa * PRECO_EMBEDDING_POR_MILHAO / 1_000_000
        taxa_critica = resumidas / classificadas
        custo_por_resumo = 0.0
        print(f"  Proposições medidas:          {classificadas:>10,}")
        print(f"  Tokens de embedding/ementa:   {tokens_por_ementa:>13,.1f}")
        if resumidas:
            entrada = self.tokens_resumo_entrada / resumidas
            saida = self.tokens_resumo_saida / resumidas
            custo_por_resumo = (entrada * PRECO_RESUMO_ENTRADA_POR_MILHAO
                                + saida * PRECO_RESUMO_SAIDA_POR_MILHAO) / 1_000_000
            print(f"  Tokens por resumo:            {entrada:>8,.1f} entrada + {saida:,.1f} saída")
        print(f"  Taxa de temas críticos:       {taxa_critica:>12.1%}  (só essas chamam o gpt-4o-mini)")
        for rotulo, quantidade in alvos:
            embedding = quantidade * custo_embedding_por_item
            resumo = quantidade * taxa_critica * custo_por_resumo
            print(f"  Projeção para {rotulo:<16} US$ {embedding + resumo:.6f}"
                  f"  (embedding US$ {embedding:.6f} + resumos US$ {resumo:.6f})")


# ===========================================================================
# PARTE 2 — FUNÇÕES DE IA
# ===========================================================================

def abrir_cliente_openai():
    """Lê a OPENAI_API_KEY do .env e cria o cliente da OpenAI."""
    chave = os.getenv("OPENAI_API_KEY", "").strip()
    if not chave or chave == "sua_chave_openai_aqui":
        print("ERRO: a variável OPENAI_API_KEY não está preenchida no arquivo .env")
        raise SystemExit(1)
    return OpenAI(api_key=chave)


def gerar_embeddings(cliente, lista_de_textos, contador):
    """
    Manda os textos para a OpenAI e devolve uma matriz numpy:
    uma linha por texto, 1536 colunas (o tamanho do vetor do text-embedding-3-small).
    """
    vetores = []
    for inicio in range(0, len(lista_de_textos), EMENTAS_POR_LOTE):
        lote = lista_de_textos[inicio:inicio + EMENTAS_POR_LOTE]
        resposta = cliente.embeddings.create(model=MODELO_EMBEDDING, input=lote)
        contador.tokens_embedding += resposta.usage.total_tokens
        vetores.extend(item.embedding for item in resposta.data)
    return np.array(vetores)


def normalizar(matriz):
    """
    Deixa cada vetor com tamanho 1. Depois disso, a similaridade de cosseno
    entre dois vetores é só a multiplicação deles (produto escalar).
    """
    return matriz / np.linalg.norm(matriz, axis=1, keepdims=True)


def classificar(vetores_das_ementas, vetores_dos_temas):
    """
    Compara cada ementa com cada tema e devolve, para cada ementa,
    (posição do tema mais parecido, similaridade).
    """
    similaridades = normalizar(vetores_das_ementas) @ normalizar(vetores_dos_temas).T
    melhor_tema = similaridades.argmax(axis=1)                 # coluna com o maior valor
    melhor_nota = similaridades.max(axis=1)                    # o maior valor em si
    return melhor_tema, melhor_nota


def gerar_resumo(cliente, proposicao, contador):
    """Pede ao gpt-4o-mini o resumo executivo de 3 linhas de UMA proposição."""
    texto = (
        f"Tipo: {proposicao['sigla_tipo']} {proposicao['numero']}/{proposicao['ano']}\n"
        f"Ementa: {proposicao['ementa']}"
    )
    resposta = cliente.chat.completions.create(
        model=MODELO_RESUMO,
        messages=[
            {"role": "system", "content": PROMPT_DO_SISTEMA},
            {"role": "user", "content": texto},
        ],
        temperature=0.2,     # baixo = respostas mais estáveis e menos "criativas"
        max_tokens=150,      # teto de saída: 3 linhas curtas cabem com folga
    )
    contador.tokens_resumo_entrada += resposta.usage.prompt_tokens
    contador.tokens_resumo_saida += resposta.usage.completion_tokens
    contador.chamadas_resumo += 1
    # Tira linhas em branco e espaços sobrando que o modelo às vezes coloca.
    linhas = [linha.strip() for linha in resposta.choices[0].message.content.splitlines()]
    return "\n".join(linha for linha in linhas if linha)


# ===========================================================================
# PARTE 3 — LER E GRAVAR NO BANCO
# ===========================================================================

def buscar_proposicoes_sem_tema(cursor, limite):
    """Proposições com ementa e ainda sem tema. As mais recentes primeiro."""
    cursor.execute(
        """
        SELECT id_proposicao, sigla_tipo, numero, ano, ementa
        FROM fato_proposicoes
        WHERE tema_ia IS NULL
          AND ementa IS NOT NULL
          AND TRIM(ementa) <> ''
        ORDER BY data_apresentacao DESC NULLS LAST, id_proposicao
        LIMIT %s
        """,
        (limite,),   # LIMIT NULL no PostgreSQL = sem limite
    )
    colunas = [c.name for c in cursor.description]
    return [dict(zip(colunas, linha)) for linha in cursor.fetchall()]


def buscar_amostra_teste(cursor, limite):
    """
    Amostra fixa de proposições com ementa, JÁ classificadas ou não, para o
    teste de custo (--amostra-teste). A ordem por md5 do id é "aleatória" mas
    sempre a mesma: rodar de novo mede as mesmas proposições.
    """
    cursor.execute(
        """
        SELECT id_proposicao, sigla_tipo, numero, ano, ementa
        FROM fato_proposicoes
        WHERE ementa IS NOT NULL
          AND TRIM(ementa) <> ''
        ORDER BY md5(id_proposicao::text)
        LIMIT %s
        """,
        (limite,),
    )
    colunas = [c.name for c in cursor.description]
    return [dict(zip(colunas, linha)) for linha in cursor.fetchall()]


def contar_proposicoes_com_ementa(cursor):
    cursor.execute("SELECT COUNT(*) FROM fato_proposicoes WHERE ementa IS NOT NULL AND TRIM(ementa) <> ''")
    return cursor.fetchone()[0]


def buscar_criticas_sem_resumo(cursor, limite):
    """Proposições de tema crítico que ainda não têm resumo executivo."""
    cursor.execute(
        """
        SELECT id_proposicao, sigla_tipo, numero, ano, ementa, tema_ia
        FROM fato_proposicoes
        WHERE is_tema_critico = TRUE
          AND resumo_executivo IS NULL
          AND ementa IS NOT NULL
          AND TRIM(ementa) <> ''
        ORDER BY data_apresentacao DESC NULLS LAST, id_proposicao
        LIMIT %s
        """,
        (limite,),
    )
    colunas = [c.name for c in cursor.description]
    return [dict(zip(colunas, linha)) for linha in cursor.fetchall()]


def gravar_classificacoes(cursor, lista_de_proposicoes):
    """
    Atualiza tema_ia, similaridade_tema e is_tema_critico de várias linhas
    com um único UPDATE ... FROM (VALUES ...).
    """
    execute_values(
        cursor,
        """
        UPDATE fato_proposicoes AS p SET
            tema_ia           = v.tema_ia,
            similaridade_tema = v.similaridade_tema,
            is_tema_critico   = v.is_tema_critico
        FROM (VALUES %s) AS v (id_proposicao, tema_ia, similaridade_tema, is_tema_critico)
        WHERE p.id_proposicao = v.id_proposicao
          AND p.tema_ia IS NULL
        """,
        [
            (p["id_proposicao"], p["tema_ia"], p["similaridade_tema"], p["is_tema_critico"])
            for p in lista_de_proposicoes
        ],
        template="(%s::bigint, %s, %s::numeric, %s::boolean)",
    )


def gravar_resumo(cursor, id_proposicao, resumo):
    cursor.execute(
        """
        UPDATE fato_proposicoes SET resumo_executivo = %s
        WHERE id_proposicao = %s AND resumo_executivo IS NULL
        """,
        (resumo, id_proposicao),
    )


# ===========================================================================
# PARTE 4 — AS DUAS FASES
# ===========================================================================

def fase_classificacao(conexao, cliente, contador, limite, simulacao, amostra_teste=False):
    """Classifica as proposições sem tema. Devolve a lista classificada."""
    with conexao.cursor() as cursor:
        if amostra_teste:
            proposicoes = buscar_amostra_teste(cursor, limite)
            print(f"  Amostra de teste (já classificadas ou não): {len(proposicoes)}")
        else:
            proposicoes = buscar_proposicoes_sem_tema(cursor, limite)
            print(f"  Proposições sem tema encontradas: {len(proposicoes)}")
    if not proposicoes:
        return []

    # Os 15 temas custam poucos tokens; geramos de novo a cada execução.
    antes = contador.tokens_embedding
    vetores_dos_temas = gerar_embeddings(cliente, [t["descricao"] for t in TEMAS], contador)
    contador.tokens_embedding_temas += contador.tokens_embedding - antes

    # Processamos em lotes e gravamos (commit) a cada lote: se cair no meio,
    # o que já foi feito fica salvo e não é pago de novo.
    for inicio in range(0, len(proposicoes), EMENTAS_POR_LOTE):
        lote = proposicoes[inicio:inicio + EMENTAS_POR_LOTE]
        vetores_das_ementas = gerar_embeddings(cliente, [p["ementa"] for p in lote], contador)
        melhor_tema, melhor_nota = classificar(vetores_das_ementas, vetores_dos_temas)

        for proposicao, indice_tema, nota in zip(lote, melhor_tema, melhor_nota):
            tema = TEMAS[indice_tema]
            proposicao["tema_ia"] = tema["nome"]
            proposicao["similaridade_tema"] = round(float(nota), 5)
            proposicao["is_tema_critico"] = tema["critico"]

        if not simulacao:
            with conexao.cursor() as cursor:
                gravar_classificacoes(cursor, lote)
            conexao.commit()

        print(f"  Classificadas {min(inicio + EMENTAS_POR_LOTE, len(proposicoes))}"
              f" de {len(proposicoes)}")

    return proposicoes


def fase_resumo(conexao, cliente, contador, limite, simulacao, classificadas_agora):
    """Gera resumo só para as proposições de tema crítico que ainda não têm."""
    if simulacao:
        # Nada foi gravado, então usamos o que acabou de ser classificado em memória.
        criticas = [p for p in classificadas_agora if p["is_tema_critico"]]
    else:
        with conexao.cursor() as cursor:
            criticas = buscar_criticas_sem_resumo(cursor, limite)
    print(f"  Proposições críticas sem resumo: {len(criticas)}")

    for numero, proposicao in enumerate(criticas, start=1):
        resumo = gerar_resumo(cliente, proposicao, contador)
        proposicao["resumo_executivo"] = resumo
        if not simulacao:
            with conexao.cursor() as cursor:
                gravar_resumo(cursor, proposicao["id_proposicao"], resumo)
            conexao.commit()
        if numero % 25 == 0:
            print(f"  Resumos gerados: {numero} de {len(criticas)}")

    return criticas


def mostrar_amostra(classificadas, resumidas):
    """Mostra na tela o resultado, para conferir se a IA está acertando."""
    print("\nAmostra da classificação:")
    for p in classificadas[:20]:
        marca = "CRÍTICO" if p["is_tema_critico"] else "       "
        print(f"  {marca} {p['similaridade_tema']:.3f}  {p['tema_ia']:<38} "
              f"[{p['sigla_tipo']}] {p['ementa'][:90]}")

    if resumidas:
        print("\nAmostra de resumos:")
        for p in resumidas[:5]:
            print(f"\n  [{p['sigla_tipo']} {p['numero']}/{p['ano']}] {p.get('tema_ia', '')}")
            for linha in p["resumo_executivo"].splitlines():
                print(f"    {linha}")


# ===========================================================================
# PARTE 5 — PROGRAMA PRINCIPAL
# ===========================================================================

def ler_opcoes():
    parser = argparse.ArgumentParser(description="Etapa 3 — classificação e resumo com IA")
    parser.add_argument("--limite", type=int, default=None,
                        help="quantas proposições processar (padrão: todas as pendentes)")
    parser.add_argument("--simulacao", action="store_true",
                        help="chama a IA mas NÃO grava nada no banco")
    parser.add_argument("--sem-resumo", action="store_true",
                        help="só classifica, não chama o gpt-4o-mini")
    parser.add_argument("--amostra-teste", action="store_true",
                        help="teste de custo: mede N proposições (padrão 10) já classificadas "
                             "ou não, SEM gravar, e projeta o custo para 1.000 e para a base")
    opcoes = parser.parse_args()
    if opcoes.amostra_teste:
        opcoes.simulacao = True             # o teste nunca grava nada
        if opcoes.limite is None:
            opcoes.limite = 10
    return opcoes


def main():
    opcoes = ler_opcoes()
    momento_do_inicio = datetime.now()

    print("=" * 70)
    print("Bússola Pública — Etapa 3: classificação temática e resumo com IA")
    if opcoes.simulacao:
        print("MODO SIMULAÇÃO: nada será gravado no banco.")
    print("=" * 70)

    contador = ContadorDeCusto()
    cliente = abrir_cliente_openai()
    conexao = abrir_conexao_com_o_supabase()

    try:
        print("\n[1/2] Classificando por embeddings...")
        classificadas = fase_classificacao(
            conexao, cliente, contador, opcoes.limite, opcoes.simulacao, opcoes.amostra_teste
        )
        total_da_base = 0
        if opcoes.simulacao:
            with conexao.cursor() as cursor:
                total_da_base = contar_proposicoes_com_ementa(cursor)

        resumidas = []
        if opcoes.sem_resumo:
            print("\n[2/2] Resumos pulados (--sem-resumo).")
        else:
            print("\n[2/2] Gerando resumos dos temas críticos...")
            resumidas = fase_resumo(
                conexao, cliente, contador, opcoes.limite, opcoes.simulacao, classificadas
            )
    except Exception:
        conexao.rollback()
        print("\nERRO durante a execução. O lote em andamento foi desfeito;")
        print("os lotes anteriores já estavam salvos e não serão reprocessados.")
        raise
    finally:
        conexao.close()
        print("\nConsumo desta execução:")
        contador.mostrar()

    if opcoes.simulacao and classificadas:
        print("\nProjeção de custo (média medida nesta execução):")
        contador.projetar(len(classificadas), len(resumidas),
                          [("1.000 proposições", 1000),
                           (f"a base ({total_da_base:,})", total_da_base)])

    mostrar_amostra(classificadas, resumidas)

    segundos_gastos = (datetime.now() - momento_do_inicio).total_seconds()
    print(f"\nConcluído em {segundos_gastos:.1f} segundos.")


if __name__ == "__main__":
    main()
