# 🚌 SIGTP Smart City — Informação para gestão e avaliação do transporte público urbano por ônibus

### Python 3.10 · FastAPI · SQLite (migrations versionadas) · GTFS Schedule · zoneinfo/IANA · Leaflet · pytest · Playwright · ODS 11

![Status](https://img.shields.io/badge/status-em%20desenvolvimento-c8742a)
![Curso](https://img.shields.io/badge/UFSCar-Cidades%20Inteligentes-2a78d6)
![ODS](https://img.shields.io/badge/ODS-11.2-2a78d6)
[![Testes locais](https://img.shields.io/badge/testes%20locais-61%20aprovados-0a8a0a)](VERIFICACAO_AMBIENTE.md)
[![Navegador](https://img.shields.io/badge/Chromium-1280px%20%2B%20375px-2a78d6)](VERIFICACAO_AMBIENTE.md)
![Versão](https://img.shields.io/badge/vers%C3%A3o-v0.2.1-4a5563)
[![Licenciamento](https://img.shields.io/badge/licen%C3%A7a-a%20definir-4a5563)](LICENCIAMENTO_A_DEFINIR.md)

<p align="center">
  <a href="docs/images/operacao-desktop.png"><img src="docs/images/operacao-desktop.png" width="88%" alt="Painel Operação v0.2 do SIGTP: indicadores O1 e Q2, tabela de viagens datadas, linha do tempo do dia de serviço com marca de meia-noite, detalhe programado versus observado e mapa do itinerário com distâncias"></a>
  <br>
  <sub>Painel “Operação v0.2” em Chromium a 1280 px. Rede, horários e execuções desta tela são <b>inteiramente sintéticos</b>.</sub>
</p>

## 🟡 Status

**🟡 Em desenvolvimento — v0.2.1: correções do parecer final implementadas e testadas com dados sintéticos.**

A Entrega 1 da fase final do curso está implementada: distância ao longo do itinerário (C07), viagem programada por data de serviço (C09) e execução com passagens por parada (C11/C27). O banco agora evolui por migrations com backup verificado. Há uma API v2 e um painel operacional. A suíte local tem **61 testes aprovados** (29 herdados, 30 de aceite e 2 de interface). Ainda não há dados operacionais reais: o GTFS oficial da SPTrans, a API Olho Vivo, a população georreferenciada e a rede caminhável dependem de autorização ou de etapas seguintes (v0.3–v0.4).

| Frente | Situação | Evidência |
|---|---|---|
| Linha de base documental (L1/L2 SPTrans) | Disponível como dado secundário | 12 registros publicados 2023–2025 com fonte e método, sem numeradores reconstruídos |
| Modelo C07 / C09 / C11 / C27 | Implementado e testado (sintético) | 30 testes de aceite em `backend/tests/test_v02_acceptance.py` |
| Migrations e compatibilidade v0.1 | Validado | Migração do banco local real com backup e `integrity_check = ok` |
| API v2 e painel de operação | Validado | Contratos testados; Chromium 1280/375 px sem erro de console nem requisição externa |
| Programação GTFS e laboratório espacial (v0.2.0) | Preservados | 29 testes anteriores continuam aprovados |
| GTFS oficial, Olho Vivo, IBGE, rede caminhável, A1 | Não iniciado | Bloqueado por termos de uso / token / etapa v0.3–v0.4 |
| Docker e Linux | Não verificado nesta revisão | Configuração mantida; execução pendente |

---

## Descrição / Contexto

O **SIGTP** — *Sistema de Informação para Gestão e Avaliação do Transporte Público Urbano por Ônibus* — é o protótipo técnico de um trabalho do curso de extensão **Introdução às Cidades Inteligentes: Conceitos, Processos e Sistemas**, da **Universidade Federal de São Carlos (UFSCar)**. O trabalho parte da **Meta 11.2 do ODS 11** (acesso a transporte seguro, acessível e sustentável) e pergunta quais dados, processos e regras são necessários para avaliar a oferta de ônibus e o acesso da população a ela.

O software organiza quatro coisas que costumam ser confundidas:

1. **O que foi publicado** por um órgão oficial: indicadores agregados da SPTrans, transcritos com fonte e método.
2. **O que foi planejado**: a programação GTFS, com itinerários, horários e calendário.
3. **O que foi observado**: a execução de cada viagem em uma data, com evidência.
4. **O que é sintético ou aproximado**: demonstrações e proxies, sempre rotulados.

São Paulo/SP é o recorte documental, com os distritos de Parelheiros e Marsilac como contraste. Todas as rotas, paradas, viagens, zonas, populações e execuções usadas nas demonstrações foram **inventadas** para exercitar o modelo. O projeto é independente e não tem parceria com a SPTrans nem com a Prefeitura.

---

## 🧭 Origem do Projeto

O trabalho foi construído em fases do curso, e cada parecer do professor definiu o passo seguinte:

1. **1ª fase**: delimitação do problema (ônibus urbano, sem manutenção de frota) e escolha do ODS 11 / Meta 11.2.
2. **2ª fase**: processos P01–P11, classes de informação C01–C24, indicadores e protocolo de linha de base.
3. **3ª fase**: adoção de São Paulo como piloto documental e da série IPTC/SPTrans 2023–2024 como linha de base observada, separando-a do indicador A1 (500 m caminháveis) e do indicador oficial 11.2.1. O código chegou à v0.2.0 (importação GTFS auditável e laboratório espacial).
4. **Fase final (parecer de novembro/2026)**: o professor confirmou o atendimento dos pedidos anteriores e pediu para **esclarecer C07 (distância)**, **esclarecer C09 (data)** e revisar as demais classes. O documento acadêmico v4.0 acrescentou as classes C25–C34, as perguntas Q13–Q15, os indicadores A5–A8 e as regras R01–R16.

As conclusões que definiram a v0.2.1:

1. Uma *trip* GTFS é um **modelo recorrente**, não uma viagem. A viagem programada só existe quando ganha uma **data de serviço**.
2. Um horário GTFS como `25:10:00` pertence ao dia de serviço anterior e acontece no dia civil seguinte. Sem fuso declarado, não existe instante.
3. A distância relevante para C07 é a percorrida **pelo ônibus ao longo do itinerário**. Ela não é a distância a pé nem um raio. Sem geometria confiável, o valor é **desconhecido**, não zero.
4. Falta de registro de execução **não** prova cancelamento.
5. Valores publicados sem contagens não ganham numerador e denominador inventados.

A fase foi executada com **gates de evidência**: Entrega 0 (auditoria e baseline: 29 testes antes de mudar), Entrega 1 (correções, 30 testes de aceite e migração real). As Entregas 2–5 estão planejadas em [docs/14_PLANO_V03_V06.md](docs/14_PLANO_V03_V06.md).

---

## 🎯 Objetivo

- Representar sem ambiguidade **linha → itinerário → ocorrência de parada → modelo de viagem → viagem datada → execução → passagem**.
- Calcular a distância por trecho e a acumulada **ao longo do itinerário**, com método, qualidade e nulidade explícitos.
- Gerar viagens programadas **por data de serviço**, com instantes corretos em fuso IANA, inclusive após a meia-noite e em dias de troca de horário.
- Registrar a execução com **revisões auditáveis**, evidência obrigatória e idempotência de ingestão.
- Manter a **natureza da evidência** (publicado, observado, planejado, sintético, proxy) em toda saída.
- Reportar indicadores **com numerador, denominador, método e fonte**, ou como `NOT_CALCULABLE` quando faltam dados.
- Preservar o que a v0.1/v0.2.0 já fazia, migrando bancos existentes sem perda.

---

## 🔬 Linha de Desenvolvimento

| Área | O que foi desenvolvido | Classes / processos / perguntas |
|---|---|---|
| Modelagem de dados de transporte | Mapeamento GTFS → domínio com itinerário versionado e instância diária | C05, C07, C25, C26, C09 · P02, P03 |
| Geometria aplicada | Projeção ordenada de paradas sobre a polilinha (programação dinâmica), detecção de ambiguidade em loops | C07 · R04 |
| Semântica temporal | Segundos de serviço > 24 h, referência GTFS “meio-dia − 12 h”, data civil × data de serviço | C09, C26 · R11, R12 |
| Registro operacional | Revisões com uma vigente, evidência obrigatória, idempotência, vínculo à ocorrência de parada | C11, C27, C10 · P04, P05 · R13 |
| Proveniência e indicadores | Fontes com natureza da evidência, métodos versionados, resultados com fontes N:N, O1/Q2 | C18, C19, C23, C30 · Q04, Q12 · R02, R14 |
| Engenharia de dados | Migrations aditivas, backup verificado, importação transacional, gatilhos de integridade | ADR-001 |
| Interface | Painel operacional responsivo com badges de natureza da evidência | Q04, Q06 |

---

## 🏗️ Arquitetura

### Sistema

```mermaid
flowchart LR
    OBS["Agregados SPTrans<br/>(REAL_PUBLICADO)"] --> SEED["Bootstrap idempotente"]
    DEMO1["Laboratório v0.1<br/>(SINTETICO)"] --> SEED
    DEMO2["Demo v0.2 GTFS + execuções<br/>(SINTETICO)"] --> SEED
    ZIP["ZIP GTFS local<br/>(PLANEJADO)"] --> CLI["Importador validado"]
    MIG["Migrations 0001/0002<br/>+ backup"] --> DB[("SQLite")]
    SEED --> DB
    CLI --> DOM["Derivação do domínio<br/>C05/C07/C25/C26"] --> DB
    DB --> MAT["Materialização C09<br/>(idempotente)"] --> DB
    EXE["CLI de execuções C11/C27"] --> DB
    DB --> API["FastAPI · /api e /api/v2"]
    API --> UI["Painel web (Leaflet local)"]
```

### Pipeline do domínio v0.2

```text
GTFS (agency, routes, stops, shapes, trips, stop_times, calendar, calendar_dates, feed_info)
  ↓ validação (fuso IANA, location_type/parent_station, horários não decrescentes, limites do ZIP)
  ↓ transação única
Padrões de viagem ── linha + sentido + shape + [(parada, pickup_type, drop_off_type)…]
  ├─ C05 itinerary_versions        (variante V1, V2…; versão = snapshot)
  ├─ C07 itinerary_stops           (ocorrência com PK própria; distância no shape ou NULL)
  ├─ C25 trip_models               (trip recorrente, início/fim em segundos de serviço)
  └─ C26 scheduled_stop_times      (por ocorrência: exact / approximate / not_provided)
  ↓ materialize(feed, janela) aplica calendar + calendar_dates
C09 scheduled_trip_instances       (UNIQUE(modelo, data); UTC, local, data civil)
  ↓ ingest_execution / ingest_passage (CLI, idempotente por ingest_key)
C11 trip_executions                (revisões; 1 vigente; evidência obrigatória)
C27 observed_stop_passages         (FK para a ocorrência C07 do itinerário da instância)
  ↓
O1 / Q2 por data de serviço · C18 série publicada · C19 fontes · C23 métodos · C30 fontes N:N
```

### Módulos

| Módulo | Função | Teste principal |
|---|---|---|
| `backend/sigtp/migrate.py` | Migrations numeradas, detecção da baseline v0.1, backup verificado, transação por migration | `test_migration_from_v01_database_*`, `test_fresh_database_applies_all_migrations` |
| `backend/sigtp/migrations/0002_v02_dominio.sql` | Schema do domínio v0.2 com CHECKs, UNIQUE parcial e gatilhos | testes de integridade C26/C27/C11 |
| `backend/sigtp/gtfs.py` | Importador GTFS (ZIP ou pasta) com os arquivos e campos novos | `test_import_v02_*`, `test_gtfs.py` |
| `backend/sigtp/itinerary.py` | C05/C07/C25/C26: padrões, projeção no shape, distâncias, verificação de unidade | `test_c07_*` |
| `backend/sigtp/timeutil.py` | Tempo de serviço GTFS, fuso IANA, instantes UTC/local | `test_timezone_and_dst_*`, `test_naive_instants_*` |
| `backend/sigtp/materialize.py` | Geração idempotente de C09 por janela | `test_c09_*` |
| `backend/sigtp/execution.py` | C11/C27: revisões, idempotência, evidência, veículo, compatibilidade de fonte | `test_c11_*`, `test_c27_*`, `test_vehicle_*` |
| `backend/sigtp/indicators.py` | Registro C18/C19/C23/C30 e cálculo de O1/Q2 | `test_iptc_series_*`, `test_absence_of_evidence_*` |
| `backend/sigtp/catalog.py` | Rastreabilidade C01–C34, Q01–Q15, R01–R16 e indicadores (fonte única) | `test_api_v2_contracts` |
| `backend/sigtp/api_v2.py` | Endpoints `/api/v2/*` | `test_api_v2_contracts` |
| `backend/sigtp/api.py`, `schedule.py`, `geo.py`, `seed.py` | API v0.1/v0.2.0 preservada, calendário, proxy espacial, bootstrap | `test_seed_api.py`, `test_schedule.py`, `test_geo.py` |
| `frontend/operations.js` | Aba “Operação v0.2” | `test_ui_playwright.py` |

---

## ⚙️ Funcionamento

1. **Inicialização.** A API aplica as migrations pendentes; se o banco já existe, faz antes um backup verificado. Em seguida carrega, de forma idempotente, os indicadores publicados, o laboratório v0.1 e a demo v0.2.
2. **Importação GTFS.** O CLI calcula o SHA-256 e valida o ZIP: caminhos, criptografia, tamanho total e taxa de compressão. Valida também as tabelas: fuso da agência, estações-pai, horários não decrescentes, shapes referenciados e serviços com calendário. Tudo é gravado numa única transação, inclusive a fonte C19 e o domínio derivado. Qualquer erro desfaz o snapshot inteiro.
3. **Itinerários (C05).** Viagens com a mesma linha, sentido, shape e sequência de paradas (com as regras de embarque e desembarque) formam uma variante. A variante com mais viagens recebe o rótulo V1.
4. **Distâncias (C07).** Cada parada é projetada no shape. Uma escolha global ordenada resolve circulares e paradas repetidas. A primeira ocorrência válida fica em 0 m; o trecho é a diferença entre acumuladas. Projeção ambígua, parada fora do shape ou rota sem shape ficam NULL.
5. **Modelos e horários (C25/C26).** Os horários viram segundos de serviço, que podem passar de 24 h. Horários ausentes não são interpolados (`not_provided`); `timepoint=0` é marcado como aproximado.
6. **Viagens datadas (C09).** Para cada data da janela, o job aplica o calendário semanal e as exceções e cria uma instância por modelo ativo. Os instantes são calculados em UTC e também em horário local com a data civil. Reexecutar não duplica nada.
7. **Execução (C11/C27).** O CLI ingere registros ligados à instância datada. Cada novo registro vira a revisão vigente e o anterior fica no histórico. Passagens apontam para a ocorrência da parada; se um ponto se repete, é obrigatório informar a sequência.
8. **Indicadores.** O1 e Q2 são calculados por data de serviço, com contagem por estado. Viagens sem registro aparecem como `NO_EVIDENCE`.
9. **Painel.** A aba “Operação v0.2” consome a API v2 e mostra a natureza da evidência em cada linha.

Fluxo ponta a ponta da demonstração:

```text
build_demo_v02.py → datasets/demo_v02/*.txt  (determinístico)
      ↓ seed()
DEMO_V02_SINTETICO: 3 rotas · 8 paradas · 2 shapes · 4 itinerários · 10 modelos
      ↓ materialize 2026-12-01..31
181 viagens datadas (25/12 sem serviço; EVT só em 09/12; sábado só C01-SAB-0900)
      ↓ execuções simuladas de 01/12
2 concluídas · 1 parcial · 1 cancelada confirmada · 4 sem evidência
      ↓
O1 = 2/8 = 25,0 %   ·   Q2 = 4/8 = 50,0 %   (natureza SINTETICO)
```

---

## 🧠 Verificação / Modelagem

| Camada | O que prova | Resultado |
|---|---|---|
| Testes herdados (v0.2.0) | Separação de fontes, importação idempotente, rollback, calendário, paginação, proxy espacial | 29 aprovados (baseline medida antes de qualquer mudança) |
| C07 | Origem 0 m, acumulada não decrescente, trecho = delta, loop com ponto repetido, NULL sem shape, ambiguidade não inventada, origem na 1ª ocorrência válida, unidade do produtor verificada | 6 testes aprovados |
| C09 | Mesmo modelo em duas datas, `UNIQUE(modelo, data)`, 25:10 no dia civil seguinte, exceções de remoção e adição, idempotência, janela máxima | 4 testes aprovados |
| Fuso / DST | Regra “meio-dia − 12 h” em `America/New_York` (início e fim do horário de verão, > 24 h); recusa de instante sem offset | 5 testes aprovados |
| C11/C27 | Revisões com uma vigente, duplicidade idempotente, conflito de chave, cancelamento sem evidência recusado (aplicação e banco), O1/Q2 com `NO_EVIDENCE`, FK de ocorrência por gatilho, sobreposição de veículo | 5 testes aprovados |
| Importador v0.2 | Campos novos, domínio derivado, materialização em fuso estrangeiro, recusa de execução sintética em feed real, rollback em 4 tipos de erro, feed sem fuso | 3 testes (6 casos) aprovados |
| Proveniência | Série IPTC 2023–2024 preservada (L1, L2, Parelheiros, Marsilac), sem numerador, grupos de comparabilidade, CHECK que impede numerador em dado publicado | 1 teste aprovado |
| Migrations | Banco v0.1 migrado com backup, eventos legados não conciliados, banco novo | 2 testes aprovados |
| API v2 | Itinerários, ocorrências, modelos, horários, instâncias com filtros e paginação, detalhe, O1/Q2, `NOT_CALCULABLE`, qualidade, materialização, 404 e 422 | 1 teste abrangente aprovado |
| Interface | Aba renderiza 8 viagens, KPI 25,0 %, “Sem evidência”, “dia civil 2026-12-02”, revisões; sem erro de console, sem requisição externa, sem rolagem horizontal | 2 testes (1280 px e 375 px) aprovados |

**Independência do oráculo.** Os valores esperados dos testes vêm da construção geométrica e temporal da demo, não do código testado. O shape do circular é um retângulo de 600 × 500 m; as datas e fusos foram conferidos pela regra da especificação GTFS. O caso de ambiguidade usa um shape de ida e volta sobre a mesma rua, desenhado para não ter solução única.

---

## 🧪 Desenvolvimento Experimental

```text
Entrega 0: inventário → baseline (29 testes) → lacunas confirmadas no código
   ↓
Migrations + backup → importador ampliado → domínio C05/C07/C25/C26
   ↓
Tempo de serviço + materialização C09 → execução C11/C27 → registro C18/C19/C23/C30
   ↓
API v2 → painel → demo determinística → 30 testes de aceite → UI em Chromium
   ↓
Migração do banco local real → documentação (auditoria, ADRs, dicionário, plano)
```

**Achados reais (não plantados):**

| Hipótese ou defeito | O que se testou | Causa real | Tratamento |
|---|---|---|---|
| “`trips` já representa a viagem do dia” | Leitura do schema e das consultas da v0.2.0 | `operational_events` apontava para o `trip_id` recorrente, sem como saber o dia | Criadas C09 (instância datada) e C11 (execução na instância); eventos antigos marcados `LEGACY_UNRECONCILED`. [ADR-002](docs/adr/ADR-002-mapeamento-gtfs-dominio.md) |
| Conflito de especificação sobre distância sem geometria | Comparação entre o documento acadêmico v4.0 (“registrar nulo”) e o plano de implementação (“Haversine como fallback rotulado”) | Os dois pedidos são compatíveis se ficarem em colunas diferentes | Distância oficial NULL; linha reta apenas em `approx_straight_line_m`. [ADR-002](docs/adr/ADR-002-mapeamento-gtfs-dominio.md) |
| Primeira versão da demo dava 610 m e 2.012 m em vez de 600 m e 2.000 m | Inspeção das distâncias projetadas | As paradas foram desenhadas deslocadas *ao longo* da via, e a projeção estava certa | Coordenadas da demo corrigidas para ficarem perpendiculares ao traçado; o algoritmo não mudou |
| Ponto repetido no circular poderia ser projetado no fim do traçado | Caso A→B→C→D→A | A projeção local isolada é ambígua | Atribuição global ordenada por programação dinâmica, com teste de margem de ambiguidade |
| Bancos antigos sem controle de versão | Migração do `runtime/sigtp.sqlite3` real | Schema aplicado com `IF NOT EXISTS`, sem registro | Detecção da baseline e migration aditiva com backup. [ADR-001](docs/adr/ADR-001-persistencia-e-migrations.md) |
| Suíte lenta (~4 min) | Medição com `--durations` | Cada teste refazia o seed completo; a pasta do projeto está em disco sincronizado | Banco-modelo semeado uma vez por sessão e copiado por teste; o tempo restante é E/S do disco sincronizado |

---

## 🛠️ Tecnologias

- **Linguagens:** Python 3.10, SQL (SQLite), JavaScript, HTML, CSS.
- **Frameworks e bibliotecas:** FastAPI, Pydantic, Uvicorn, `zoneinfo` + `tzdata`, Leaflet 1.9.4 (distribuído localmente).
- **Dados e padrões:** GTFS Schedule, CSV, JSON, ZIP, SHA-256, fusos IANA, ISO 8601.
- **Testes:** pytest, FastAPI TestClient, Playwright + Chromium, `node --check`.
- **Infra:** SQLite com migrations próprias, Docker Compose (configuração), workflow manual do GitHub Actions.

---

## 📊 Resultados

Execução local de 01–02/12/2026 (Windows 11, Python 3.10.8). Os valores operacionais são da **demonstração sintética**: servem para provar o comportamento do software, não descrevem a rede de São Paulo.

| Métrica | Resultado | Origem |
|---|---|---|
| Suíte automatizada | 61 testes aprovados (29 + 30 + 2) | `python -m pytest -q` |
| C07 — circular CIRC-01 | 0 / 600 / 1.100 / 1.700 / 2.200 m; ponto inicial nas ocorrências 1 e 5 | `test_c07_loop_repeated_stop_identified_by_sequence` |
| C07 — EX-550 V1 / V2 | 0 / 600 / 1.400 / 2.000 / 2.800 m e 0 / 600 / 1.400 / 2.000 m (mesmo shape, variantes distintas) | `test_c07_first_stop_zero_*` |
| C07 — EX-777 sem shape | Distâncias NULL, método `unavailable`; linha reta só como aproximação | `test_c07_without_shape_*` |
| C09 — viagem noturna | Serviço 01/12/2026, 24:40–25:10 → `2026-12-02T00:40–01:10-03:00`, data civil 02/12 | `test_c09_2510_*` |
| C09 — calendário | 181 viagens em dezembro; 0 em 25/12 (remoção); EVT só em 09/12 (adição) | `test_c09_calendar_exceptions_*` |
| Idempotência | 2ª materialização: 0 criadas, 181 já presentes | CLI `scripts/materialize.py` |
| O1 / Q2 em 01/12/2026 | 25,0 % (2/8) e 50,0 % (4/8) | `GET /api/v2/feeds/DEMO_V02_SINTETICO/operations` |
| Migração do banco v0.2.0 | Baseline 0001 detectada, 0002 aplicada, backup criado, `integrity_check = ok` | [VERIFICACAO_AMBIENTE.md](VERIFICACAO_AMBIENTE.md) |
| ZIP v0.2 importado pelo CLI | 3 rotas, 8 paradas, 10 viagens, 2 shapes, 4 itinerários; reimportação idempotente | CLI `scripts/import_gtfs.py` |

**Como ler O1 e Q2.** O1 = viagens com conclusão comprovada ÷ viagens programadas elegíveis da data. Q2 = viagens com evidência suficiente (concluída, parcial ou cancelamento confirmado) ÷ elegíveis. As 4 viagens sem registro reduzem Q2 e não são contadas como canceladas. Com Q2 baixo, O1 não deve ser interpretado isoladamente.

**Linha de base documental (dado secundário, SPTrans).** Atendimento diurno municipal 95,7 % (nov/2023) e 95,2 % (nov/2024); noturno 65,1 % e 65,9 %; Parelheiros 78 % e 79 %; Marsilac 31 % e 31 %. A métrica conta moradores a até 300 m **em linha reta** de um ponto, com população ponderada no grid IBGE. Os valores foram transcritos, não recalculados. Não equivalem ao A1 (500 m pela rede caminhável) nem ao indicador oficial 11.2.1, e nenhum dos dois foi calculado. Os valores de 2025 pertencem a outro grupo de comparabilidade, porque a metodologia foi atualizada.

Resultados anteriores (v0.2.0, 18/11/2026): 29 testes; ZIP sintético com 4 rotas, 9 paradas, 16 viagens e 72 registros; 34 passagens às 06h de 18/11/2026 e nenhuma às 06h de 21/11/2026.

---

## 🖼️ Evidências

<p align="center">
  <a href="docs/images/operacao-mobile.png"><img src="docs/images/operacao-mobile.png" width="24%" alt="Painel de operação a 375 px"></a>
  &nbsp;
  <a href="docs/images/programacao-desktop.png"><img src="docs/images/programacao-desktop.png" width="60%" alt="Programação GTFS com fonte sintética, SHA-256, calendário e inventário"></a>
  <br>
  <sub>À esquerda, a aba Operação v0.2 a 375 px; à direita, a consulta GTFS da v0.2.0. Todas as capturas usam dados sintéticos.</sub>
</p>

- [Operação v0.2 no desktop](docs/images/operacao-desktop.png) e [no celular](docs/images/operacao-mobile.png).
- [Laboratório espacial no desktop](docs/images/laboratorio-desktop.png) e [no celular](docs/images/laboratorio-mobile.png).
- [Programação GTFS no desktop](docs/images/programacao-desktop.png) e [no celular](docs/images/programacao-mobile.png).
- [Registro de verificação com comandos e resultados](VERIFICACAO_AMBIENTE.md).
- [Auditoria v0.2 com rastreabilidade completa](docs/AUDITORIA_V02.md).

---

## 🚀 Aplicações

- Ensino de modelagem de sistemas de informação de transporte: diferença entre linha, itinerário, modelo, viagem datada e execução.
- Referência de implementação da semântica temporal GTFS (horários > 24 h, fuso, troca de horário).
- Base para um piloto acadêmico com GTFS autorizado e coleta operacional consentida.
- Exemplo de rastreabilidade entre perguntas de gestão, processos, classes e indicadores, com natureza da evidência explícita.

---

## 🔭 Visão de Longo Prazo

```text
v0.2.1  modelo C07/C09/C11 correto, offline e testado (atual)
   ↓
v0.3    GTFS oficial autorizado, ETL raw → validated → curated, IBGE/GeoSampa/OSM com licença
   ↓
v0.4    PostGIS opt-in, rede caminhável, A1 (≤ 500 m pela rede, com oferta na data/faixa)
   ↓
v0.5    AVL autorizado, RBAC, vistorias, ocorrências e ações (P07–P11) com revisão humana
   ↓
v0.6+   previsão e otimização somente com série longitudinal e validação temporal
```

---

## 🗺️ Roadmap

- **F0 — Protótipo, fixture e requisitos** ✅ Concluída — v0.1.0, 19 testes.
- **F1 — Importação GTFS auditável e consulta por data** ✅ Concluída — v0.2.0, 29 testes, Chromium 1280/375 px.
- **F2 — Correções do parecer final (C07, C09, C11/C27, migrations, API v2, painel)** ✅ Concluída com dados sintéticos — v0.2.1, 61 testes.
- **F3 — Dados reais e ETL** ⏳ Planejada — bloqueada por termos do GTFS oficial e token Olho Vivo.
- **F4 — GIS e indicadores reprodutíveis (A1–A8)** ⏳ Planejada — depende de F3.
- **F5 — Operação, governança e intervenções** ⏳ Planejada — depende de autorização de dados e de RBAC.
- **F6 — ML e otimização** ⏳ Condicionada a série longitudinal real.

Dependências e critérios de aceite por tarefa: [docs/14_PLANO_V03_V06.md](docs/14_PLANO_V03_V06.md).

---

## 🕓 Histórico e Mudanças

| Versão | Data | O que mudou |
|---|---|---|
| `0.1.0` | 18/11/2026 | API FastAPI, SQLite, indicadores SPTrans transcritos, rede sintética, importador GTFS básico, laboratório espacial, 19 testes |
| `0.2.0` | 18/11/2026 | Inicialização corrigida, importação reproduzível, auditoria por snapshot, consulta GTFS paginada, mapa local, 29 testes |
| `0.2.1` | 02/12/2026 | Correções do parecer final: migrations com backup, C07 (distância no itinerário), C09 (viagem datada com fuso), C11/C27 (execução com revisões), C18/C19/C23/C30, API v2, painel de operação, demo determinística, 61 testes |

Detalhes em [CHANGELOG.md](CHANGELOG.md).

---

## 🔮 Próximos Passos

**Concluídos nesta versão ✅**
- C07, C09, C11/C27 implementados conforme o parecer final, com 30 testes de aceite.
- Migração de bancos existentes com backup verificado.
- API v2, painel de operação e demonstração offline para a apresentação.

**Dependem de terceiros**
- Aceite dos termos e obtenção do GTFS oficial pelo canal de desenvolvedores da SPTrans.
- Token da API Olho Vivo e confirmação dos limites de uso.
- Reconferência online dos recortes distritais da série IPTC (transcritos da pesquisa de 18/11/2026).

**Próximos técnicos**
- Validar o feed real com o validador oficial da MobilityData e medir tempo, memória e % de ocorrências com distância medida.
- Suporte a `frequencies.txt` com `exact_times=1` e a `transfers.txt`.
- Executar e documentar a inicialização em Linux e em Docker.
- Iniciar a v0.4 (PostGIS opt-in e rede caminhável) depois da carga real.

---

## ▶️ Como rodar localmente

**Pré-requisitos:** Python 3.10+ e, para os testes de interface, `pip install playwright` + `python -m playwright install chromium`. O teste de UI é pulado automaticamente se o navegador não estiver instalado.

```bash
# dependências
python -m pip install -r backend/requirements-dev.txt

# servidor (aplica migrations, faz backup se houver banco antigo e carrega as demos)
python -m uvicorn sigtp.api:app --app-dir backend --host 127.0.0.1 --port 8000
# → http://127.0.0.1:8000  (painel)   http://127.0.0.1:8000/docs  (OpenAPI)

# testes
python -m pytest -q

# demonstração v0.2 (determinística) e importação como ZIP
python scripts/build_demo_v02.py
python scripts/import_gtfs.py datasets/demo/demo_v02_gtfs_sintetico.zip --source "Demo v0.2" --license-status confirmed_redistributable
python scripts/materialize.py <feed_id> --from 2026-12-01 --to 2026-12-31     # idempotente

# feed sem agency.txt: declarar o fuso na importação (fica registrado como declarado)
python scripts/import_gtfs.py meu_feed.zip --source "..." --timezone America/Sao_Paulo

# execuções reais autorizadas (fonte REAL_OBSERVADO; transação tudo-ou-nada)
python scripts/ingest_executions.py --register-source SRC_X --producer "Operadora" --title "Despacho autorizado"
python scripts/ingest_executions.py execucoes.csv --feed <feed_id> --source SRC_X

# matriz de rastreabilidade a partir do catálogo
python scripts/export_traceability.py
```

No painel, abra **Operação v0.2** e consulte **01/12/2026**: a viagem E55-N2440 pertence ao dia de serviço 01/12 e termina no dia civil 02/12. Compare com 25/12 (sem serviço, por exceção) e 09/12 (serviço extra EVT).

| Ambiente | Comando | Verificado nesta revisão |
|---|---|---|
| Windows | `python -m uvicorn ...` ou `scripts/run_windows.ps1` | Sim (servidor, API, UI e testes) |
| Linux / macOS | `bash scripts/run_linux.sh` | Não |
| Docker | `docker compose up --build` | Não (configuração mantida) |
| CI | `.github/workflows/tests.yml` (disparo manual) | Não executado nesta revisão |

### 🌐 API

| Método | Caminho | Conteúdo |
|---|---|---|
| GET | `/api/health`, `/api/meta`, `/api/feeds` | Saúde, escopo e snapshots |
| GET | `/api/observed` | Indicadores SPTrans publicados (contrato v0.1) |
| GET | `/api/demo/*` | Laboratório sintético v0.1 (preservado) |
| GET | `/api/network/{feed_id}/quality`, `/routes`, `/stops`, `/departures` | Consulta GTFS v0.2.0 (preservada) |
| GET | `/api/v2/feeds/{feed_id}/itineraries` · `/api/v2/itineraries/{id}` | C05 e ocorrências C07 com distâncias e geometria |
| GET | `/api/v2/feeds/{feed_id}/trip-models` · `/api/v2/trip-models/{id}/stop-times` | C25 e C26 |
| GET | `/api/v2/feeds/{feed_id}/instances?service_date=…&route_id=…&direction_id=…&hour_from=…&hour_to=…` | C09 com estado de execução, paginado |
| GET | `/api/v2/instances/{id}` | Horários absolutos por ocorrência, revisões e passagens |
| GET | `/api/v2/feeds/{feed_id}/operations?service_date=…` | O1 / Q2 com numerador, denominador e natureza |
| POST | `/api/v2/feeds/{feed_id}/materialize` | Geração idempotente de C09 (janela ≤ 92 dias) |
| GET | `/api/v2/feeds/{feed_id}/quality` | Cobertura de distâncias, unidade do produtor, fuso, legado |
| GET | `/api/v2/indicators`, `/sources`, `/classes`, `/rules`, `/questions` | C18/C23/C30, C19, C01–C34, R01–R16, Q01–Q15 |

A escrita de execuções não tem endpoint HTTP: enquanto não houver controle de acesso (v0.5), fica restrita ao CLI local.

---

## 📁 Estrutura do repositório

```text
backend/
  sigtp/
    migrations/        0001 baseline v0.1 · 0002 domínio v0.2
    api.py · api_v2.py rotas preservadas e rotas v2
    gtfs.py            importador validado (ZIP e pasta)
    itinerary.py       C05/C07/C25/C26
    timeutil.py        semântica temporal GTFS
    materialize.py     C09
    execution.py       C11/C27
    indicators.py      C18/C19/C23/C30, O1/Q2
    catalog.py         rastreabilidade (fonte única)
    migrate.py · db.py · seed.py · schedule.py · geo.py
  tests/               61 testes (herdados, aceite v0.2, UI)
frontend/              painel (app.js, schedule.js, operations.js) e Leaflet local
datasets/
  demo/                laboratório v0.1 e ZIPs GTFS sintéticos
  demo_v02/            GTFS sintético da v0.2 + execuções e passagens simuladas
  observed/            indicadores SPTrans transcritos (fonte e método por linha)
  manifests/           catálogo de fontes
docs/                  especificação, métodos, auditoria, ADRs, dicionário, plano, imagens
scripts/               geração das demos, importação, materialização, ingestão, matriz
```

Não versionados: `runtime/` (banco SQLite e backups gerados), feeds GTFS de terceiros (`GTFS*.zip`), segredos (`.env`), o documento acadêmico em Word e as notas de trabalho locais do autor.

---

## 📚 Documentação

| Documento | Conteúdo |
|---|---|
| [docs/AUDITORIA_V02.md](docs/AUDITORIA_V02.md) | Baseline, lacunas encontradas, o que foi implementado com teste correspondente, decisões, rastreabilidade C/Q/R/indicadores |
| [docs/adr/ADR-001-persistencia-e-migrations.md](docs/adr/ADR-001-persistencia-e-migrations.md) | SQLite com migrations aditivas e backup verificado |
| [docs/adr/ADR-002-mapeamento-gtfs-dominio.md](docs/adr/ADR-002-mapeamento-gtfs-dominio.md) | GTFS → C05/C07/C25/C26/C09/C11/C27, método da distância e da data de serviço |
| [docs/15_DICIONARIO_DADOS_V02.md](docs/15_DICIONARIO_DADOS_V02.md) | Campos, tipos e regras do domínio v0.2 |
| [docs/MATRIZ_RASTREABILIDADE_V02.csv](docs/MATRIZ_RASTREABILIDADE_V02.csv) | C01–C34, Q01–Q15, indicadores e R01–R16 com status |
| [docs/14_PLANO_V03_V06.md](docs/14_PLANO_V03_V06.md) | Plano das próximas entregas com dependências, bloqueios e critérios de aceite |
| [docs/architecture/ER_DIAGRAM.md](docs/architecture/ER_DIAGRAM.md) | Modelo relacional v0.1 e v0.2.1 |
| [docs/03_METODOS_INDICADORES.md](docs/03_METODOS_INDICADORES.md) | Fórmulas, denominadores e implementação de O1/Q2 |
| [docs/11_APRESENTACAO_10_MIN.md](docs/11_APRESENTACAO_10_MIN.md) | Roteiro da apresentação com a demonstração v0.2.1 |
| [docs/01_ESPECIFICACAO_FUNCIONAL.md](docs/01_ESPECIFICACAO_FUNCIONAL.md) · [02](docs/02_ARQUITETURA_E_DADOS.md) · [04](docs/04_FONTES_E_PROCEDENCIA.md) · [05](docs/05_QUALIDADE_E_TESTES.md) · [06](docs/06_SEGURANCA_LGPD.md) · [07](docs/07_PLANO_CIENTIFICO.md) · [09](docs/09_EVOLUCAO_PRODUTO.md) · [13](docs/13_AUDITORIA_FASE3.md) | Especificação, arquitetura, fontes, qualidade, LGPD, plano científico, evolução e auditoria da fase 3 |
| [VERIFICACAO_AMBIENTE.md](VERIFICACAO_AMBIENTE.md) | Comandos executados e resultados das versões 0.2.0 e 0.2.1 |
| [CHANGELOG.md](CHANGELOG.md) | Histórico detalhado, inclusive ajustes de testes e pendências |

---

## ⚠️ Limitações

- **Sem dados operacionais reais.** Toda execução e passagem existente é sintética, no namespace da demo. O sistema recusa gravar execução sintética em feed real.
- **Indicadores territoriais não calculados.** A1–A8, O2–O4, G1, Q1 e Q3 aparecem como `NOT_CALCULABLE`. O indicador oficial 11.2.1 não foi calculado.
- **Distância C07 em Terra esférica** com projeção local: erro típico abaixo de 0,5 % em escala urbana. A tolerância de 60 m e a margem de ambiguidade de 5 m são parâmetros do protótipo e ainda não foram calibradas com feed real.
- **Feeds sem fuso** (o laboratório v0.1 e snapshots importados antes da v0.2) não geram viagens datadas até receberem `agency.txt` ou `--timezone`.
- **GTFS parcial.** `frequencies.txt` de ônibus é recusado; `transfers`, `pathways`, tarifas, GTFS-Flex e GTFS-RT ficam fora do escopo.
- **Sem controle de acesso.** Não há RBAC nem autenticação; a API é de leitura, exceto a materialização idempotente.
- **Não verificado nesta revisão:** inicialização em Linux e em Docker, workflow de CI e reconferência online dos recortes distritais da série SPTrans.
- Os tempos da suíte (~4–6 min) refletem E/S de disco sincronizado; em disco local a execução é mais rápida (não medido).

---

## Status

**🟡 Em desenvolvimento — v0.2.1.** As correções do parecer final (C07, C09, C11/C27) estão implementadas, migradas e cobertas por 61 testes aprovados, com dados sintéticos. A integração com dados reais começa na v0.3, condicionada à autorização das fontes.

---

## Contexto / Observações

Projeto acadêmico e peça de portfólio do autor, desenvolvido no curso de extensão de Cidades Inteligentes da UFSCar. **Não é afiliado à SPTrans, à Prefeitura de São Paulo nem a operadoras.** Os indicadores atribuídos à SPTrans são transcrições de relatórios públicos, com fonte e método registrados, e não foram reproduzidos de forma independente. Rede, população e operação de demonstração são fictícias. O repositório não inclui GTFS de terceiros, dados pessoais, credenciais nem o documento acadêmico em Word.

---

## 🔗 Projetos Relacionados

| Projeto | Relação |
|---|---|
| [BuildingEdge BMS Lab](https://github.com/Yuri-Fernando/BuildingEdge-BMS-Lab) | Telemetria e observabilidade de infraestrutura urbana/predial |
| [Industrial Control Lab](https://github.com/Yuri-Fernando/Industrial-Control-Lab) | Controle e integração de dados operacionais |
| [ReconPilot AI](https://github.com/Yuri-Fernando/reconpilot-ai) | Importação determinística e rastreabilidade de decisões |

---

## 🤖 Autor

**Yuri Fernando Dubbern**

Engenharia Elétrica · Ciência da Computação · Inteligência Artificial ·
Sistemas Embarcados · Projeto de Hardware · Pesquisa e Desenvolvimento

[LinkedIn](https://www.linkedin.com/in/yuridubbern) · [GitHub](https://github.com/Yuri-Fernando) · [Lattes](http://lattes.cnpq.br/7151392692642166) · [Linktree](https://linktr.ee/yuri.f.dubbern)

---

## Licença

O licenciamento do código original está **a definir** pelo autor; nenhuma licença open source é presumida. A distribuição local do Leaflet mantém sua [licença BSD-2-Clause](frontend/vendor/leaflet/LICENSE). Regras para código, documentação e fontes de dados: [LICENCIAMENTO_A_DEFINIR.md](LICENCIAMENTO_A_DEFINIR.md).
