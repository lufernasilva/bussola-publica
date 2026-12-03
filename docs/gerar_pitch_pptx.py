"""
Bússola Pública — gera docs/Bussola_Publica_Pitch.pptx (pitch executivo de 6 slides).

Conteúdo e números: docs/apresentacao_pitch_6_slides.md e README.md (seção "Métricas & FinOps").
Nenhuma credencial é usada ou exibida.

Como rodar (a partir da raiz do projeto):
    pip install python-pptx
    python docs/gerar_pitch_pptx.py
"""

from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

PASTA_DOCS = Path(__file__).resolve().parent
ARQUIVO_SAIDA = PASTA_DOCS / "Bussola_Publica_Pitch.pptx"
PRINT_N8N = PASTA_DOCS / "n8n_execucao_sucesso.jpg"
PRINT_SUPABASE_CONTAGENS = PASTA_DOCS / "supabase_contagens.png"      # consulta de volumes (01/12)
PRINT_SUPABASE_AMOSTRA = PASTA_DOCS / "supabase_amostra_resumos.png"  # últimas proposições com resumo

# ---------------------------------------------------------------------------
# Paleta
# ---------------------------------------------------------------------------
AZUL_ESCURO = RGBColor(0x0F, 0x23, 0x3D)
AZUL = RGBColor(0x1F, 0x5F, 0x99)
AZUL_CLARO = RGBColor(0xE8, 0xF0, 0xF8)
TURQUESA = RGBColor(0x14, 0x9E, 0x8E)
AMBAR = RGBColor(0xE8, 0x9B, 0x16)
VERMELHO = RGBColor(0xC0, 0x4B, 0x3E)
CINZA = RGBColor(0x8A, 0x94, 0xA3)
CINZA_CLARO = RGBColor(0xF3, 0xF5, 0xF8)
TEXTO = RGBColor(0x22, 0x2B, 0x36)
BRANCO = RGBColor(0xFF, 0xFF, 0xFF)

# ---------------------------------------------------------------------------
# Dados reais (README.md)
# ---------------------------------------------------------------------------
TEMAS = [  # (tema, proposições, tipo)  tipo: ruido | critico | normal
    ("Tramitação e Procedimentos Internos", 4203, "ruido"),
    ("Comunicação e Radiodifusão", 701, "normal"),
    ("Tributário e Fiscal", 474, "critico"),
    ("Segurança Pública e Justiça", 292, "normal"),
    ("Direitos Sociais e Assistência", 280, "normal"),
    ("Administração Pública e Política", 166, "normal"),
    ("Transporte, Cidades e Infraestrutura", 162, "normal"),
    ("Cultura, Esporte e Homenagens", 159, "normal"),
    ("Saúde Pública", 136, "critico"),
    ("Agropecuária", 125, "normal"),
    ("Meio Ambiente e Energia", 94, "normal"),
    ("Educação", 84, "normal"),
    ("Economia, Finanças e Consumidor", 72, "normal"),
    ("Tecnologia e Inteligência Artificial", 70, "critico"),
    ("Trabalho e Previdência", 50, "normal"),
]
CUSTO_REAL = 0.051
META_CUSTO = 0.50

ALERTA_TELEGRAM = (
    "🚨 Bússola Pública — Tecnologia e Inteligência Artificial\n"
    "PL 5988/2026 · apresentada em 26/11/2026\n\n"
    "O PL 5988/2026 propõe a alteração do Marco Civil da Internet para garantir aos "
    "usuários o direito de escolher os algoritmos das redes sociais e plataformas digitais.\n"
    "O objetivo é aumentar a transparência e o controle dos usuários sobre o conteúdo que recebem.\n"
    "Essa mudança pode impactar a forma como as plataformas operam, promovendo uma "
    "experiência mais personalizada e consciente para os usuários.\n\n"
    "🔗 camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao=2660090"
)

