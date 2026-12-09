# 🧭 Bússola Pública — Apresentação Executiva (Pitch em 6 slides)

> **Duração estimada:** ~4,5 minutos (≈ 45 s por slide).
> **Fonte dos números:** auditoria final de 09/12/2026, após o último alerta (`sql/04_auditoria_etapa5.sql`; dados de 29/10 a 08/12), painel de gastos da OpenAI de 26/11 a 09/12, painel de métricas do GitHub Actions e log da execução completa de `src/ia_classificacao.py` (tokens). Nenhuma métrica foi estimada. Os agendamentos foram desligados em 09/12, no encerramento do projeto.
> **Versão visual:** `docs/Bussola_Publica_Pitch.pptx` (gerada por `docs/gerar_pitch_pptx.py`). O roteiro de fala está nas notas do apresentador.
> **Segurança:** nenhuma credencial, token ou string de conexão aparece nos slides. O acesso de leitura é citado apenas como "usuário read-only `bussola_reader`".

---

## Slide 1 — Capa & Visão Geral

**Título:** Bússola Pública — Inteligência Legislativa Automatizada
**Subtítulo:** Da API de Dados Abertos da Câmara a alertas executivos no Telegram, com IA a custo de centavos

**Tópicos visuais**
- Pós-Graduação em Engenharia de Dados, IA Generativa e Automação (XPeriun)
- Squad: Luiz Fernando · João Marcelo · Robson · Rayanne · Leonardo · Camila
- 3 indicadores de impacto:
  - **183 mil+ registros** no Data Warehouse em 40+ dias (9.559 proposições · 2.404 votações · 171.148 despesas)
  - **9.482 proposições** classificadas por IA (100% das que têm ementa)
  - **US$ 0,06** de custo total de IA (12% da meta de US$ 0,50)

**Sugestão visual:** capa com o nome do projeto, faixa com os 6 integrantes e 3 "cartões" de KPI em destaque.

**Roteiro de fala (~45 s)**
> "Boa noite. Somos o squad do Bússola Pública, projeto da Pós em Engenharia de Dados, IA Generativa e Automação. Eu sou o Luiz Fernando, e trabalhei com o João Marcelo, o Robson, a Rayanne, o Leonardo e a Camila. Em uma frase: transformamos o volume bruto da Câmara dos Deputados em alertas executivos que chegam no Telegram às seis da manhã. Três números resumem o resultado: mais de 183 mil registros carregados em pouco mais de um mês de dados, 9.482 proposições classificadas por inteligência artificial e um custo total de IA de seis centavos de dólar, 12% do orçamento que nos demos. Vou mostrar como chegamos lá."

---

## Slide 2 — O Problema de Negócio

**Título:** Muito dado, pouco sinal
**Subtítulo:** Monitorar a Câmara manualmente é lento, caro e cheio de pontos cegos

**Tópicos visuais**
- 9.559 proposições apresentadas em pouco mais de um mês (29/10 a 08/12/2026)
- **~58% é ruído procedural**: pareceres, requerimentos de adiamento, votações nominais (5.508 de 9.482)
- Temas críticos ficam escondidos no volume: *Tributário e Fiscal* (539) · *Saúde Pública* (181) · *Tecnologia e IA* (107)
- Dois riscos de uma solução ingênua:
  - **Custo**: mandar tudo para um LLM escala mal
  - **Spam**: alertar tudo gera fadiga e o alerta perde valor

**Sugestão visual:** gráfico de barras com a distribuição das 9.482 proposições por tema, destacando a barra "Tramitação e Procedimentos Internos" (ruído) e as 3 barras críticas.

