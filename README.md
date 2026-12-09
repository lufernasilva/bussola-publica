# 🧭 Bússola Pública — Inteligência Legislativa Automatizada

Pipeline completo de **Engenharia de Dados**, **Inteligência Artificial Híbrida (FinOps)** e **Automação** para monitoramento ativo da Câmara dos Deputados, desenvolvido pelo squad do programa de **Pós-Graduação em Engenharia de Dados, IA Generativa e Automação (XPeriun)**.

> **Em números (40+ dias de dados, 29/10 a 08/12/2026):** 9.559 proposições, 2.404 votações e 171.148 despesas no Supabase · 9.482 proposições classificadas por IA · 827 resumos executivos gerados · 78 alertas enviados no Telegram (até 10 por execução, às 06h, de 03 a 09/12) · **custo total de IA US$ 0,06** (12% da meta de US$ 0,50), confirmado no painel de gastos da OpenAI.

> **Status: projeto encerrado em 09/12/2026.** Depois do último alerta (09/12 às 06h), o workflow do n8n Cloud foi despublicado e o *Pipeline diário* foi desativado no GitHub Actions, para não haver mais consumo da API da OpenAI. O banco continua disponível para consulta (usuário `bussola_reader`). Para religar, veja a seção 5 de "Como Rodar".

---

## 🎯 Problema de Negócio

Centenas de proposições legislativas, votações e registros de despesas parlamentares são publicados semanalmente na API de Dados Abertos da Câmara dos Deputados. Acompanhar manualmente o que impacta setores críticos — como **Tributário e Fiscal**, **Tecnologia e Inteligência Artificial** e **Saúde Pública** — é lento, oneroso e sujeito a pontos cegos.

O **Bússola Pública** resolve esse gargalo automatizando:
1. A coleta incremental e padronizada dos dados legislativos.
2. A modelagem dimensional em Data Warehouse (Star Schema).
3. A classificação temática universal via embeddings e sumarização executiva seletiva por IA.
4. O disparo de alertas idempotentes, todo dia às 06h, via **Telegram**.

---

## 🛠️ Stack Tecnológica

* **Fonte de Dados:** API de Dados Abertos da Câmara dos Deputados (`/proposicoes`, `/deputados`, `/partidos`, `/votacoes`, `/despesas`).
* **Linguagem & ETL:** Python 3.10+ (`requests`, `pandas`, `psycopg2-binary`, `numpy`, `python-dotenv`).
* **Data Warehouse:** PostgreSQL hospedado no **Supabase** (modelagem Star Schema com `UPSERT` idempotente).
* **Camada de IA & FinOps:** OpenAI API (`text-embedding-3-small` para 100% das proposições + `gpt-4o-mini` acionado seletivamente apenas para temas críticos).
* **Orquestração & Alertas:** **n8n** (self-hosted, Node.js 22) com agendamento diário, controle de idempotência (`notificado_telegram`) e bot integrado ao **Telegram** (`@bussola_publica_alerta_bot` no grupo **Bússola Pública - Alertas**).

---

## 🏗️ Arquitetura da Solução

```mermaid
flowchart LR
    S[n8n: todo dia às 06h] -->|Execute Command: python main.py| A
    A[API Câmara dos Deputados] -->|Etapa 1: Python, paginação + retry| B[(data/raw + data/silver)]
    B -->|Etapa 2: Pandas + UPSERT| F[(Supabase PostgreSQL - Star Schema)]
    F -->|Etapa 3: proposições sem tema| D[text-embedding-3-small + cosseno vs 15 temas]
    D -->|tema_ia, similaridade, is_tema_critico| F
    D -->|Tema crítico?| E[gpt-4o-mini: resumo de 3 linhas]
    E -->|resumo_executivo| F
    F -->|Etapa 4: SELECT críticos não notificados| G[n8n: até 10 alertas]
    G -->|Mensagem formatada| H[Bot Telegram]
    G -->|UPDATE notificado_telegram = TRUE| F
```

---

## 📂 Estrutura do Repositório

