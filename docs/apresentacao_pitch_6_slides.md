# 🧭 Bússola Pública — Apresentação Executiva (Pitch em 6 slides)

> **Duração estimada:** ~4,5 minutos (≈ 45 s por slide).
> **Fonte dos números:** auditoria de 06/12/2026, após o alerta das 06h (`sql/04_auditoria_etapa5.sql`; dados de 29/10 a 04/12), painel de gastos da OpenAI atualizado em 06/12 e log da execução completa de `src/ia_classificacao.py` (tokens). Métricas sem estimativa.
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
  - **181 mil+ registros** no Data Warehouse em 36+ dias (8.976 proposições · 2.290 votações · 170.038 despesas)
  - **8.900 proposições** classificadas por IA (100% das que têm ementa)
  - **US$ 0,06** de custo total de IA (12% da meta de US$ 0,50)

**Sugestão visual:** duas colunas para boas práticas e limitações; abaixo, o painel atual do GitHub Actions (`docs/github_actions_metricas.png`) e os atrasos de 06/12.

**Roteiro de fala (~45 s)**
> "Boa noite. Somos o squad do Bússola Pública, projeto da Pós em Engenharia de Dados, IA Generativa e Automação. Eu sou o Luiz Fernando, e trabalhei com o João Marcelo, o Robson, a Rayanne, o Leonardo e a Camila. Em uma frase: transformamos o volume bruto da Câmara dos Deputados em alertas executivos que chegam no Telegram às seis da manhã. Três números resumem o resultado: mais de 181 mil registros carregados em pouco mais de um mês de dados, 8.900 proposições classificadas por inteligência artificial e um custo total de IA de seis centavos de dólar, 12% do orçamento que nos demos. Vou mostrar como chegamos lá."

---

## Slide 2 — O Problema de Negócio

**Título:** Muito dado, pouco sinal
**Subtítulo:** Monitorar a Câmara manualmente é lento, caro e cheio de pontos cegos

**Tópicos visuais**
- 8.976 proposições apresentadas em pouco mais de um mês (29/10 a 04/12/2026)
- **~59% é ruído procedural**: pareceres, requerimentos de adiamento, votações nominais (5.244 de 8.900)
- Temas críticos ficam escondidos no volume: *Tributário e Fiscal* (514) · *Saúde Pública* (156) · *Tecnologia e IA* (101)
- Dois riscos de uma solução ingênua:
  - **Custo**: mandar tudo para um LLM escala mal
  - **Spam**: alertar tudo gera fadiga e o alerta perde valor

**Sugestão visual:** duas colunas para boas práticas e limitações; abaixo, o painel atual do GitHub Actions (`docs/github_actions_metricas.png`) e os atrasos de 06/12.

**Roteiro de fala (~45 s)**
> "Começando pelo problema. A API de Dados Abertos da Câmara publica um volume enorme: em pouco mais de um mês foram 8.976 proposições. Quando exploramos os dados, descobrimos que cerca de 59% delas são tramitação interna, como pareceres e pedidos de adiamento. É ruído. O que importa para um tomador de decisão, por exemplo uma mudança tributária ou uma regra nova para plataformas digitais, fica escondido no meio disso. E havia dois riscos se resolvêssemos de forma ingênua: mandar tudo para um modelo de linguagem fica caro, e alertar tudo vira spam que ninguém lê. Nossa solução precisava atacar os dois."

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

**Sugestão visual:** duas colunas para boas práticas e limitações; abaixo, o painel atual do GitHub Actions (`docs/github_actions_metricas.png`) e os atrasos de 06/12.

**Roteiro de fala (~45 s)**
> "A arquitetura tem três blocos. Primeiro, coleta e carga: um ETL em Python pagina a API da Câmara e carrega um Star Schema no Supabase com UPSERT, ou seja, rodar de novo atualiza sem duplicar e sem apagar o trabalho da IA. Segundo, a camada de IA híbrida, que é o coração do FinOps: todas as ementas viram embeddings e são comparadas com 15 temas por similaridade de cosseno, o que é barato e determinístico. O modelo de linguagem, o gpt-4o-mini, só é chamado para os três temas críticos e gera um resumo de três linhas. E antes de rodar na base inteira, medimos com dez proposições: a projeção deu seis centavos, exatamente o gasto real. Terceiro, o n8n busca esses resumos, filtra apenas projetos de verdade, como PL, PEC e medida provisória, envia no Telegram e marca a proposição como notificada para nunca repetir."