**Roteiro de fala (~45 s)**
> "Começando pelo problema. A API de Dados Abertos da Câmara publica um volume enorme: em pouco mais de um mês foram 9.559 proposições. Quando exploramos os dados, descobrimos que cerca de 58% delas são tramitação interna, como pareceres e pedidos de adiamento. É ruído. O que importa para um tomador de decisão, por exemplo uma mudança tributária ou uma regra nova para plataformas digitais, fica escondido no meio disso. E havia dois riscos se resolvêssemos de forma ingênua: mandar tudo para um modelo de linguagem fica caro, e alertar tudo vira spam que ninguém lê. Nossa solução precisava atacar os dois."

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
   - Teste antes de escalar: 10 proposições medidas (US$ 0,000087) projetam US$ 0,061 para a base; o gasto real foi US$ 0,06 (`docs/teste_custo_10_proposicoes.txt`)
3. **Orquestração & alertas**: n8n + Bot Telegram
   - Filtro: apenas `PL`, `PLP`, `PEC`, `MPV`; máximo 10 por execução
   - `notificado_telegram` marcado após cada envio: nunca repete alerta

**Sugestão visual:** diagrama de fluxo da esquerda para a direita: API Câmara → ETL Python (Bronze/Silver) → Supabase Star Schema → Embeddings + cosseno → [crítico?] → gpt-4o-mini → n8n → Telegram, com as setas de retorno ao banco (gravação de tema/resumo e `UPDATE notificado_telegram = TRUE`), no mesmo fluxo do diagrama Mermaid do `README.md`.

**Roteiro de fala (~45 s)**
> "A arquitetura tem três blocos. Primeiro, coleta e carga: um ETL em Python pagina a API da Câmara e carrega um Star Schema no Supabase com UPSERT, ou seja, rodar de novo atualiza sem duplicar e sem apagar o trabalho da IA. Segundo, a camada de IA híbrida, que é o coração do FinOps: todas as ementas viram embeddings e são comparadas com 15 temas por similaridade de cosseno, o que é barato e determinístico. O modelo de linguagem, o gpt-4o-mini, só é chamado para os três temas críticos e gera um resumo de três linhas. E antes de rodar na base inteira, medimos com dez proposições: a projeção deu seis centavos, exatamente o gasto real. Terceiro, o n8n busca esses resumos, filtra apenas projetos de verdade, como PL, PEC e medida provisória, envia no Telegram e marca a proposição como notificada para nunca repetir."

---

## Slide 4 — Demo & Resultados Reais

**Título:** Resultados reais, custo de centavos
**Subtítulo:** 40+ dias de dados (29/10 a 08/12/2026) processados ponta a ponta

**Tópicos visuais**
- **Volume no DW**: 9.559 proposições · 2.404 votações · 171.148 despesas · 515 deputados · 21 partidos
- **Qualidade**: 0 duplicatas e 0 órfãos nas chaves estrangeiras (auditoria final de 09/12)
- **Funil de IA**: 9.559 no DW → 9.482 classificadas (77 sem ementa) → 827 críticas com resumo → 126 elegíveis a alerta (PL, PLP, PEC, MPV) → 78 enviados; 48 do histórico suprimidos (anti-spam); fila final vazia
- **FinOps**: o LLM foi acionado em apenas **8,7%** das proposições (827 de 9.482)
- **Custo total de IA: US$ 0,06** (painel de gastos da OpenAI, 26/11 a 09/12, incluindo todas as execuções diárias) vs. meta de **US$ 0,50** (12%)
  - Carga histórica completa: US$ 0,051, com 326.335 tokens de embedding e 119.883 de entrada + 44.584 de saída no `gpt-4o-mini`