NOTAS = [
    "Boa noite. Somos o squad do Bússola Pública, projeto da Pós em Engenharia de Dados, IA "
    "Generativa e Automação. Eu sou o Luiz Fernando, e trabalhei com o João Marcelo, o Robson, a "
    "Rayanne, o Leonardo e a Camila. Em uma frase: transformamos o volume bruto da Câmara dos "
    "Deputados em alertas executivos que chegam no Telegram às seis da manhã. Três números resumem "
    "o resultado: mais de 175 mil registros carregados em 30 dias de dados, 7.068 proposições "
    "classificadas por inteligência artificial e um custo total de IA de cinco centavos de dólar, "
    "cerca de 11% do orçamento que nos demos. Vou mostrar como chegamos lá.",

    "Começando pelo problema. A API de Dados Abertos da Câmara publica um volume enorme: só no nosso "
    "recorte de 30 dias foram mais de 7 mil proposições. Quando exploramos os dados, descobrimos que "
    "cerca de 59% delas são tramitação interna, como pareceres e pedidos de adiamento. É ruído. O que "
    "importa para um tomador de decisão, por exemplo uma mudança tributária ou uma regra nova para "
    "plataformas digitais, fica escondido no meio disso. E havia dois riscos se resolvêssemos de forma "
    "ingênua: mandar tudo para um modelo de linguagem fica caro, e alertar tudo vira spam que ninguém "
    "lê. Nossa solução precisava atacar os dois.",

    "A arquitetura tem três blocos. Primeiro, coleta e carga: um ETL em Python pagina a API da Câmara "
    "e carrega um Star Schema no Supabase com UPSERT, ou seja, rodar de novo atualiza sem duplicar e "
    "sem apagar o trabalho da IA. Segundo, a camada de IA híbrida, que é o coração do FinOps: todas as "
    "ementas viram embeddings e são comparadas com 15 temas por similaridade de cosseno, o que é barato "
    "e determinístico. O modelo de linguagem, o gpt-4o-mini, só é chamado para os três temas críticos e "
    "gera um resumo de três linhas. Terceiro, o n8n busca esses resumos, filtra apenas projetos de "
    "verdade, como PL, PEC e medida provisória, envia no Telegram e marca a proposição como notificada "
    "para nunca repetir.",

    "Agora os resultados reais. Em 30 dias carregamos mais de 7 mil proposições, quase 1.900 votações "
    "e 166 mil registros de despesas. A IA classificou 7.068 proposições, todas as que têm ementa. "
    "Dessas, 680 caíram em temas críticos e receberam resumo, e 93 são projetos que viram alerta. "
    "Repare no funil: o modelo caro foi usado em menos de 10% dos itens. Por isso a execução completa "
    "custou cinco centavos de dólar, contra uma meta de cinquenta. E o sistema não parou: nesta "
    "consulta ao vivo no Supabase, de 1º de dezembro, a base já tem 7.600 proposições e 40 alertas "
    "enviados, porque o pipeline roda todo dia. Abaixo, o workflow do n8n executado com sucesso e o "
    "alerta real sobre o PL 5988, que trata de algoritmos de redes sociais.",

    "Sobre governança. Trabalhamos com Git-flow: ninguém commita direto na main, tudo passa por pull "
    "request revisado. Cada camada do pipeline é idempotente, então podemos rodar quantas vezes "
    "quisermos sem duplicar dado, sem pagar a IA duas vezes e sem repetir alerta. Credenciais ficam "
    "fora do repositório, e o acesso para avaliação é feito por um usuário somente leitura, o "
    "bussola_reader. Também queremos ser transparentes sobre o que não está perfeito: em uma amostra "
    "manual, cerca de três em cada quatro temas estavam corretos; substitutivos chegam da API sem "
    "número, como o SBT 2/0 que aparece neste print do banco; dois campos ainda não estão nos scripts "
    "SQL; e a versão local do n8n depende de um computador ligado. O mesmo print mostra a "
    "idempotência funcionando: o que já foi enviado fica marcado como notificado.",

    "Para fechar, os próximos passos. Primeiro, precisão: vamos enriquecer as descrições dos temas e "
    "criar um limiar mínimo de similaridade, para que só itens com alta confiança virem críticos. "
    "Segundo, operação contínua: o pipeline no GitHub Actions e o workflow para o n8n Cloud já estão "
    "versionados no repositório; o próximo passo é adotá-los como padrão e eliminar a dependência de "
    "uma máquina local. Terceiro, produto: um resumo semanal por e-mail com as cinco proposições mais "
    "relevantes e alertas personalizados, em que cada cliente escolhe os temas que acompanha. A base de "
    "dados, a IA e a automação já estão prontas para isso. Obrigado, e ficamos à disposição para "
    "perguntas.",
]


# ===========================================================================
# Funções de desenho
# ===========================================================================

