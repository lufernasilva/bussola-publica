# 🧭 Bússola Pública — Apresentação Executiva (Pitch em 6 slides)

> **Duração estimada:** ~4,5 minutos (≈ 45 s por slide).
> **Fonte dos números:** `README.md` (seções *Em números*, *Temas de referência* e *Métricas & FinOps*), `src/ia_classificacao.py`, `n8n/workflow_alertas_telegram.json` e `docs/n8n_execucao_sucesso.jpg`. Nenhuma métrica foi estimada fora do que o repositório registra.
> **Versão visual:** `docs/Bussola_Publica_Pitch.pptx` (gerada por `docs/gerar_pitch_pptx.py`).
> **Segurança:** nenhuma credencial, token ou string de conexão aparece nos slides. O acesso de leitura é citado apenas como "usuário read-only `bussola_reader`".

---

## Slide 1 — Capa & Visão Geral

**Título:** Bússola Pública — Inteligência Legislativa Automatizada
**Subtítulo:** Da API de Dados Abertos da Câmara a alertas executivos no Telegram, com IA a custo de centavos

**Tópicos visuais**
- Pós-Graduação em Engenharia de Dados, IA Generativa e Automação (XPeriun)
- Squad: Luiz Fernando · João Marcelo · Robson · Rayanne · Leonardo · Camila
- 3 indicadores de impacto:
  - **175 mil+ registros** no Data Warehouse em 30 dias (7.145 proposições · 1.862 votações · 166.374 despesas)
  - **7.068 proposições** classificadas por IA (100% das que têm ementa)
  - **US$ 0,05** de custo total de IA (≈ 11% da meta de US$ 0,50)

**Sugestão visual:** capa com o nome do projeto, faixa com os 6 integrantes e 3 "cartões" de KPI em destaque.

**Roteiro de fala (~45 s)**
> "Boa noite. Somos o squad do Bússola Pública, projeto da Pós em Engenharia de Dados, IA Generativa e Automação. Eu sou o Luiz Fernando, e trabalhei com o João Marcelo, o Robson, a Rayanne, o Leonardo e a Camila. Em uma frase: transformamos o volume bruto da Câmara dos Deputados em alertas executivos que chegam no Telegram às seis da manhã. Três números resumem o resultado: mais de 175 mil registros carregados em 30 dias de dados, 7.068 proposições classificadas por inteligência artificial e um custo total de IA de cinco centavos de dólar, cerca de 11% do orçamento que nos demos. Vou mostrar como chegamos lá."

---

## Slide 2 — O Problema de Negócio

**Título:** Muito dado, pouco sinal
**Subtítulo:** Monitorar a Câmara manualmente é lento, caro e cheio de pontos cegos

**Tópicos visuais**
- 7.145 proposições apresentadas em apenas 30 dias (29/10 a 27/11/2026)
- **~59% é ruído procedural**: pareceres, requerimentos de adiamento, votações nominais (4.203 de 7.068)
- Temas críticos ficam escondidos no volume: *Tributário e Fiscal* (474) · *Saúde Pública* (136) · *Tecnologia e IA* (70)
- Dois riscos de uma solução ingênua:
  - **Custo**: mandar tudo para um LLM escala mal
  - **Spam**: alertar tudo gera fadiga e o alerta perde valor

**Sugestão visual:** gráfico de barras com a distribuição das 7.068 proposições por tema, destacando a barra "Tramitação e Procedimentos Internos" (ruído) e as 3 barras críticas.

**Roteiro de fala (~45 s)**
> "Começando pelo problema. A API de Dados Abertos da Câmara publica um volume enorme: só no nosso recorte de 30 dias foram mais de 7 mil proposições. Quando exploramos os dados, descobrimos que cerca de 59% delas são tramitação interna, como pareceres e pedidos de adiamento. É ruído. O que importa para um tomador de decisão, por exemplo uma mudança tributária ou uma regra nova para plataformas digitais, fica escondido no meio disso. E havia dois riscos se resolvêssemos de forma ingênua: mandar tudo para um modelo de linguagem fica caro, e alertar tudo vira spam que ninguém lê. Nossa solução precisava atacar os dois."

---

## Slide 3 — Arquitetura da Solução & Estratégia FinOps

**Título:** Arquitetura ponta a ponta com IA híbrida
**Subtítulo:** Embeddings para tudo, LLM só onde gera valor, alertas sem duplicidade

**Tópicos visuais**
1. **Coleta & carga incremental**: API da Câmara (paginação + retry) → `UPSERT` (`ON CONFLICT`) em Star Schema no Supabase/PostgreSQL
   - Dimensões: `dim_partidos`, `dim_deputados`, `dim_tempo`
   - Fatos: `fato_proposicoes`, `fato_votacoes`, `fato_despesas`
2. **IA híbrida (FinOps)**:
   - `text-embedding-3-small` em 100% das ementas + similaridade de cosseno contra **15 temas**
   - `gpt-4o-mini` gera resumo executivo de 3 linhas **só** para os 3 temas críticos
   - Idempotência: só processa `tema_ia IS NULL` / `resumo_executivo IS NULL`, commit a cada lote de 100
