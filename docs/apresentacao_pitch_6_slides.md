# 🧭 Bússola Pública — Apresentação Executiva (Pitch em 6 slides)

> **Duração estimada:** ~4,5 minutos (≈ 45 s por slide).
> **Fonte dos números:** auditoria de fechamento da Etapa 5 em 05/12/2026, após o alerta das 06h e a carga manual das 08h47 (`sql/04_auditoria_etapa5.sql`, dados de 29/10 a 04/12, iguais aos do `README.md`), painel de gastos da OpenAI (29/11 a 05/12/2026) e log da execução completa de `src/ia_classificacao.py` (tokens). Nenhuma métrica foi estimada.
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

**Sugestão visual:** capa com o nome do projeto, faixa com os 6 integrantes e 3 "cartões" de KPI em destaque.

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

**Sugestão visual:** gráfico de barras com a distribuição das 8.900 proposições por tema, destacando a barra "Tramitação e Procedimentos Internos" (ruído) e as 3 barras críticas.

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

**Sugestão visual:** diagrama de fluxo da esquerda para a direita: API Câmara → ETL Python (Bronze/Silver) → Supabase Star Schema → Embeddings + cosseno → [crítico?] → gpt-4o-mini → n8n → Telegram, com as setas de retorno ao banco (gravação de tema/resumo e `UPDATE notificado_telegram = TRUE`), no mesmo fluxo do diagrama Mermaid do `README.md`.

**Roteiro de fala (~45 s)**
> "A arquitetura tem três blocos. Primeiro, coleta e carga: um ETL em Python pagina a API da Câmara e carrega um Star Schema no Supabase com UPSERT, ou seja, rodar de novo atualiza sem duplicar e sem apagar o trabalho da IA. Segundo, a camada de IA híbrida, que é o coração do FinOps: todas as ementas viram embeddings e são comparadas com 15 temas por similaridade de cosseno, o que é barato e determinístico. O modelo de linguagem, o gpt-4o-mini, só é chamado para os três temas críticos e gera um resumo de três linhas. E antes de rodar na base inteira, medimos com dez proposições: a projeção deu seis centavos, exatamente o gasto real. Terceiro, o n8n busca esses resumos, filtra apenas projetos de verdade, como PL, PEC e medida provisória, envia no Telegram e marca a proposição como notificada para nunca repetir."

---

## Slide 4 — Demo & Resultados Reais

**Título:** Resultados reais, custo de centavos
**Subtítulo:** 36+ dias de dados (29/10 a 04/12/2026) processados ponta a ponta

**Tópicos visuais**
- **Volume no DW**: 8.976 proposições · 2.290 votações · 170.038 despesas · 515 deputados · 21 partidos
- **Qualidade**: 0 duplicatas e 0 órfãos nas chaves estrangeiras (auditoria de 04/12)
- **Funil de IA**: 8.976 no DW → 8.900 classificadas (76 sem ementa na API) → 771 críticas com resumo → 115 elegíveis a alerta (PL, PLP, PEC, MPV) → 60 enviados (10 por execução; 06h todo dia desde 03/12) · 48 do histórico marcados como notificados (anti-spam) · 7 novos na fila
- **FinOps**: o LLM foi acionado em apenas **8,7%** das proposições (771 de 8.900)
- **Custo total de IA: US$ 0,06** (painel de gastos da OpenAI, 29/11 a 05/12, incluindo as execuções diárias) vs. meta de **US$ 0,50** (12%)
  - Carga histórica completa: US$ 0,051, com 326.335 tokens de embedding e 119.883 de entrada + 44.584 de saída no `gpt-4o-mini`

**Sugestão visual (evidências)**
- **Funil** 8.976 → 8.900 → 771 → 115 e **barra de progresso** com o custo real contra a meta.
- **Print da OpenAI**: `docs/openai_gastos.png`, o gráfico de gastos de 29/11 a 05/12 (US$ 0,06), recortado sem o menu lateral, os filtros e o limite da organização.
- **Print do Supabase**: `docs/supabase_contagens.png`, a grade de resultados da consulta de volumes em 05/12, depois da carga manual, com os mesmos números do funil. `notificados_telegram` = 709 soma os 60 envios reais (com `notificado_em`) e os 649 do histórico marcados pelo `sql/05` (sem `notificado_em`).
- **Print do n8n**: `docs/n8n_execucoes_lista.png` (recorte de `docs/n8n_execucoes_agendadas.png`), a lista de execuções do n8n com as execuções agendadas das 06:00 de 03, 04 e 05/12, todas concluídas, com 10 itens passando por *Buscar alertas pendentes → Enviar alerta no Telegram → Marcar como notificada*. O print do teste manual (`docs/n8n_execucao_sucesso.jpg`) fica no README.
- **Print do GitHub Actions** (no README): `docs/github_actions_execucoes.png`, as execuções do *Pipeline diário* em 04/12, a manual e a agendada, ambas concluídas.
- **Print do Telegram**: `docs/telegram_alerta.png`, o grupo **Bússola Pública - Alertas** com o alerta das 06:00 do PL 5892/2026 (*Tecnologia e Inteligência Artificial*), com tema, resumo de 3 linhas e link da Câmara. Evidência extra no README: `docs/telegram_alerta_0512.png`, alerta do PL 6070/2026 recebido às 06:00 de 05/12.