def texto(slide, x, y, w, h, conteudo, tamanho=16, cor=TEXTO, negrito=False,
          alinhar=PP_ALIGN.LEFT, vertical=MSO_ANCHOR.TOP, fonte="Calibri"):
    """Caixa de texto. `conteudo` pode ser str ou lista de (str, dict de estilo)."""
    caixa = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = caixa.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = vertical
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    linhas = conteudo if isinstance(conteudo, list) else [(conteudo, {})]
    for i, (linha, estilo) in enumerate(linhas):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = estilo.get("alinhar", alinhar)
        p.space_after = Pt(estilo.get("espaco", 4))
        run = p.add_run()
        run.text = linha
        run.font.name = fonte
        run.font.size = Pt(estilo.get("tamanho", tamanho))
        run.font.bold = estilo.get("negrito", negrito)
        run.font.color.rgb = estilo.get("cor", cor)
    return caixa


def caixa(slide, x, y, w, h, preenchimento, borda=None, forma=MSO_SHAPE.ROUNDED_RECTANGLE,
          conteudo=None, **estilo_texto):
    """Forma preenchida, opcionalmente com texto centralizado."""
    s = slide.shapes.add_shape(forma, Inches(x), Inches(y), Inches(w), Inches(h))
    s.shadow.inherit = False
    if forma == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    s.fill.solid()
    s.fill.fore_color.rgb = preenchimento
    if borda is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = borda
        s.line.width = Pt(1.25)
    if conteudo is not None:
        tf = s.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = estilo_texto.pop("vertical", MSO_ANCHOR.MIDDLE)
        tf.margin_left = tf.margin_right = Inches(0.08)
        linhas = conteudo if isinstance(conteudo, list) else [(conteudo, {})]
        for i, (linha, est) in enumerate(linhas):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = est.get("alinhar", estilo_texto.get("alinhar", PP_ALIGN.CENTER))
            p.space_after = Pt(est.get("espaco", 2))
            r = p.add_run()
            r.text = linha
            r.font.name = "Calibri"
            r.font.size = Pt(est.get("tamanho", estilo_texto.get("tamanho", 14)))
            r.font.bold = est.get("negrito", estilo_texto.get("negrito", False))
            r.font.color.rgb = est.get("cor", estilo_texto.get("cor", BRANCO))
    return s


def seta(slide, origem, destino, cor=CINZA, largura=2.0, tipo=MSO_CONNECTOR.STRAIGHT,
         ponto_origem=3, ponto_destino=1):
    """Conector com ponta de seta entre duas formas (pontos: 0=topo,1=esq,2=base,3=dir)."""
    c = slide.shapes.add_connector(tipo, 0, 0, 0, 0)
    c.begin_connect(origem, ponto_origem)
    c.end_connect(destino, ponto_destino)
    c.line.color.rgb = cor
    c.line.width = Pt(largura)
    ln = c.line._get_or_add_ln()
    ponta = etree.SubElement(ln, qn("a:tailEnd"))
    ponta.set("type", "triangle")
    ponta.set("w", "med")
    ponta.set("h", "med")
    return c


def caminho(slide, pontos, cor, largura=1.75):
    """Linha em segmentos retos (coordenadas em polegadas); seta no último ponto."""
    for i, ((x1, y1), (x2, y2)) in enumerate(zip(pontos, pontos[1:])):
        c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1),
                                       Inches(x2), Inches(y2))
        c.line.color.rgb = cor
        c.line.width = Pt(largura)
        if i == len(pontos) - 2:
            ponta = etree.SubElement(c.line._get_or_add_ln(), qn("a:tailEnd"))
            ponta.set("type", "triangle")


def cabecalho(slide, numero, titulo, subtitulo):
    caixa(slide, 0, 0, 13.333, 1.15, AZUL_ESCURO, forma=MSO_SHAPE.RECTANGLE)
    caixa(slide, 0, 1.15, 13.333, 0.06, TURQUESA, forma=MSO_SHAPE.RECTANGLE)
    texto(slide, 0.5, 0.14, 11.5, 0.6, titulo, tamanho=30, cor=BRANCO, negrito=True)
    texto(slide, 0.5, 0.68, 11.5, 0.4, subtitulo, tamanho=15, cor=RGBColor(0xB8, 0xD4, 0xEC))
    texto(slide, 11.9, 0.3, 1.0, 0.5, f"{numero}/6", tamanho=16, cor=RGBColor(0xB8, 0xD4, 0xEC),
          alinhar=PP_ALIGN.RIGHT)
    texto(slide, 0.5, 7.08, 8, 0.3, "🧭 Bússola Pública — Inteligência Legislativa Automatizada",
          tamanho=10, cor=CINZA)