```text
bussola-publica/
├── data/
│   ├── sample/                  # Amostras leves (.json) para testes locais sem sobrecarregar APIs
│   └── silver/                  # Dados padronizados consumidos na carga incremental do DW (gitignored)
├── docs/
│   ├── n8n_execucao_sucesso.jpg # Evidência: execução bem-sucedida do workflow n8n (teste manual)
│   ├── n8n_execucoes_*.png      # Evidência: execuções agendadas das 06h (tela inteira e recorte da lista para o pitch)
│   ├── github_actions_*.png     # Evidência: execuções e métricas do pipeline diário no GitHub Actions
│   ├── supabase_*.png, openai_gastos.png, telegram_alerta*.png  # Evidências: banco, custo e alertas
│   ├── apresentacao_pitch_6_slides.md  # Roteiro do pitch executivo (6 slides)
│   ├── Bussola_Publica_Pitch.pptx      # Apresentação pronta (gerada por gerar_pitch_pptx.py)
│   └── gerar_pitch_pptx.py             # Gera o .pptx com python-pptx
├── .github/workflows/
│   └── pipeline_diario.yml      # GitHub Actions: roda main.py às 03h23, com reserva às 05h23 (desativado em 09/12)
├── n8n/
│   ├── workflow_alertas_telegram.json  # Workflow exportado (agendamento 06h + alertas)
│   ├── workflow_alertas_telegram_cloud.json  # Versão para n8n Cloud: só os alertas das 06h
│   └── iniciar_n8n.ps1                 # Inicia o n8n local já configurado para o projeto
├── notebooks/                   # Notebooks exploratórios e de padronização (ETL)
│   ├── 01_extracao_api_camara.ipynb
│   └── 02_padronizacao.ipynb
├── sql/                         # Scripts DDL e migrations incrementais do Supabase
│   ├── 00_fase0_init.sql        # Schema base (Fase 0)
│   ├── 01_etapa2_supabase.sql   # Expansão DW (dim_tempo, fato_votacoes, fato_despesas, colunas de IA e alertas)
│   ├── 02_bussola_reader.sql    # Usuário somente leitura para avaliação (permissões, RLS e limites)
│   ├── 03_alinhar_ddl.sql       # Alinha os scripts ao banco real (aplicado pela própria carga)
│   ├── 04_auditoria_etapa5.sql  # Consultas de auditoria da Etapa 5 (só SELECT; roda com o bussola_reader)
│   └── 05_anti_spam_legado.sql  # Marca o histórico anterior a 01/12 como notificado (anti-spam)
├── src/
│   ├── etl_camara.py            # Etapa 1: extração e padronização da API da Câmara
│   ├── carga_supabase.py        # Etapa 2: carga incremental com UPSERT a partir de data/silver/
│   └── ia_classificacao.py      # Etapa 3: classificação por embeddings + resumo executivo + log de custo
├── main.py                      # Orquestrador: Etapa 1 → Etapa 2 → Etapa 3 (chamado pelo n8n às 06h)
├── .env.example                 # Modelo de variáveis de ambiente
├── .gitignore                   # Bloqueio de segredos (.env), caches e ambientes virtuais
├── MANUAL_SQUAD.md              # Guia operacional, Git-flow e plano de 14 dias
├── README.md                    # Visão geral, arquitetura, execução e métricas do projeto
└── requirements.txt             # Dependências Python do projeto
```

---

## 🗄️ Modelo de Dados (Star Schema — Supabase / PostgreSQL)

### 📐 Tabelas Dimensão
* **`dim_partidos`**: `id_partido` (PK), `sigla`, `nome`, `status`, `atualizado_em`.
* **`dim_deputados`**: `id_deputado` (PK), `nome`, `sigla_partido`, `sigla_uf`, `url_foto`, `email`, `atualizado_em`.
* **`dim_tempo`**: `data_id` (PK), `ano`, `mes`, `dia`, `trimestre`, `dia_semana`.

### 📊 Tabelas Fato
* **`fato_proposicoes`**: `id_proposicao` (PK), `sigla_tipo`, `numero`, `ano`, `ementa`, `data_apresentacao`, `uri`, `tema_ia` (`VARCHAR(120)`), `similaridade_tema`, `is_tema_critico`, `resumo_executivo`, `notificado_telegram` (`BOOLEAN DEFAULT FALSE`), `notificado_em`.
* **`fato_votacoes`**: `id_votacao` (PK), `id_proposicao`, `data_votacao` (FK `dim_tempo`), `descricao`, `aprovacao`.
* **`fato_despesas`**: `id_despesa` (PK, hash MD5), `cod_documento`, `id_deputado` (FK), `ano`, `mes`, `tipo_despesa`, `valor_documento`, `valor_glosa`, `valor_liquido`, `data_documento` (FK `dim_tempo`), `nome_fornecedor`, `cnpj_cpf_fornecedor`, `url_documento`.

### 🤖 Colunas preenchidas pela IA e pela automação (`fato_proposicoes`)
| Coluna | Quem preenche | Significado |
| :--- | :--- | :--- |
| `tema_ia` | Etapa 3 (embeddings) | Tema mais parecido com a ementa, entre os 15 temas de referência. |
| `similaridade_tema` | Etapa 3 | Similaridade de cosseno entre a ementa e o tema escolhido (0 a 1). |
| `is_tema_critico` | Etapa 3 | `TRUE` se o tema é Tributário e Fiscal, Tecnologia e IA ou Saúde Pública. |
| `resumo_executivo` | Etapa 3 (`gpt-4o-mini`) | Resumo de 3 linhas, gerado **só** para proposições críticas. |
| `notificado_telegram` / `notificado_em` | Etapa 4 (n8n) | Marca o alerta como enviado, para nunca repetir. |

---

## 🚀 Como Rodar o Projeto Localmente