**Roteiro de fala (~45 s)**
> "Agora os resultados reais, direto do banco. São 8.976 proposições, quase 2.300 votações e 170 mil registros de despesas, sem nenhuma duplicata. A IA classificou 8.900 proposições, todas as que têm ementa. Dessas, 771 caíram em temas críticos e receberam resumo, e 115 são projetos que viram alerta; 60 já foram enviados, dez por vez, e o agendamento das seis da manhã roda todo dia desde 3 de dezembro. O histórico anterior a primeiro de dezembro foi marcado como já notificado, para não virar spam: só proposições novas entram na fila. Repare no funil: o modelo caro foi usado em menos de 9% dos itens. Por isso o custo total de IA foi de seis centavos de dólar, contra uma meta de cinquenta, e o painel da própria OpenAI confirma esse valor já contando as execuções diárias. Abaixo, as execuções agendadas do n8n, todo dia às seis, e um alerta real que chegou às seis da manhã no grupo, sobre o PL 5892, de cigarros eletrônicos."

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
- **n8n local** depende do computador ligado às 06h

**Sugestão visual:** duas colunas "✅ Boas práticas" × "⚠️ Limitação conhecida → mitigação" e, abaixo, o print `docs/supabase_amostra_resumos.png` com as 5 proposições mais recentes que tinham resumo em 05/12, logo após o alerta das 06h. Ele mostra, com dados reais:
- **Filtro de relevância**: PDL e SBT são críticas e têm resumo, mas ficam fora dos alertas (`notificado_telegram = false`); a MPV 1404/2026 e o PL 6098/2026 foram enviados no alerta das 06h de 05/12 (`true`).
- **Limitação real**: os substitutivos SBT aparecem como "1/0" (`numero = 1`, `ano = 0`).
- **Confiança**: similaridades entre 0,37 e 0,48, o que justifica o limiar mínimo proposto no slide 6.

**Roteiro de fala (~45 s)**
> "Sobre governança. Trabalhamos com Git-flow: ninguém commita direto na main, tudo passa por pull request revisado. Cada camada do pipeline é idempotente, então podemos rodar quantas vezes quisermos sem duplicar dado, sem pagar a IA duas vezes e sem repetir alerta. Credenciais ficam fora do repositório, e o acesso para avaliação é feito por um usuário somente leitura, o bussola_reader. Também queremos ser transparentes sobre o que não está perfeito: em uma amostra manual, cerca de três em cada quatro temas estavam corretos; substitutivos chegam da API sem número, como o SBT 1/0 que aparece neste print do banco; uma divergência entre o banco e os scripts SQL chegou a parar a carga do dia 4 e já foi corrigida com um script versionado que roda a cada carga; e a versão local do n8n depende de um computador ligado. O mesmo print mostra o filtro funcionando: das cinco proposições mais recentes, só a MPV e o PL viraram alerta, e já foram enviados às seis da manhã."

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

**Sugestão visual:** roadmap horizontal em 3 colunas (Curto prazo: precisão · Médio: nuvem contínua · Produto: personalização), fechando com o call-to-action. Na coluna de precisão, o contraste 0,38 × 0,53 em destaque.

**Roteiro de fala (~45 s)**
> "Para fechar, os próximos passos. Primeiro, precisão, e os dados já mostram o caminho: o PL 5892, sobre cigarros eletrônicos, entrou em Tecnologia por causa da expressão 'dispositivos eletrônicos', com similaridade de 0,38; já o PL 5988, sobre algoritmos de redes sociais, teve 0,53. Um limiar mínimo de 0,40 mandaria para revisão 19 dos 115 alertas, justamente os de menor confiança. Segundo, operação contínua: o pipeline já roda todo dia no GitHub Actions e o workflow do n8n Cloud está versionado; falta desligar a versão local. Terceiro, produto: resumo semanal por e-mail com as cinco proposições mais relevantes e alertas personalizados por cliente. Obrigado, e ficamos à disposição para perguntas."

---

## Checklist antes de apresentar
- [x] Prints do Supabase inseridos (slide 4: volumes; slide 5: amostra de resumos). Recortes salvos só com a grade de resultados.
- [x] Prints da OpenAI (gastos) e do grupo do Telegram inseridos no slide 4.
- [x] Números do `README.md` e dos slides alinhados com o banco em 05/12/2026, após o alerta das 06h (`sql/04_auditoria_etapa5.sql`).
- [x] Prints do Supabase, da OpenAI, do n8n e do Telegram atualizados em 05/12.
- [ ] Se o banco mudar até o dia da apresentação, atualizar os números em `docs/gerar_pitch_pptx.py` e rodar `python docs/gerar_pitch_pptx.py` de novo.