---

## Slide 4 — Demo & Resultados Reais

**Título:** Resultados reais, custo de centavos
**Subtítulo:** 36+ dias de dados (29/10 a 04/12/2026) processados ponta a ponta

**Tópicos visuais**
- **Volume no DW**: 8.976 proposições · 2.290 votações · 170.038 despesas · 515 deputados · 21 partidos
- **Qualidade**: 0 duplicatas e 0 órfãos nas chaves estrangeiras (auditoria de 04/12)
- **Funil de IA**: 8.976 no DW → 8.900 classificadas (76 sem ementa) → 771 críticas com resumo → 115 elegíveis → 67 enviados; 48 alertas elegíveis do histórico suprimidos; fila atual vazia.
- **FinOps**: o LLM foi acionado em apenas **8,7%** das proposições (771 de 8.900)
- **Custo total de IA: US$ 0,06** (painel de gastos da OpenAI, 30/11 a 06/12, incluindo as execuções diárias) vs. meta de **US$ 0,50** (12%)
  - Carga histórica completa: US$ 0,051, com 326.335 tokens de embedding e 119.883 de entrada + 44.584 de saída no `gpt-4o-mini`

**Sugestão visual:** duas colunas para boas práticas e limitações; abaixo, o painel atual do GitHub Actions (`docs/github_actions_metricas.png`) e os atrasos de 06/12.
- **Funil** 8.976 → 8.900 → 771 → 115 e **barra de progresso** com o custo real contra a meta.
- **Print da OpenAI**: `docs/openai_gastos.png`, painel atualizado em 06/12/2026 com total de US$ 0,06 (`gpt-4o-mini`: US$ 0,05; embeddings: US$ 0,0087).
- **Print do Supabase**: `docs/supabase_contagens.png`, contagens atualizadas em 06/12; `notificados_telegram` = 716 (67 envios reais + 649 registros históricos marcados pelo `sql/05`).
- **Print do n8n**: `docs/n8n_execucoes_lista.png` (recorte de `docs/n8n_execucoes_agendadas.png`), execuções agendadas das 06h de 03 a 06/12, todas concluídas; em 06/12, 7 itens passaram pelas etapas de busca, envio e marcação.
- **GitHub Actions**: `docs/github_actions_execucoes.png` (captura identificada como `pipeline.png`) registra a lista de execuções; nela, os crons de 06/12 aparecem iniciados às 12h49 e 14h15. `docs/github_actions_metricas.png` mostra 8 execuções e 108 minutos no mês, duração média de 12min53s, espera média de 2s e 38% de falhas em trabalhos.
- **Print do Telegram**: `docs/telegram_alerta_0512.png`, alerta das 06h de 05/12 para o PL 6070/2026 (*Tecnologia e Inteligência Artificial*), com resumo e link da Câmara.

**Roteiro de fala (~45 s)**
> "Agora os resultados reais, direto do banco. São 8.976 proposições, quase 2.300 votações e 170 mil registros de despesas, sem duplicatas. A IA classificou 8.900 proposições, todas com ementa. Dessas, 771 caíram em temas críticos e receberam resumo; 115 são elegíveis a alerta, 67 já foram enviados e os 48 itens restantes do histórico foram suprimidos. A fila está vazia. O custo total de IA ficou em seis centavos de dólar. O n8n Cloud executou os alertas às seis da manhã de 03 a 06 de dezembro."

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
- **Atraso do GitHub Actions**: em 06/12, os crons previstos para 03h23 e 05h23 começaram às 12h49 e 14h15; o agendamento não garante início pontual. Avaliar disparo do pipeline via API do GitHub.