### 1️⃣ Pré-requisitos
* **Python 3.10+** e **Git** instalados.
* **Node.js 22** (para o n8n; versões mais novas, como a 26, ainda não têm binários prontos de dependências do n8n).
* Acesso ao projeto **Supabase** (ou PostgreSQL compatível) com os scripts DDL da pasta `sql/` aplicados.
* Chave da **OpenAI API** (Etapa 3) e bot do **Telegram** (`@bussola_publica_alerta_bot`) configurado no grupo **Bússola Pública - Alertas** (ID do grupo no `TELEGRAM_CHAT_ID` do `.env`).

### 2️⃣ Instalação e Configuração
```bash
# 1. Clone o repositório
git clone https://github.com/lufernasilva/bussola-publica.git
cd bussola-publica

# 2. Crie e ative o ambiente virtual
python -m venv .venv
# Windows (PowerShell/CMD):
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Configure as variáveis de ambiente
cp .env.example .env
```
Edite o arquivo `.env` com suas credenciais reais (`DATABASE_URL`, `OPENAI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`).

> **Como descobrir o `TELEGRAM_CHAT_ID` de um grupo:** adicione o bot ao grupo, mencione `@bussola_publica_alerta_bot` em uma mensagem e abra `https://api.telegram.org/bot<SEU_TOKEN>/getUpdates`; o ID negativo do supergrupo está em `message.chat.id` (começa com `-100`).

### 3️⃣ Inicialização do Banco de Dados
Execute os scripts da pasta `sql/` em ordem numérica no **SQL Editor** do Supabase (`00_fase0_init.sql`, `01_etapa2_supabase.sql`, `02_bussola_reader.sql` e `03_alinhar_ddl.sql`; o `01` e o `03` também são aplicados automaticamente a cada carga; o `04` é só de consulta, para auditar a entrega; o `05` marca o histórico como já notificado e só deve rodar depois da carga histórica) para criar as tabelas dimensão, tabelas fato, colunas de IA/alertas e o usuário somente leitura. Depois de rodar o `02`, defina a senha do `bussola_reader` direto no SQL Editor (`ALTER ROLE bussola_reader PASSWORD '...';`): ela não fica versionada no script.

### 4️⃣ Execução do Pipeline (Etapas 1 a 3)
```bash
# Pipeline completo: extração da API → carga UPSERT no Supabase → classificação e resumo com IA
python main.py

# Só a carga UPSERT no Supabase (a partir de data/silver/):
python src/carga_supabase.py

# Só a Etapa 3 (IA). Processa apenas o que ainda não foi classificado/resumido.
python src/ia_classificacao.py --amostra-teste           # mede 10 e projeta o custo para 1.000 e para a base, NÃO grava
python src/ia_classificacao.py --limite 10 --simulacao   # testa com 10, chama a IA mas NÃO grava
python src/ia_classificacao.py --limite 10               # classifica e grava 10
python src/ia_classificacao.py --sem-resumo              # só classifica, sem chamar o gpt-4o-mini
python src/ia_classificacao.py                           # processa tudo o que está pendente
```
Ao final, o script mostra quantos itens foram processados, os tokens gastos e o custo estimado em dólares.

### 5️⃣ Automação na nuvem: GitHub Actions + n8n Cloud (Etapa 4)
Nesta opção, nada depende de um computador ligado:

* **Pipeline (Etapas 1 a 3):** o [`.github/workflows/pipeline_diario.yml`](./.github/workflows/pipeline_diario.yml) roda `python main.py` às **03h23**, com uma reserva às **05h23** (horário de Brasília), nos servidores do GitHub. O minuto quebrado e a reserva existem porque o GitHub atrasa ou descarta agendamentos em horários de pico; rodar duas vezes é seguro, porque o `UPSERT` não duplica e a IA só processa o que ainda não foi classificado. **Desligado em 09/12/2026, no encerramento do projeto**: o bloco `schedule` está comentado no workflow e o workflow foi desativado na interface do GitHub. Para religar, descomente o `schedule` e use **Actions → Pipeline diário → Enable workflow**.
  1. Em **Settings → Secrets and variables → Actions**, cadastre os secrets `DATABASE_URL` e `OPENAI_API_KEY`.
  2. Em **Actions → Pipeline diário → Run workflow**, rode uma vez manualmente para testar.

  ![Execuções do Pipeline diário no GitHub Actions](./docs/github_actions_execucoes.png)

  *Histórico final: 9 execuções concluídas, de 04 a 08/12. As agendadas (#6 a #11) começaram entre 12h49 e 18h59, de 9 a 13 horas depois das 03h23 e 05h23 previstas; a última carga foi a #11, de 08/12 às 17h38.*

  ![Métricas do GitHub Actions em dezembro: 12 execuções e 177 minutos](./docs/github_actions_metricas.png)
  *O painel de dezembro conta 12 execuções e 177 minutos, com duração média de 14 min 13 s e espera média de 2 s na fila. A taxa de falha de 25% (30 minutos) corresponde às 3 execuções que falharam nos ajustes de 03 e 04/12 e foram apagadas do histórico; as 9 seguintes deram certo.*

* **Alertas (Etapa 4):** o n8n Cloud não tem o nó *Execute Command*, então usa um workflow próprio, sem o passo do Python.
  1. Importe [`n8n/workflow_alertas_telegram_cloud.json`](./n8n/workflow_alertas_telegram_cloud.json) (*Workflows → Import from file*).
  2. Crie as credenciais **Postgres** e **Telegram API** como descrito abaixo e selecione-as nos nós.
  3. No nó **Enviar alerta no Telegram**, preencha o `Chat ID` com o mesmo valor do `TELEGRAM_CHAT_ID` do `.env` (o n8n Cloud não lê variáveis de ambiente).
  4. Teste pelo gatilho **"Testar só os alertas"** e clique em **Publish** para ativar o envio das 06h.

> Use **só uma** das opções (nuvem ou n8n local) com o agendamento ativo, para o pipeline e os alertas não rodarem em dobro.

### 6️⃣ Alternativa: n8n local (Etapa 4)
```powershell
# 1. Instale o n8n (uma vez)
npm install -g n8n

# 2. Inicie o n8n já configurado para o projeto (deixe a janela aberta)
powershell -ExecutionPolicy Bypass -File .\n8n\iniciar_n8n.ps1
```
O script [`n8n/iniciar_n8n.ps1`](./n8n/iniciar_n8n.ps1) define o fuso de Brasília, habilita o nó *Execute Command* (desligado por padrão no n8n 2.x), lê o `TELEGRAM_CHAT_ID` do `.env` e força IPv4 (sem isso, redes sem IPv6 não alcançam a API do Telegram).

Depois, em `http://localhost:5678`:
1. Crie a conta de administrador local.
2. Importe [`n8n/workflow_alertas_telegram.json`](./n8n/workflow_alertas_telegram.json) (*Workflows → Import from file*).
3. Crie as credenciais:
   * **Postgres** (`Supabase Bússola`): host, usuário (`postgres.<ref-do-projeto>`), senha e porta `6543` do `DATABASE_URL`; ative **Ignore SSL Issues** (o pooler do Supabase usa certificado próprio).
   * **Telegram API** (`Telegram Bússola Bot`): o `TELEGRAM_BOT_TOKEN` do `@bussola_publica_alerta_bot`.
4. Selecione as credenciais nos nós, teste pelo gatilho **"Testar só os alertas"** e clique em **Publish** para ativar o agendamento das 06h.

---

## 🧠 Decisões Técnicas & Camada de IA Híbrida (FinOps)

1. **Classificação temática universal por embeddings (`text-embedding-3-small`)**: cada ementa vira um vetor e é comparada, por similaridade de cosseno, com o vetor de cada um dos 15 temas; o mais parecido vira o `tema_ia`. Escolhemos embeddings em vez de pedir a classificação a um LLM porque o custo é dezenas de vezes menor (o LLM precisaria receber a lista de temas a cada chamada), o resultado é determinístico (mesma ementa → mesmo tema) e a similaridade fica salva como medida de confiança.
2. **Temas descritos por palavras-chave, não só pelo nome**: o vetor de cada tema é gerado a partir de uma descrição com termos típicos (ex.: Tributário → "ICMS, IPI, reforma tributária, isenção, alíquota…"). Isso aproxima o tema do vocabulário real das ementas.
3. **Tema "Tramitação e Procedimentos Internos"**: ao explorar os dados, vimos que ~58% das proposições (5.508 de 9.482) são atos internos (pareceres, requerimentos de adiamento, votações nominais). Criar um tema para eles evita que esse ruído caia em temas críticos e gere alertas inúteis.
4. **Resumo executivo seletivo (`gpt-4o-mini`)**: só proposições de **tema crítico** (`Tributário e Fiscal`, `Tecnologia e Inteligência Artificial`, `Saúde Pública`) chamam o LLM. Foram 827 resumos em vez de 9.482 (o LLM foi acionado em ~9% das proposições), mantendo o custo bem abaixo da meta de **US$ 0,50**.
5. **Idempotência e FinOps na Etapa 3**: o script só busca linhas com `tema_ia IS NULL` (classificação) e `resumo_executivo IS NULL` (resumo), e grava em lotes de 100 com `commit` a cada lote. Se cair no meio, o que já foi pago fica salvo e nunca é reprocessado. A opção `--simulacao` permitiu testar com 10 e 60 proposições antes de rodar a base inteira; a opção `--amostra-teste` repete esse teste a qualquer momento e já imprime a projeção de custo (ver "Teste com 10 antes de escalar", em Métricas & FinOps).
6. **Alertas só do que interessa ao cliente**: o n8n envia apenas proposições críticas com resumo dos tipos **PL, PLP, PEC e MPV** (126 das 827 críticas), no máximo 10 por dia. Emendas e substitutivos ficam no banco, mas não poluem o Telegram.
7. **Idempotência nativa no banco (`notificado_telegram`)**: o n8n consulta só `is_tema_critico = TRUE AND notificado_telegram = FALSE` e marca a flag logo após cada envio, impedindo alertas duplicados.
8. **Anti-spam do histórico**: as proposições críticas anteriores a 01/12 (os primeiros alertas saíram na noite de 30/11) foram marcadas como notificadas sem data de envio ([`sql/05_anti_spam_legado.sql`](./sql/05_anti_spam_legado.sql)). Assim o Telegram só recebe proposições novas, e `notificado_em` separa o que foi enviado de verdade (preenchido) do legado suprimido (vazio).
9. **Carga incremental (`UPSERT`)**: `ON CONFLICT` no PostgreSQL atualiza os dados da API sem tocar nas colunas de IA e de notificação, preservando o trabalho já feito.
10. **n8n self-hosted em vez de n8n Cloud**: o n8n local consegue rodar o pipeline Python inteiro (nó *Execute Command*) e é gratuito; o n8n Cloud não executa scripts locais e o teste grátis dura 14 dias. A contrapartida é que o computador precisa estar ligado às 06h.

### 🏷️ Temas de referência
| Tema | Crítico? | Proposições |
| :--- | :---: | ---: |
| Tramitação e Procedimentos Internos | | 5.508 |
| Comunicação e Radiodifusão | | 1.007 |
| **Tributário e Fiscal** | ✅ | 539 |
| Direitos Sociais e Assistência | | 435 |
| Segurança Pública e Justiça | | 398 |
| Transporte, Cidades e Infraestrutura | | 245 |
| Administração Pública e Política | | 222 |
| Cultura, Esporte e Homenagens | | 192 |
| **Saúde Pública** | ✅ | 181 |
| Agropecuária | | 164 |
| Economia, Finanças e Consumidor | | 153 |
| Meio Ambiente e Energia | | 128 |
| **Tecnologia e Inteligência Artificial** | ✅ | 107 |
| Trabalho e Previdência | | 103 |
| Educação | | 100 |

*Contagens finais de 09/12/2026.*

### 💬 Prompt Utilizado no Resumo Executivo (`gpt-4o-mini`)
> *"Você é um analista legislativo sênior. Resuma a proposição legislativa abaixo em exatamente 3 linhas curtas, em linguagem clara e objetiva para um tomador de decisão executivo, destacando o objetivo principal e o possível impacto prático. Escreva cada linha separada por uma quebra de linha. Use apenas as informações fornecidas; não invente números, datas ou efeitos que não estejam no texto."*

A mensagem do usuário enviada junto é: `Tipo: <sigla> <número>/<ano>` + `Ementa: <ementa>`. Parâmetros: `temperature=0.2` (respostas estáveis) e `max_tokens=150`. As duas últimas frases do prompt foram adicionadas após os testes: sem elas, o modelo às vezes juntava tudo em um parágrafo e "inventava" impactos genéricos.

### 📲 Exemplo de alerta no Telegram
```text
🚨 Bússola Pública — Tecnologia e Inteligência Artificial
PL 5988/2026 · apresentada em 26/11/2026

O PL 5988/2026 propõe a alteração do Marco Civil da Internet para garantir aos usuários o direito de escolher os algoritmos das redes sociais e plataformas digitais.
O objetivo é aumentar a transparência e o controle dos usuários sobre o conteúdo que recebem.
Essa mudança pode impactar a forma como as plataformas operam, promovendo uma experiência mais personalizada e consciente para os usuários.

🔗 https://www.camara.leg.br/proposicoesWeb/fichadetramitacao?idProposicao=2660090
```

Alerta real recebido no grupo às 06:00 de 05/12/2026:

<img src="./docs/telegram_alerta_0512.png" alt="Alerta do PL 6070/2026 no grupo do Telegram" width="320">

A captura atual do Supabase lista cinco proposições recentes com `notificado_telegram = true`:

![Últimas proposições enviadas no Telegram (Supabase)](./docs/supabase_alertas_enviados.png)

### ⚙️ Workflow n8n

![Execuções agendadas do workflow no n8n, todo dia às 06h](./docs/n8n_execucoes_agendadas.png)

*Execuções agendadas no n8n Cloud: todo dia às 06:00, de 03 a 09/12, todas concluídas. Itens enviados: 10 por dia de 03 a 05/12, 7 em 06/12, nenhum em 07/12 (fila vazia), 1 em 08/12 e 10 em 09/12. As duas execuções de 02/12 à noite foram testes na configuração do n8n Cloud. O workflow foi despublicado em 09/12, depois do último alerta. Abaixo, o teste manual que validou o fluxo.*

![Execução bem-sucedida do workflow no n8n](./docs/n8n_execucao_sucesso.jpg)

`Todo dia às 06h` → `Rodar pipeline (coleta + carga + IA)` → `Buscar alertas pendentes` → `Enviar alerta no Telegram` → `Marcar como notificada`. O gatilho manual `Testar só os alertas` pula a coleta e dispara direto a busca de alertas.

---

## 👥 Organização do Squad (6 Integrantes)

O desenvolvimento segue um roadmap de **14 dias** dividido em 4 frentes paralelizáveis (detalhes completos no [`MANUAL_SQUAD.md`](./MANUAL_SQUAD.md)):

| Papel | Responsáveis | Escopo Principal |
| :--- | :--- | :--- |
| **Integrante 1 — Tech Lead / Governança** | **Luiz Fernando** | Setup Fase 0 (Supabase, OpenAI, GitHub), revisões de PRs, apoio transversal e consolidação final (`README.md`, evidências e validação read-only). |
| **Integrantes 2 e 3 — Engenharia de Dados (ETL & DW)** | **João Marcelo** *(Integrante 2)*<br>**Robson** *(Integrante 3)* | **Etapa 1:** Extração da API da Câmara, paginação e padronização (`notebooks/` e `src/etl_camara.py`).<br>**Etapa 2:** Expansão do DDL (`sql/01_etapa2_supabase.sql`), carga `UPSERT` a partir de `data/silver/` (`src/carga_supabase.py`), orquestrador `main.py` e usuário read-only (`bussola_reader` criado). |
| **Integrantes 4 e 5 — IA & FinOps** | **Rayanne** *(Integrante 4)*<br>**Leonardo** *(Integrante 5)* | **Etapa 3:** `src/ia_classificacao.py` — embeddings (`text-embedding-3-small`) com 15 temas, resumos executivos (`gpt-4o-mini`) só para temas críticos, idempotência e log de tokens/custo. |
| **Integrante 6 — Automação & Alertas** | **Camila** *(Integrante 6)* | **Etapa 4:** n8n self-hosted (`n8n/`), bot `@bussola_publica_alerta_bot` no grupo **Bússola Pública - Alertas**, agendamento diário 06h e idempotência via `notificado_telegram`. |

### 🎯 Divisão da Etapa 5 (Carga Histórica & Entrega Final)

| Subtarefa da Etapa 5 | Responsáveis | O que entregam na prática | Resultado (auditoria final de 09/12/2026) |
| :--- | :--- | :--- | :--- |
| **5.1. Carga Histórica (30+ dias)** | **João Marcelo** & **Robson** | Executam o pipeline retroativo para 30+ dias, conferem volume, integridade referencial e ausência de duplicatas no Supabase. | ✅ 40+ dias (29/10 a 08/12) · 9.559 proposições, 2.404 votações, 171.148 despesas · 0 duplicatas · 0 órfãos nas chaves estrangeiras. |
| **5.2. Processamento IA em Lote & Auditoria FinOps** | **Rayanne** & **Leonardo** | Rodam a classificação (`text-embedding-3-small`) e os resumos seletivos (`gpt-4o-mini`) sobre todo o histórico carregado, consolidando o relatório final de tokens e custo total (validando a meta < US$ 0,50). | ✅ 100% do histórico com ementa classificado (0 pendentes) · 827 resumos (0 pendentes) · US$ 0,06 no total (painel da OpenAI). |
| **5.3. Agendamento Ativo & Teste Ponta a Ponta** | **Camila** | Ativa o agendamento recorrente no n8n, dispara os alertas dos novos temas críticos no Telegram e valida que o histórico não gera spam (controle via `notificado_telegram`). | ✅ Histórico anterior a 01/12 suprimido (`sql/05`) · alertas agendados às 06h de 03 a 09/12 · 78 enviados, sem repetições · 48 do histórico suprimidos · fila vazia · workflow despublicado no encerramento. |
| **5.4. Governança, Evidências & Entrega Final** | **Luiz Fernando** | Coordena o *merge* final na `main`, consolida o `README.md` com métricas reais de execução/custos, organiza as evidências (Supabase, n8n e Telegram) e fecha a entrega do MBA. | ✅ Métricas deste README, evidências em `docs/` e consultas de auditoria versionadas em [`sql/04_auditoria_etapa5.sql`](./sql/04_auditoria_etapa5.sql). |

---

## 🔍 Acesso Somente Leitura ao Banco (30+ Dias de Dados)

> 🔓 **Credencial pública de propósito, fornecida para avaliação.** O usuário `bussola_reader` só tem `SELECT` nas 6 tabelas do Star Schema, não pode escrever nem criar objetos, não enxerga os schemas internos do Supabase e tem consultas limitadas a 15 s e até 10 conexões simultâneas. As permissões estão versionadas em [`sql/02_bussola_reader.sql`](./sql/02_bussola_reader.sql).

| Campo | Valor |
| :--- | :--- |
| **Host** | `aws-1-sa-east-1.pooler.supabase.com` |
| **Port** | `6543` |
| **Database** | `postgres` |
| **User** | `bussola_reader.ngizendayakwahhruhwg` *(usuário `bussola_reader` + ID do projeto, formato exigido pelo pooler do Supabase)* |
| **Password** | `y$N5ynXPj2yN4M_RjTEmaXc6` |
| **SSL** | `require` |

**String de conexão (pronta para copiar):**
```text
postgresql://bussola_reader.ngizendayakwahhruhwg:y$N5ynXPj2yN4M_RjTEmaXc6@aws-1-sa-east-1.pooler.supabase.com:6543/postgres?sslmode=require
```

Funciona em `psql`, DBeaver, pgAdmin, DataGrip ou qualquer cliente PostgreSQL. Tabelas disponíveis: `dim_partidos`, `dim_deputados`, `dim_tempo`, `fato_proposicoes`, `fato_votacoes` e `fato_despesas`.

### Consultas para conferir a entrega

```sql
-- 1. Volume e período coberto (30+ dias)
SELECT
    (SELECT COUNT(*) FROM fato_proposicoes)                               AS proposicoes,
    (SELECT COUNT(*) FROM fato_proposicoes WHERE tema_ia IS NOT NULL)     AS classificadas_ia,
    (SELECT COUNT(*) FROM fato_proposicoes WHERE resumo_executivo IS NOT NULL) AS com_resumo,
    (SELECT COUNT(*) FROM fato_proposicoes WHERE notificado_em IS NOT NULL) AS alertas_enviados,
    (SELECT COUNT(*) FROM fato_votacoes)                                  AS votacoes,
    (SELECT COUNT(*) FROM fato_despesas)                                  AS despesas,
    (SELECT MIN(data_apresentacao)::date FROM fato_proposicoes)           AS data_inicial,
    (SELECT MAX(data_apresentacao)::date FROM fato_proposicoes)           AS data_final;

-- 2. Distribuição por tema (classificação por embeddings)
SELECT tema_ia, COUNT(*) AS proposicoes, BOOL_OR(is_tema_critico) AS critico
FROM fato_proposicoes
WHERE tema_ia IS NOT NULL
GROUP BY tema_ia
ORDER BY proposicoes DESC;

-- 3. Últimos resumos executivos gerados pelo gpt-4o-mini
SELECT sigla_tipo, numero, ano, tema_ia, notificado_telegram, resumo_executivo
FROM fato_proposicoes
WHERE resumo_executivo IS NOT NULL
ORDER BY data_apresentacao DESC NULLS LAST
LIMIT 5;
```

> Após o período de avaliação, o acesso será encerrado (`ALTER ROLE bussola_reader NOLOGIN;`) ou a senha trocada.

---

## 📈 Métricas & FinOps

* **Status da carga DW (Etapas 1–2):** Populado e validado no Supabase via `UPSERT`; usuário `bussola_reader` criado.
> Números da auditoria final da Etapa 5, em 09/12/2026, depois do último alerta e do desligamento dos agendamentos ([`sql/04_auditoria_etapa5.sql`](./sql/04_auditoria_etapa5.sql), só consultas de leitura).

* **Volume histórico ingerido (40+ dias, 29/10 a 08/12/2026):** 9.559 proposições, 2.404 votações, 171.148 despesas, 515 deputados, 21 partidos e 730 dias na `dim_tempo`, somando mais de 184 mil registros.
* **Qualidade da carga:** 0 duplicatas nas três tabelas fato e 0 órfãos nas chaves estrangeiras (despesa → deputado e data, votação → data, deputado → partido). 275 votações são de proposições apresentadas antes da janela extraída; é esperado, já que a Câmara também vota proposições antigas, e por isso essa FK não existe (ver `sql/03_alinhar_ddl.sql`).
* **Proposições classificadas via Embeddings:** 9.482 (100% das que têm ementa, 0 pendentes; 77 vieram da API sem ementa e ficam de fora).
* **Proposições de tema crítico:** 827 (Tributário e Fiscal 539 · Saúde Pública 181 · Tecnologia e IA 107); 126 delas são PL, PLP, PEC ou MPV e viram alerta.
* **Resumos gerados (`gpt-4o-mini`, só temas críticos):** 827, 0 pendentes (o LLM foi acionado em ~9% das proposições classificadas).
* **Custo da carga histórica completa (até 27/11, medido pelo script):** **US$ 0,051**: 326.335 tokens de embedding + 119.883 tokens de entrada e 44.584 de saída no `gpt-4o-mini`.
* **Custo total (painel de gastos da OpenAI, 26/11 a 09/12/2026):** **US$ 0,06** (12% da meta de US$ 0,50), somando a carga histórica e todas as execuções diárias: US$ 0,06 do `gpt-4o-mini` e US$ 0,0094 do `text-embedding-3-small` (o painel arredonda para centavos). Cada execução diária custou frações de centavo, porque só proposições novas são processadas. Com os agendamentos desligados em 09/12, o custo não cresce mais.
* **Alertas no Telegram:** 78 enviados de verdade, nenhum repetido (horário de Brasília): três testes (30/11 às 23h10, 01/12 às 21h53 e 02/12 às 19h55, 10 cada) e o agendamento das 06h de 03 a 09/12 (10 por dia de 03 a 05/12, 7 em 06/12, nenhum em 07/12, 1 em 08/12 e 10 em 09/12). Os 48 do histórico foram suprimidos e a fila terminou vazia.
* **Controle anti-spam do histórico:** 649 proposições críticas anteriores a 01/12 que não tinham sido enviadas foram marcadas como notificadas, sem data de envio (`sql/05_anti_spam_legado.sql`); 48 delas eram PL, PLP, PEC ou MPV e estavam na fila. Além disso, o n8n só envia PL, PLP, PEC e MPV e no máximo 10 por execução.

### 🧪 Teste com 10 antes de escalar

Antes de rodar a IA na base inteira, medimos com poucas proposições e projetamos o custo. O comando `python src/ia_classificacao.py --amostra-teste` faz isso sem gravar nada: escolhe 10 proposições (amostra fixa, sempre as mesmas), gera os embeddings e os resumos das críticas, mede os tokens e projeta o custo. Saída completa da execução de 04/12/2026: [`docs/teste_custo_10_proposicoes.txt`](./docs/teste_custo_10_proposicoes.txt).

| | Teste com 10 (04/12) | Médias da carga histórica (7.529 proposições) |
| :--- | ---: | ---: |
| Tokens de embedding por ementa | 36,7 | 43,3 |
| Tokens por resumo (entrada + saída) | 151 + 65 | 169 + 63 |
| Proposições críticas (chamam o `gpt-4o-mini`) | 10% (1 de 10) | 9,4% (711) |
| Custo medido | US$ 0,000087 | US$ 0,051 |
| **Projeção para 1.000 proposições** | **US$ 0,0069** | **US$ 0,0068** |
| Projeção para a base (8.798) | US$ 0,061 | US$ 0,060 |

A projeção feita com 10 proposições (US$ 0,061) bate com o gasto real confirmado no painel da OpenAI (US$ 0,06), e as duas colunas chegam ao mesmo custo por 1.000 proposições. O resumo do `gpt-4o-mini` responde por quase 90% do custo (87% a 89%, conforme a coluna), mesmo sendo chamado em só ~10% das proposições, o que confirma a decisão de chamá-lo apenas nos temas críticos.

---

## ⚠️ Limitações Conhecidas & Próximos Passos

* **Erros pontuais de classificação**: em uma amostra de 60 projetos de lei, ~3 em cada 4 temas estavam corretos. Exemplos de erro: "reconhecimento de terreiros de matriz africana" caiu em Saúde Pública (a ementa fala em "promoção da saúde comunitária"). Próximo passo: reforçar as descrições dos temas (Educação e Trabalho aparecem pouco) e usar um limite mínimo de similaridade antes de marcar como crítico. Nas críticas, a similaridade vai de 0,26 a 0,74 (mediana 0,46). Na análise de 01/12, um limiar de 0,40 deixaria para revisão 17 dos 98 alertas possíveis na época, como o PL 5892/2026 (cigarros eletrônicos → Tecnologia e IA, 0,38), e manteria casos claros como o PL 5988/2026 (algoritmos de redes sociais, 0,53).
* **Substitutivos sem ano**: a API traz `ano = 0` para substitutivos (com numeração própria), que aparecem como "1/0".
* **Scripts SQL x banco real** *(resolvido)*: o banco tinha uma chave estrangeira em `fato_votacoes.id_proposicao` que o desenho não previa e as colunas `uri` e `atualizado_em` fora dos scripts. Em 04/12/2026 a FK derrubou a carga diária quando a Câmara votou uma proposição antiga (fora da janela extraída). O `sql/03_alinhar_ddl.sql` remove a FK e registra as colunas, e a Etapa 2 o aplica a cada execução.
* **Atraso do agendamento no GitHub Actions**: o GitHub não garante o horário do cron. Em 04/12 a execução marcada para 04h começou às 12h28, e em 05/12 não começou até as 08h45, quando o pipeline foi rodado à mão. A mitigação de 05/12 (cron às 03h23, fora da hora cheia, com reserva às 05h23) não resolveu: de 06 a 08/12 as execuções agendadas começaram entre 12h49 e 18h59 ([print](./docs/github_actions_execucoes.png)). Os alertas das 06h não dependem disso (enviam o que já está na fila), mas proposições novas chegaram ao Telegram um dia depois. Se o projeto for religado, o próximo passo é o n8n Cloud disparar o pipeline pela API do GitHub.
* **n8n local**: o agendamento depende do computador ligado às 06h. Alternativa já disponível: GitHub Actions para o Python + n8n Cloud para os alertas (seção 5 de "Como Rodar").
* **Ignore SSL Issues**: aceito para o projeto acadêmico; em produção, o certificado do Supabase deve ser configurado como confiável.
* **Produto**: resumo semanal por e-mail com as 5 proposições mais relevantes e alertas por cliente (cada cliente escolhe seus temas).