def lista(slide, x, y, w, h, itens, tamanho=15, cor_marcador=TURQUESA):
    """Lista com marcador colorido. Itens com nível 1 recebem recuo."""
    caixa_txt = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = caixa_txt.text_frame
    tf.word_wrap = True
    for i, item in enumerate(itens):
        nivel, conteudo = item if isinstance(item, tuple) else (0, item)
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(6 if nivel == 0 else 3)
        marcador = p.add_run()
        marcador.text = ("■  " if nivel == 0 else "      –  ")
        marcador.font.size = Pt(tamanho - 4 if nivel == 0 else tamanho - 2)
        marcador.font.color.rgb = cor_marcador if nivel == 0 else CINZA
        partes = conteudo if isinstance(conteudo, list) else [(conteudo, False)]
        for trecho, negrito in partes:
            r = p.add_run()
            r.text = trecho
            r.font.name = "Calibri"
            r.font.size = Pt(tamanho if nivel == 0 else tamanho - 2)
            r.font.bold = negrito
            r.font.color.rgb = TEXTO
    return caixa_txt


def notas(slide, roteiro):
    slide.notes_slide.notes_text_frame.text = "ROTEIRO (~45 s)\n\n" + roteiro


def fundo(slide, cor):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = cor


# ===========================================================================
# Slides
# ===========================================================================