**Sugestão visual (evidências)**
- **Funil** 9.559 → 9.482 → 827 → 126 e **barra de progresso** com o custo real contra a meta.
- **Print da OpenAI**: `docs/openai_gastos.png`, painel de 26/11 a 09/12 com total de US$ 0,06 (`gpt-4o-mini`: US$ 0,06; embeddings: US$ 0,0094).
- **Print do Supabase**: `docs/supabase_contagens.png`, contagens finais de 09/12; `notificados_telegram` = 727 (78 envios reais + 649 do histórico marcados pelo `sql/05`).
- **Print do n8n**: `docs/n8n_execucoes_lista.png` (recorte de `docs/n8n_execucoes_agendadas.png`), execuções agendadas das 06h de 03 a 09/12, todas concluídas; a de 09/12 enviou 10 alertas.
- **GitHub Actions**: `docs/github_actions_execucoes.png` lista as 9 execuções concluídas (#3 a #11, de 04 a 08/12); as agendadas começaram entre 12h49 e 18h59. `docs/github_actions_metricas.png` mostra 12 execuções e 177 minutos em dezembro, duração média de 14 min 13 s, espera de 2 s e 25% de falhas (as 3 dos ajustes iniciais).
- **Print do Telegram**: `docs/telegram_alerta_0512.png`, alerta das 06h de 05/12 para o PL 6070/2026 (*Tecnologia e Inteligência Artificial*), com resumo e link da Câmara.

**Roteiro de fala (~45 s)**
> "Agora os resultados reais, direto do banco. São 9.559 proposições, quase 2.300 votações e 170 mil registros de despesas, sem duplicatas. A IA classificou 9.482 proposições, todas com ementa. Dessas, 827 caíram em temas críticos e receberam resumo; 126 são elegíveis a alerta, 78 foram enviados e os 48 do histórico foram suprimidos. A fila terminou vazia. O custo total de IA ficou em seis centavos de dólar. O n8n Cloud enviou os alertas às seis da manhã, todos os dias, de 03 a 09 de dezembro; no encerramento, desligamos os agendamentos para não haver mais custo."

---

## Slide 5 — Governança, Qualidade & Limitações Conhecidas

**Título:** Governança e transparência técnica
**Subtítulo:** O que garantimos e o que ainda sabemos que precisa melhorar

**Tópicos visuais — Boas práticas aplicadas**
- Git-flow com `main` protegida, branches `feat/` `fix/` `docs/` e PR com revisão de pelo menos 1 colega
- Idempotência em todas as camadas: `UPSERT`, `tema_ia IS NULL`, `resumo_executivo IS NULL`, `notificado_telegram` (com o histórico anterior a 01/12 marcado como notificado, `sql/05_anti_spam_legado.sql`)
- Credenciais isoladas em `.env` (fora do Git) e em *Secrets* do GitHub Actions; chave OpenAI com escopo e orçamento restritos
- Usuário **read-only `bussola_reader`** para consulta e auditoria do banco (permissões versionadas em `sql/02_bussola_reader.sql`); RLS ligado nas tabelas
- Log de tokens e custo em toda execução de IA

**Tópicos visuais — Limitações mapeadas**
- **Ambiguidade de embeddings**: em amostra de 60 PLs, ~3 de cada 4 temas corretos (ex.: "terreiros de matriz africana" → Saúde Pública)
- **Substitutivos com `ano = 0`** aparecem como "1/0"
- **Banco divergente dos scripts** *(resolvido em 04/12)*: uma chave estrangeira não prevista em `fato_votacoes` interrompeu a carga diária quando a Câmara votou uma proposição antiga. O `sql/03_alinhar_ddl.sql` corrige o banco e é aplicado a cada carga
- **Atraso do GitHub Actions**: de 06 a 08/12, os crons previstos para 03h23 e 05h23 começaram entre 12h49 e 18h59; o agendamento do GitHub não garante início pontual. Ao religar, disparar o pipeline via API do GitHub.

**Sugestão visual:** duas colunas "✅ Boas práticas" × "⚠️ Limitação conhecida → mitigação" e, abaixo, o painel de métricas do GitHub Actions (`docs/github_actions_metricas.png`) com os números de operação:
- **Métricas de operação**: 12 execuções e 177 minutos em dezembro, duração média de 14 min 13 s, espera média de 2 s na fila, 25% de falhas (as 3 dos ajustes de 03 e 04/12, 30 minutos).
- **Atraso de agendamento**: `docs/github_actions_execucoes.png` mostra as execuções agendadas de 06 a 08/12 começando entre 12h49 e 18h59.
- **Próximo passo**: ao religar, disparar o pipeline via API do GitHub para ganhar pontualidade.

**Roteiro de fala (~45 s)**
> "Sobre governança. Temos Git-flow, PR revisado, idempotência, credenciais protegidas e acesso de leitura para auditoria. Também deixamos claros os limites: a classificação acertou cerca de três em cada quatro temas na amostra; substitutivos podem chegar com ano zero; uma chave estrangeira desalinhada interrompeu a carga em 04/12 e foi corrigida. O painel do Actions mostra 12 execuções e 177 minutos em dezembro; as falhas foram dos ajustes iniciais, e os crons atrasaram de 9 a 13 horas. Se o projeto for religado, o pipeline será disparado via API do GitHub."

---

## Slide 6 — Próximos Passos & Evolução para Produto

**Título:** Do MVP ao produto
**Subtítulo:** Mais precisão, operação contínua e entregas personalizadas

**Tópicos visuais**
1. **Precisão da IA**
   - Limiar mínimo de `similaridade_tema` = 0,40: **22 dos 126** alertas possíveis iriam para revisão (os de menor confiança)
   - Caso real: PL 5892/2026 (cigarros eletrônicos) caiu em Tecnologia e IA com similaridade **0,38**, por causa de "dispositivos eletrônicos". Já o PL 5988/2026 (algoritmos de redes sociais) teve **0,53**
   - Reforçar as âncoras semânticas dos temas (Educação e Trabalho aparecem pouco)
2. **Operação contínua**
   - Operação em nuvem validada de 03 a 09/12 (GitHub Actions + n8n Cloud) e desligada no encerramento, sem mais consumo de API
   - O GitHub atrasou os crons de 03h23 e 05h23 em 9 a 13 horas (de 06 a 08/12)
   - Ao religar: o n8n Cloud dispara o pipeline pela API do GitHub e mantém os alertas às 06h, com um único agendador
3. **Evolução funcional**
   - Resumo semanal executivo por e-mail com as 5 proposições mais relevantes
   - Alertas personalizados: cada cliente escolhe seus temas

> Base do limiar (09/12): nas 827 críticas, a similaridade vai de 0,26 a 0,74 (mediana 0,46); 162 ficam abaixo de 0,40. Entre as 126 elegíveis a alerta, 22 ficam abaixo de 0,40.

**Sugestão visual:** roadmap horizontal em 3 colunas (Curto prazo: precisão · Médio: nuvem contínua · Produto: personalização), fechando com o call-to-action. Na coluna de precisão, o contraste 0,38 × 0,53 em destaque.

**Roteiro de fala (~45 s)**
> "Para fechar, os próximos passos. Primeiro, precisão: um limiar de 0,40 mandaria 22 dos 126 alertas possíveis para revisão. Segundo, operação contínua: a operação em nuvem rodou de 03 a 09 de dezembro e foi desligada no encerramento; os crons do GitHub atrasaram de 9 a 13 horas, então, ao religar, o n8n Cloud dispara o pipeline pela API do GitHub. Terceiro, produto: resumo semanal e alertas personalizados. Obrigado, e ficamos à disposição para perguntas."

---

## Checklist antes de apresentar
- [x] Prints atuais dos volumes do Supabase, métricas do Actions, gastos da OpenAI, execuções do n8n e alerta do Telegram inseridos no roteiro e no pitch.
- [x] Evidências atuais da OpenAI, do Supabase, do n8n, do Telegram e do GitHub Actions refletidas no pitch.
- [x] Números do README, roteiro e slides alinhados com a auditoria final de 09/12/2026 (`sql/04_auditoria_etapa5.sql`).
- [x] Agendamentos desligados em 09/12 (n8n Cloud despublicado e *Pipeline diário* desativado no GitHub Actions).
- [x] Evidências atuais do Supabase, da OpenAI, do n8n, do Telegram e das métricas do GitHub Actions incluídas nas documentações.
- [ ] Se o banco mudar até o dia da apresentação, atualizar os números em `docs/gerar_pitch_pptx.py` e rodar `python docs/gerar_pitch_pptx.py` de novo.