3. **Orquestração & alertas**: n8n + Bot Telegram
   - Filtro: apenas `PL`, `PLP`, `PEC`, `MPV`; máximo 10 por execução
   - `notificado_telegram` marcado após cada envio: nunca repete alerta

**Sugestão visual:** diagrama de fluxo da esquerda para a direita: API Câmara → ETL Python (Bronze/Silver) → Supabase Star Schema → Embeddings + cosseno → [crítico?] → gpt-4o-mini → n8n → Telegram, com a seta de retorno `UPDATE notificado_telegram = TRUE` (mesmo fluxo do diagrama Mermaid do `README.md`).

**Roteiro de fala (~45 s)**
> "A arquitetura tem três blocos. Primeiro, coleta e carga: um ETL em Python pagina a API da Câmara e carrega um Star Schema no Supabase com UPSERT, ou seja, rodar de novo atualiza sem duplicar e sem apagar o trabalho da IA. Segundo, a camada de IA híbrida, que é o coração do FinOps: todas as ementas viram embeddings e são comparadas com 15 temas por similaridade de cosseno, o que é barato e determinístico. O modelo de linguagem, o gpt-4o-mini, só é chamado para os três temas críticos e gera um resumo de três linhas. Terceiro, o n8n busca esses resumos, filtra apenas projetos de verdade, como PL, PEC e medida provisória, envia no Telegram e marca a proposição como notificada para nunca repetir."

---

## Slide 4 — Demo & Resultados Reais

**Título:** Resultados reais, custo de centavos
**Subtítulo:** 30 dias de dados processados ponta a ponta

**Tópicos visuais**
- **Volume no DW**: 7.145 proposições · 1.862 votações · 166.374 despesas · 513 deputados · 21 partidos
- **IA**: 7.068 classificadas (77 sem ementa na API) → 680 críticas → 680 resumos → 93 elegíveis a alerta
- **Funil FinOps**: o LLM foi acionado em apenas **9,6%** das proposições (680 de 7.068)
- **Custo da execução completa: US$ 0,051** vs. meta de **US$ 0,50**
  - 326.335 tokens de embedding · 119.883 tokens de entrada + 44.584 de saída no `gpt-4o-mini`
  - Com testes: ~US$ 0,053 (≈ 11% da meta)
- **Alertas**: 10 enviados no teste inicial; 83 restantes em lotes de até 10 por dia
- **Estado ao vivo do banco (consulta no Supabase em 01/12/2026)**: 7.600 proposições · 7.529 classificadas · 711 críticas com resumo · 40 alertas enviados · 1.862 votações · dados de 29/10 a 01/12 (33 dias). A base continua crescendo com o pipeline diário.

> Os números do funil e do custo vêm da execução completa auditada no `README.md` (dados até 27/11). Os do print são o estado do banco em 01/12, depois das execuções diárias. O custo dessas execuções diárias não está registrado no repositório, por isso o slide não soma os dois.

**Sugestão visual (evidências)**
- **Gráfico**: barra "Custo real US$ 0,051" vs. "Meta US$ 0,50" + funil 7.145 → 7.068 → 680 → 93.
- **Print 1 — Supabase**: `docs/supabase_contagens.png`, a grade de resultados da consulta de volumes (`COUNT(*)` de proposições, classificadas, críticas, com resumo e notificadas; datas mínima e máxima; votações).
- **Print 2 — n8n**: `docs/n8n_execucao_sucesso.jpg`, que mostra "Workflow executed successfully" com 10 itens passando por *Buscar alertas pendentes → Enviar alerta no Telegram → Marcar como notificada*.
- **Alerta no Telegram**: o texto real do alerta do PL 5988/2026 (*Tecnologia e Inteligência Artificial*), registrado no `README.md`, em formato de mensagem. Se houver um print do grupo **Bússola Pública - Alertas**, ele pode substituir essa mensagem.

**Roteiro de fala (~45 s)**
> "Agora os resultados reais. Em 30 dias carregamos mais de 7 mil proposições, quase 1.900 votações e 166 mil registros de despesas. A IA classificou 7.068 proposições, todas as que têm ementa. Dessas, 680 caíram em temas críticos e receberam resumo, e 93 são projetos que viram alerta. Repare no funil: o modelo caro foi usado em menos de 10% dos itens. Por isso a execução completa custou cinco centavos de dólar, contra uma meta de cinquenta. E o sistema não parou: nesta consulta ao vivo no Supabase, de 1º de dezembro, a base já tem 7.600 proposições e 40 alertas enviados, porque o pipeline roda todo dia. Abaixo, o workflow do n8n executado com sucesso e o alerta real sobre o PL 5988, que trata de algoritmos de redes sociais."

---

## Slide 5 — Governança, Qualidade & Limitações Conhecidas

**Título:** Governança e transparência técnica
**Subtítulo:** O que garantimos e o que ainda sabemos que precisa melhorar