def slide_1_capa(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    fundo(s, AZUL_ESCURO)
    caixa(s, 0, 0, 0.25, 7.5, TURQUESA, forma=MSO_SHAPE.RECTANGLE)

    texto(s, 0.8, 0.55, 11.5, 0.4, "PÓS-GRADUAÇÃO EM ENGENHARIA DE DADOS, IA GENERATIVA E AUTOMAÇÃO",
          tamanho=13, cor=TURQUESA, negrito=True)
    texto(s, 0.8, 1.0, 11.8, 1.0, "🧭 Bússola Pública", tamanho=54, cor=BRANCO, negrito=True)
    texto(s, 0.8, 1.95, 11.8, 0.6, "Inteligência Legislativa Automatizada", tamanho=30,
          cor=RGBColor(0xB8, 0xD4, 0xEC))
    texto(s, 0.8, 2.65, 11.5, 0.5,
          "Da API de Dados Abertos da Câmara a alertas executivos no Telegram, com IA a custo de centavos",
          tamanho=17, cor=BRANCO)

    kpis = [
        ("175 mil+", "registros no Data Warehouse\nem 30 dias de dados", TURQUESA),
        ("7.068", "proposições classificadas por IA\n(100% das que têm ementa)", AZUL),
        ("US$ 0,05", "custo total de IA\n≈ 11% da meta de US$ 0,50", AMBAR),
    ]
    for i, (valor, rotulo, cor) in enumerate(kpis):
        x = 0.8 + i * 4.0
        caixa(s, x, 3.55, 3.7, 1.9, RGBColor(0x18, 0x34, 0x58), borda=cor,
              conteudo=[(valor, {"tamanho": 40, "negrito": True, "cor": cor}),
                        (rotulo, {"tamanho": 14, "cor": BRANCO})])

    texto(s, 0.8, 5.85, 11.5, 0.35, "SQUAD", tamanho=12, cor=TURQUESA, negrito=True)
    texto(s, 0.8, 6.15, 12, 0.5,
          "Luiz Fernando  ·  João Marcelo  ·  Robson  ·  Rayanne  ·  Leonardo  ·  Camila",
          tamanho=20, cor=BRANCO)
    texto(s, 0.8, 6.7, 12, 0.4,
          "7.145 proposições · 1.862 votações · 166.374 despesas · 29/10 a 27/11/2026",
          tamanho=12, cor=CINZA)
    notas(s, NOTAS[0])


def slide_2_problema(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    cabecalho(s, 2, "Muito dado, pouco sinal",
              "Monitorar a Câmara manualmente é lento, caro e cheio de pontos cegos")

    caixa(s, 0.5, 1.55, 5.4, 1.45, CINZA_CLARO, borda=VERMELHO,
          conteudo=[("~59%", {"tamanho": 44, "negrito": True, "cor": VERMELHO}),
                    ("das proposições são ruído procedural\n(4.203 de 7.068: pareceres, adiamentos, votações nominais)",
                     {"tamanho": 13, "cor": TEXTO})])
    lista(s, 0.5, 3.2, 5.5, 3.8, [
        [("7.145 proposições", True), (" apresentadas em apenas 30 dias", False)],
        [("Temas críticos escondidos no volume: ", False), ("Tributário e Fiscal", True),
         (" (474), ", False), ("Saúde Pública", True), (" (136), ", False),
         ("Tecnologia e IA", True), (" (70)", False)],
        "Dois riscos de uma solução ingênua:",
        (1, [("Custo: ", True), ("mandar tudo para um LLM escala mal", False)]),
        (1, [("Spam: ", True), ("alertar tudo gera fadiga e o alerta perde valor", False)]),
    ], tamanho=16)

    dados = CategoryChartData()
    ordenados = list(reversed(TEMAS))  # barras horizontais: maior no topo
    dados.categories = [t[0] for t in ordenados]
    dados.add_series("Proposições", [t[1] for t in ordenados])
    grafico = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(6.2), Inches(1.4),
                                 Inches(6.8), Inches(5.6), dados).chart
    grafico.has_legend = False
    grafico.has_title = True
    grafico.chart_title.text_frame.text = "Proposições por tema (classificação por embeddings)"
    grafico.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
    grafico.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
    grafico.value_axis.visible = False
    grafico.value_axis.has_major_gridlines = False
    grafico.category_axis.tick_labels.font.size = Pt(10)
    grafico.category_axis.format.line.fill.background()
    plot = grafico.plots[0]
    plot.gap_width = 45
    plot.has_data_labels = True
    plot.data_labels.font.size = Pt(10)
    plot.data_labels.number_format = '#,##0'
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    cores = {"ruido": VERMELHO, "critico": AMBAR, "normal": RGBColor(0xA9, 0xBC, 0xD0)}
    for i, (_, _, tipo) in enumerate(ordenados):
        ponto = plot.series[0].points[i]
        ponto.format.fill.solid()
        ponto.format.fill.fore_color.rgb = cores[tipo]

    for i, (rotulo, tipo) in enumerate([("ruído procedural", "ruido"), ("tema crítico", "critico"),
                                        ("demais temas", "normal")]):
        caixa(s, 6.5 + i * 2.0, 7.03, 0.16, 0.16, cores[tipo], forma=MSO_SHAPE.RECTANGLE)
        texto(s, 6.7 + i * 2.0, 6.95, 1.8, 0.3, rotulo, tamanho=10, cor=CINZA)
    notas(s, NOTAS[1])


def slide_3_arquitetura(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    cabecalho(s, 3, "Arquitetura ponta a ponta com IA híbrida",
              "Embeddings para tudo, LLM só onde gera valor, alertas sem duplicidade")

    etapas = [
        ("API Câmara", "Dados Abertos", CINZA),
        ("ETL Python", "paginação + retry\nBronze → Silver", AZUL),
        ("Supabase", "PostgreSQL\nStar Schema", AZUL_ESCURO),
        ("Embeddings", "text-embedding-\n3-small · cosseno\n× 15 temas", TURQUESA),
        ("gpt-4o-mini", "resumo de 3 linhas\nsó temas críticos", AMBAR),
        ("n8n", "06h · PL/PLP/PEC/MPV\naté 10 por dia", RGBColor(0xEA, 0x4B, 0x71)),
        ("Telegram", "alerta executivo", RGBColor(0x22, 0x9E, 0xD9)),
    ]
    largura, espaco, y = 1.55, 0.27, 1.75
    formas = []
    for i, (nome, detalhe, cor) in enumerate(etapas):
        x = 0.5 + i * (largura + espaco)
        formas.append(caixa(s, x, y, largura, 1.35, cor,
                            conteudo=[(nome, {"tamanho": 15, "negrito": True}),
                                      (detalhe, {"tamanho": 10})]))
    for a, b in zip(formas, formas[1:]):
        seta(s, a, b)

    # Retornos ao banco (desenhados em 3 segmentos: desce, volta, sobe com seta)
    def centro(i):
        return 0.5 + i * (largura + espaco) + largura / 2
    base = y + 1.35
    caminho(s, [(centro(4), base), (centro(4), 3.32), (centro(2) + 0.2, 3.32),
                (centro(2) + 0.2, base)], TURQUESA)
    caminho(s, [(centro(5), base), (centro(5), 3.62), (centro(2) - 0.2, 3.62),
                (centro(2) - 0.2, base)], VERMELHO)
    texto(s, 5.3, 3.3, 3.3, 0.3, "grava tema_ia · similaridade · resumo_executivo",
          tamanho=10, cor=TURQUESA, negrito=True, alinhar=PP_ALIGN.CENTER)
    texto(s, 4.2, 3.62, 7.0, 0.3, "UPDATE notificado_telegram = TRUE  →  nunca repete alerta",
          tamanho=11, cor=VERMELHO, negrito=True, alinhar=PP_ALIGN.CENTER)

    colunas = [
        ("1 · Coleta & Carga Incremental", AZUL, [
            [("UPSERT ", True), ("(ON CONFLICT): reexecução sem duplicar e sem apagar colunas de IA", False)],
            [("Dimensões: ", True), ("dim_partidos, dim_deputados, dim_tempo", False)],
            [("Fatos: ", True), ("fato_proposicoes, fato_votacoes, fato_despesas", False)],
        ]),
        ("2 · IA Híbrida (FinOps)", TURQUESA, [
            [("Embeddings em 100% ", True), ("das ementas; tema = maior cosseno entre 15", False)],
            [("gpt-4o-mini só nos 3 críticos: ", True),
             ("Tributário e Fiscal, Tecnologia e IA, Saúde Pública", False)],
            [("Idempotente: ", True), ("só tema_ia / resumo IS NULL; commit a cada 100", False)],
        ]),
        ("3 · Orquestração & Alertas", RGBColor(0xEA, 0x4B, 0x71), [
            [("n8n + Bot Telegram", True), (" todo dia às 06h", False)],
            [("Filtro de relevância: ", True), ("PL, PLP, PEC, MPV; máx. 10 por execução", False)],
            [("Idempotência: ", True), ("flag notificado_telegram marcada após cada envio", False)],
        ]),
    ]
    for i, (titulo, cor, itens) in enumerate(colunas):
        x = 0.5 + i * 4.15
        caixa(s, x, 4.0, 3.95, 0.5, cor, conteudo=titulo, tamanho=15, negrito=True)
        caixa(s, x, 4.5, 3.95, 2.45, CINZA_CLARO, forma=MSO_SHAPE.RECTANGLE)
        lista(s, x + 0.05, 4.6, 3.85, 2.35, itens, tamanho=13, cor_marcador=cor)
    notas(s, NOTAS[2])


def slide_4_resultados(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    cabecalho(s, 4, "Resultados reais, custo de centavos",
              "30 dias de dados (29/10 a 27/11/2026) processados ponta a ponta")

    # Coluna esquerda: funil e custo
    texto(s, 0.5, 1.35, 4.3, 0.35, "Funil FinOps — LLM em só 9,6% dos itens", tamanho=14,
          negrito=True, cor=AZUL_ESCURO)
    funil = [("7.145", "proposições no DW", 4.3, AZUL_ESCURO),
             ("7.068", "classificadas por embeddings", 4.0, AZUL),
             ("680", "críticas → resumo gpt-4o-mini", 3.6, TURQUESA),
             ("93", "PL·PLP·PEC·MPV → alerta", 3.2, AMBAR)]
    for i, (valor, rotulo, w, cor) in enumerate(funil):
        x = 0.5 + (4.3 - w) / 2
        caixa(s, x, 1.75 + i * 0.62, w, 0.55, cor,
              conteudo=[(f"{valor}  {rotulo}", {"tamanho": 12, "negrito": True})])

    dados = CategoryChartData()
    dados.categories = ["Custo real", "Meta"]
    dados.add_series("US$", [CUSTO_REAL, META_CUSTO])
    grafico = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.4), Inches(4.25),
                                 Inches(4.4), Inches(2.4), dados).chart
    grafico.has_legend = False
    grafico.has_title = True
    grafico.chart_title.text_frame.text = "Custo de IA (US$): real × meta"
    grafico.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
    grafico.chart_title.text_frame.paragraphs[0].runs[0].font.bold = True
    grafico.value_axis.visible = False
    grafico.value_axis.has_major_gridlines = False
    grafico.value_axis.maximum_scale = 0.6
    grafico.category_axis.tick_labels.font.size = Pt(12)
    plot = grafico.plots[0]
    plot.gap_width = 70
    plot.has_data_labels = True
    plot.data_labels.font.size = Pt(13)
    plot.data_labels.font.bold = True
    plot.data_labels.number_format = '"US$ "0.00#'
    plot.data_labels.number_format_is_linked = False
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    for i, cor in enumerate([TURQUESA, RGBColor(0xC9, 0xD3, 0xDE)]):
        p = plot.series[0].points[i]
        p.format.fill.solid()
        p.format.fill.fore_color.rgb = cor
    texto(s, 0.5, 6.72, 4.4, 0.3,
          "326.335 tokens embedding · 119.883 in + 44.584 out gpt-4o-mini",
          tamanho=9, cor=CINZA, alinhar=PP_ALIGN.CENTER)

    # Faixa superior direita: print da consulta ao vivo no Supabase
    texto(s, 4.95, 1.35, 7.9, 0.35, "Evidência: consulta ao vivo no Supabase (01/12/2026)",
          tamanho=14, negrito=True, cor=AZUL_ESCURO)
    foto = s.shapes.add_picture(str(PRINT_SUPABASE_CONTAGENS), Inches(4.95), Inches(1.75),
                                width=Inches(7.9))
    foto.line.color.rgb = RGBColor(0xC9, 0xD3, 0xDE)
    texto(s, 4.95, 2.27, 7.9, 0.5, [
        ("A base segue crescendo com o pipeline diário: 7.600 proposições · 7.529 classificadas · "
         "711 críticas com resumo · 40 alertas enviados", {"tamanho": 11, "negrito": True, "cor": TURQUESA}),
        ("Funil e custo à esquerda = execução completa auditada no README (dados até 27/11).",
         {"tamanho": 9, "cor": CINZA}),
    ])

    # Linha inferior: workflow n8n + alerta no Telegram
    texto(s, 4.95, 2.95, 4.0, 0.35, "Workflow n8n executado", tamanho=14,
          negrito=True, cor=AZUL_ESCURO)
    s.shapes.add_picture(str(PRINT_N8N), Inches(4.95), Inches(3.32), width=Inches(4.0))
    texto(s, 4.95, 6.22, 4.0, 0.3, "10 itens: buscar → enviar no Telegram → marcar notificada",
          tamanho=9, cor=CINZA)

    texto(s, 9.2, 2.95, 3.65, 0.35, "Alerta real no Telegram", tamanho=14, negrito=True,
          cor=AZUL_ESCURO)
    caixa(s, 9.2, 3.32, 3.65, 3.4, RGBColor(0xE3, 0xEE, 0xF6), borda=RGBColor(0x22, 0x9E, 0xD9))
    bolha = caixa(s, 9.3, 3.42, 3.45, 3.2, BRANCO)
    tf = bolha.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, linha in enumerate(ALERTA_TELEGRAM.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = linha or " "
        r.font.size = Pt(10 if i > 1 else 10.5)
        r.font.bold = i == 0
        r.font.color.rgb = RGBColor(0x22, 0x9E, 0xD9) if linha.startswith("🔗") else TEXTO
    texto(s, 9.2, 6.75, 3.65, 0.3, "Texto do alerta enviado ao grupo (registrado no README)",
          tamanho=9, cor=CINZA)
    notas(s, NOTAS[3])


def slide_5_governanca(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    cabecalho(s, 5, "Governança e transparência técnica",
              "O que garantimos e o que ainda sabemos que precisa melhorar")

    caixa(s, 0.5, 1.4, 6.0, 0.5, TURQUESA, conteudo="✅  Boas práticas aplicadas", tamanho=16,
          negrito=True)
    caixa(s, 0.5, 1.9, 6.0, 2.45, CINZA_CLARO, forma=MSO_SHAPE.RECTANGLE)
    lista(s, 0.6, 1.98, 5.8, 2.65, [
        [("Git-flow: ", True), ("main protegida e PR revisado por ≥ 1 colega", False)],
        [("Idempotência: ", True), ("UPSERT · tema_ia / resumo IS NULL · notificado_telegram", False)],
        [("Credenciais isoladas: ", True), (".env fora do Git, Secrets no Actions, chave OpenAI restrita", False)],
        [("Acesso read-only: ", True), ("usuário bussola_reader para auditoria; RLS ligado", False)],
        [("FinOps observável: ", True), ("log de tokens e custo em toda execução", False)],
    ], tamanho=13, cor_marcador=TURQUESA)

    caixa(s, 6.85, 1.4, 6.0, 0.5, AMBAR, conteudo="⚠️  Limitações conhecidas → mitigação",
          tamanho=16, negrito=True)
    caixa(s, 6.85, 1.9, 6.0, 2.45, CINZA_CLARO, forma=MSO_SHAPE.RECTANGLE)
    lista(s, 6.95, 1.98, 5.8, 2.65, [
        [("Ambiguidade de embeddings: ", True), ("~3 de 4 corretos em amostra de 60 PLs", False)],
        (1, "→ reforçar âncoras e limiar mínimo de similaridade"),
        [("Substitutivos com numero = 0 ", True), ("aparecem como \"2/0\"", False)],
        (1, "→ tratar na padronização (Silver)"),
        [("DDL desalinhado: ", True), ("uri e atualizado_em fora de sql/", False)],
        (1, "→ criar sql/02_*.sql"),
        [("n8n local ", True), ("depende do computador ligado às 06h", False)],
        (1, "→ GitHub Actions + n8n Cloud (já versionados)"),
    ], tamanho=13, cor_marcador=AMBAR)

    texto(s, 0.5, 4.45, 12.35, 0.3, "Evidência no banco: últimas proposições com resumo (Supabase)",
          tamanho=13, negrito=True, cor=AZUL_ESCURO)
    foto = s.shapes.add_picture(str(PRINT_SUPABASE_AMOSTRA), Inches(0.5), Inches(4.8),
                                width=Inches(12.35))
    foto.line.color.rgb = RGBColor(0xC9, 0xD3, 0xDE)
    texto(s, 0.5, 6.65, 12.35, 0.3,
          "notificado_telegram separa o que já foi enviado · SBT/PDL/REQ são críticas mas ficam fora "
          "dos alertas (só PL/PLP/PEC/MPV) · SBT \"2/0\" = substitutivo sem número · similaridade 0,40–0,56",
          tamanho=10, cor=CINZA)
    notas(s, NOTAS[4])


def slide_6_proximos(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    cabecalho(s, 6, "Do MVP ao produto",
              "Mais precisão, operação contínua e entregas personalizadas")

    fases = [
        ("1", "Precisão da IA", TURQUESA, [
            "Reforçar as âncoras semânticas dos temas (Educação e Trabalho aparecem pouco)",
            "Limiar mínimo de similaridade_tema antes de marcar como crítico",
        ]),
        ("2", "Operação 100% em nuvem", AZUL, [
            "GitHub Actions roda main.py às 04h (pipeline_diario.yml)",
            "n8n Cloud dispara os alertas às 06h (workflow_alertas_telegram_cloud.json)",
            "sql/02_*.sql para alinhar o DDL ao banco",
        ]),
        ("3", "Evolução para produto", AMBAR, [
            "Resumo semanal executivo por e-mail com as 5 proposições mais relevantes",
            "Alertas personalizados: cada cliente escolhe seus temas",
        ]),
    ]
    anteriores = []
    for i, (num, titulo, cor, itens) in enumerate(fases):
        x = 0.5 + i * 4.2
        circulo = caixa(s, x + 1.6, 1.55, 0.75, 0.75, cor, forma=MSO_SHAPE.OVAL,
                        conteudo=num, tamanho=24, negrito=True)
        anteriores.append(circulo)
        caixa(s, x, 2.5, 3.95, 0.6, cor, conteudo=titulo, tamanho=18, negrito=True)
        caixa(s, x, 3.1, 3.95, 2.6, CINZA_CLARO, forma=MSO_SHAPE.RECTANGLE)
        lista(s, x + 0.05, 3.2, 3.85, 2.5, itens, tamanho=16, cor_marcador=cor)
    for a, b in zip(anteriores, anteriores[1:]):
        seta(s, a, b, cor=CINZA, largura=2.5)

    caixa(s, 0.5, 5.95, 12.35, 1.0, AZUL_ESCURO,
          conteudo=[("Base de dados, IA e automação já prontas para escalar.", {"tamanho": 20, "negrito": True}),
                    ("Obrigado! Perguntas?", {"tamanho": 15, "cor": TURQUESA})])
    notas(s, NOTAS[5])


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide_1_capa(prs)
    slide_2_problema(prs)
    slide_3_arquitetura(prs)
    slide_4_resultados(prs)
    slide_5_governanca(prs)
    slide_6_proximos(prs)

    prs.save(ARQUIVO_SAIDA)
    print(f"Apresentação salva em {ARQUIVO_SAIDA} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