**Sugestão visual:** duas colunas para boas práticas e limitações; abaixo, o painel atual do GitHub Actions (`docs/github_actions_metricas.png`) e os atrasos de 06/12.
- **Métricas de operação**: 8 execuções e 108 minutos no mês, duração média de 12min53s, espera média na fila de 2s, 38% de falhas e 30 minutos em trabalhos com falha.
- **Atraso de agendamento**: a captura `docs/github_actions_execucoes.png` mostra os crons das 03h23 e 05h23 de 06/12 iniciados às 12h49 e 14h15.
- **Próximo passo**: avaliar disparo do pipeline via API do GitHub para melhorar a pontualidade.

**Roteiro de fala (~45 s)**
> "Sobre governança. Temos Git-flow, PR revisado, idempotência, credenciais protegidas e acesso de leitura para auditoria. Também deixamos claros os limites: a classificação acertou cerca de três em cada quatro temas na amostra; substitutivos podem chegar com ano zero; uma chave estrangeira desalinhada interrompeu a carga em 04/12 e foi corrigida. O painel do Actions mostra 8 execuções e 108 minutos no mês, com crons atrasados em 06/12. Vamos avaliar disparar o pipeline via API para melhorar a pontualidade."

---

## Slide 6 — Próximos Passos & Evolução para Produto

**Título:** Do MVP ao produto
**Subtítulo:** Mais precisão, operação contínua e entregas personalizadas

**Tópicos visuais**
1. **Precisão da IA**
   - Limiar mínimo de `similaridade_tema` = 0,40: **19 dos 115** alertas possíveis iriam para revisão (os de menor confiança)
   - Caso real: PL 5892/2026 (cigarros eletrônicos) caiu em Tecnologia e IA com similaridade **0,38**, por causa de "dispositivos eletrônicos". Já o PL 5988/2026 (algoritmos de redes sociais) teve **0,53**
   - Reforçar as âncoras semânticas dos temas (Educação e Trabalho aparecem pouco)
2. **Operação 100% em nuvem**
   - GitHub Actions roda `main.py` às 03h23, com reserva às 05h23, porque o GitHub atrasa crons na hora cheia (`.github/workflows/pipeline_diario.yml`)
   - n8n Cloud dispara os alertas às 06h (`n8n/workflow_alertas_telegram_cloud.json`)
   - Um único agendador ativo: desligar o n8n local depois de migrar os alertas para a nuvem
3. **Evolução funcional**
   - Resumo semanal executivo por e-mail com as 5 proposições mais relevantes
   - Alertas personalizados: cada cliente escolhe seus temas

> Base do limiar (05/12): nas 771 críticas, a similaridade vai de 0,26 a 0,74 (mediana 0,46); 152 ficam abaixo de 0,40. Entre as 115 elegíveis a alerta, 19 ficam abaixo de 0,40.

**Sugestão visual:** duas colunas para boas práticas e limitações; abaixo, o painel atual do GitHub Actions (`docs/github_actions_metricas.png`) e os atrasos de 06/12.

**Roteiro de fala (~45 s)**
> "Para fechar, os próximos passos. Primeiro, precisão: um limiar de 0,40 mandaria 19 dos 115 alertas possíveis para revisão. Segundo, operação contínua: o pipeline já está no GitHub Actions, mas os crons de 06/12 começaram várias horas depois do previsto. Vamos avaliar disparar o pipeline via API do GitHub e manter os alertas no n8n Cloud. Terceiro, produto: resumo semanal e alertas personalizados. Obrigado, e ficamos à disposição para perguntas."

---

## Checklist antes de apresentar
- [x] Prints atuais dos volumes do Supabase, métricas do Actions, gastos da OpenAI, execuções do n8n e alerta do Telegram inseridos no roteiro e no pitch.
- [x] Evidências atuais da OpenAI, do Supabase, do n8n, do Telegram e do GitHub Actions refletidas no pitch.
- [x] Números do README, roteiro e slides alinhados com a auditoria de 06/12/2026 (`sql/04_auditoria_etapa5.sql`).
- [x] Evidências atuais do Supabase, da OpenAI, do n8n, do Telegram e das métricas do GitHub Actions incluídas nas documentações.
- [ ] Se o banco mudar até o dia da apresentação, atualizar os números em `docs/gerar_pitch_pptx.py` e rodar `python docs/gerar_pitch_pptx.py` de novo.