**Tópicos visuais — Boas práticas aplicadas**
- Git-flow com `main` protegida, branches `feat/` `fix/` `docs/` e PR com revisão de pelo menos 1 colega
- Idempotência em todas as camadas: `UPSERT`, `tema_ia IS NULL`, `resumo_executivo IS NULL`, `notificado_telegram`
- Credenciais isoladas em `.env` (fora do Git) e em *Secrets* do GitHub Actions; chave OpenAI com escopo e orçamento restritos
- Usuário **read-only `bussola_reader`** para consulta e auditoria do banco; RLS ligado nas tabelas
- Log de tokens e custo em toda execução de IA

**Tópicos visuais — Limitações mapeadas**
- **Ambiguidade de embeddings**: em amostra de 60 PLs, ~3 de cada 4 temas corretos (ex.: "terreiros de matriz africana" → Saúde Pública)
- **Substitutivos com `numero = 0`** aparecem como "2/0"
- **DDL desalinhado**: colunas `uri` e `atualizado_em` existem no banco, mas não nos scripts de `sql/`
- **n8n local** depende do computador ligado às 06h

**Sugestão visual:** duas colunas "✅ Boas práticas" × "⚠️ Limitação conhecida → mitigação" e, abaixo, o print `docs/supabase_amostra_resumos.png` com as 5 proposições mais recentes que têm resumo. Ele mostra, com dados reais:
- **Idempotência**: `notificado_telegram = true` nos PLs já enviados e `false` nos demais.
- **Filtro de relevância**: SBT, PDL e REQ são críticas e têm resumo, mas ficam fora dos alertas.
- **Limitação real**: o substitutivo SBT aparece como "2/0" (`numero = 2`, `ano = 0`).
- **Confiança**: similaridades entre 0,40 e 0,56, o que justifica o limiar mínimo proposto no slide 6.

**Roteiro de fala (~45 s)**
> "Sobre governança. Trabalhamos com Git-flow: ninguém commita direto na main, tudo passa por pull request revisado. Cada camada do pipeline é idempotente, então podemos rodar quantas vezes quisermos sem duplicar dado, sem pagar a IA duas vezes e sem repetir alerta. Credenciais ficam fora do repositório, e o acesso para avaliação é feito por um usuário somente leitura, o bussola_reader. Também queremos ser transparentes sobre o que não está perfeito: em uma amostra manual, cerca de três em cada quatro temas estavam corretos; substitutivos chegam da API sem número, como o SBT 2/0 que aparece neste print do banco; dois campos ainda não estão nos scripts SQL; e a versão local do n8n depende de um computador ligado. O mesmo print mostra a idempotência funcionando: o que já foi enviado fica marcado como notificado."

---

## Slide 6 — Próximos Passos & Evolução para Produto

**Título:** Do MVP ao produto
**Subtítulo:** Mais precisão, operação contínua e entregas personalizadas

**Tópicos visuais**
1. **Precisão da IA**
   - Reforçar as âncoras semânticas dos temas (Educação e Trabalho aparecem pouco)
   - Limiar mínimo de `similaridade_tema` antes de marcar como crítico
2. **Operação 100% em nuvem**
   - GitHub Actions roda `main.py` às 04h (já versionado em `.github/workflows/pipeline_diario.yml`)
   - n8n Cloud dispara os alertas às 06h (`n8n/workflow_alertas_telegram_cloud.json`)
   - Gerar `sql/02_*.sql` para alinhar o DDL ao banco real
3. **Evolução funcional**
   - Resumo semanal executivo por e-mail com as 5 proposições mais relevantes
   - Alertas personalizados: cada cliente escolhe seus temas

**Sugestão visual:** roadmap horizontal em 3 colunas (Curto prazo: precisão · Médio: nuvem contínua · Produto: personalização), fechando com o call-to-action.

**Roteiro de fala (~45 s)**
> "Para fechar, os próximos passos. Primeiro, precisão: vamos enriquecer as descrições dos temas e criar um limiar mínimo de similaridade, para que só itens com alta confiança virem críticos. Segundo, operação contínua: o pipeline no GitHub Actions e o workflow para o n8n Cloud já estão versionados no repositório; o próximo passo é adotá-los como padrão e eliminar a dependência de uma máquina local. Terceiro, produto: um resumo semanal por e-mail com as cinco proposições mais relevantes e alertas personalizados, em que cada cliente escolhe os temas que acompanha. A base de dados, a IA e a automação já estão prontas para isso. Obrigado, e ficamos à disposição para perguntas."

---

## Checklist antes de apresentar
- [x] Prints do Supabase inseridos (slide 4: volumes; slide 5: amostra de resumos). Recortes salvos só com a grade de resultados.
- [ ] (Opcional) Trocar a mensagem do slide 4 por um print real do grupo **Bússola Pública - Alertas** do Telegram.
- [ ] Decidir se o `README.md` passa a usar os números de 01/12 (7.600 / 7.529 / 711 / 40). Para isso é preciso registrar também o custo acumulado das execuções diárias.
- [ ] Conferir se as métricas do `README.md` mudaram desde a geração (rodar `python docs/gerar_pitch_pptx.py` de novo após atualizar os números no script).
