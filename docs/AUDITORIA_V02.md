# Auditoria v0.2 — Entrega 0 (baseline) e Entrega 1 (correções do parecer final)

Data de execução: 01–02/12/2026. Referência conceitual: documento acadêmico final v4.0 (fase final, dezembro/2026) e a análise consolidada de pesquisa de 30/11/2026, ambos no acervo local do autor. O plano de implementação seguiu as entregas 0 a 5 descritas nesse material.

> Perguntas gerenciais **Q01–Q15** ≠ indicadores de qualidade **Q1–Q3**. Esta auditoria usa sempre os dois dígitos para perguntas.

## 1. Estado encontrado (baseline, antes de qualquer alteração)

| Item | Resultado |
|---|---|
| Branch / commit | `main` em `aaef6ed` (“v0.2.0”), árvore limpa; documentos acadêmicos da fase final fora do versionamento |
| Diferença em relação ao ZIP v0.1 | O commit já continha a v0.2.0 de 18/11 (consulta GTFS, auditoria por snapshot, 29 testes). O ZIP v0.1 original (69 entradas, 19 testes) é histórico; nada dele foi reaplicado |
| Ambiente | Windows 11, Python 3.10.8 canônico, FastAPI 0.136.3, Pydantic 2.12.5, pytest 9.0.1, Playwright 1.61.0, tzdata 2025.2, Node (para `node --check`) |
| `python -m pytest -q` | **29 passed** (baseline real, não presumido) |
| Banco local | `runtime/sigtp.sqlite3` com schema v0.1/v0.2.0 (sem controle de versão), feeds `DEMO_2026_FAKE` e `GTFS_557a3f15fb06a024` |

### Lacunas confirmadas no código da v0.2.0

- `trips` era usado como se fosse viagem; não havia instância diária (C09) nem data de serviço.
- `operational_events` referenciava `trip_id` recorrente — impossível saber de qual dia era o evento.
- Sem itinerário explícito, sem distância (C07), sem `shapes.txt`, `agency.txt`, `feed_info.txt`, `pickup_type`/`drop_off_type`, `timepoint`, `location_type`/`parent_station`.
- Sem fuso da agência: horários >24h eram exibidos, mas não convertidos em instantes.
- Schema aplicado com `CREATE TABLE IF NOT EXISTS`, sem migrations nem backup.
- Catálogo com 12 perguntas (fase 3); o documento v4.0 tem 15.

## 2. O que a Entrega 1 implementou (com evidência)

| Requisito da Entrega 1 | Implementação | Teste que comprova |
|---|---|---|
| Migrations versionadas + backup | `backend/sigtp/migrate.py`, `migrations/0001_baseline_v01.sql`, `0002_v02_dominio.sql`; backup pela API de backup do SQLite com `integrity_check` e contagem por tabela | `test_migration_from_v01_database_keeps_data_and_marks_legacy_events`, `test_fresh_database_applies_all_migrations`; migração real do `runtime/sigtp.sqlite3` (seção 4) |
| A. C05/C07 itinerário e distâncias | `backend/sigtp/itinerary.py` | `test_c07_*` (6 testes) |
| B. C25/C26/C09 instâncias datadas | `timeutil.py`, `materialize.py` | `test_c09_*`, `test_timezone_and_dst_follow_gtfs_reference` (4 casos) |
| C. C11/C27 execução e passagens | `execution.py` + gatilhos SQL | `test_c11_*`, `test_c27_*`, `test_absence_of_evidence_is_not_cancellation`, `test_vehicle_cannot_overlap_two_current_executions` |
| D. C18/C19/C23/C30 e mapeamento C01–C34 | `indicators.py`, `catalog.py` (`CLASSES`) | `test_iptc_series_preserved_without_invented_numerators`, `/api/v2/classes` |
| E. API v2 e painel | `api_v2.py`, `frontend/operations.js` | `test_api_v2_contracts`, `test_operations_tab_renders_without_console_errors[1280/375]` |
| Importador GTFS ampliado | `gtfs.py` | `test_import_v02_fields_*`, `test_import_v02_validation_rolls_back[4]`, `test_feed_without_timezone_cannot_materialize` |
| Demo offline determinística | `scripts/build_demo_v02.py` → `datasets/demo_v02/` | todos os testes acima usam essa demo |

## 3. Decisões que um revisor deve conhecer

1. **Distância sem shape fica NULL.** O Word v4.0 diz “sem geometria, registrar nulo e método indisponível”; o plano de implementação admite Haversine como *fallback rotulado*. Conciliação: a coluna oficial `cumulative_distance_m` fica NULL e a linha reta vai para `approx_straight_line_m`, rotulada como aproximação. Nenhum cálculo usa essa coluna.
2. **Projeção ambígua fica NULL.** A atribuição das paradas ao shape é global e ordenada (programação dinâmica). Se outra posição distante ao longo do traçado tem custo praticamente igual (margem de 5 m), a ocorrência é marcada `ambiguous_projection` e a distância não é registrada.
3. **`shape_dist_traveled` não é convertido.** O valor do produtor é guardado e só serve para *verificar* a unidade (`distance_unit_check`).
4. **Instantes pela regra GTFS “meio-dia − 12 h”.** Em dias de troca de horário de verão isso difere da meia-noite local; a especificação é seguida literalmente (testado com `America/New_York`). São Paulo não tem horário de verão desde 2019.
5. **Feed sem fuso não materializa.** Feeds importados antes da v0.2 e o laboratório v0.1 ficaram sem fuso (não foi inventado). Para materializar: reimportar com `agency.txt` ou `--timezone`.
6. **Escrita de execução só via CLI local.** Não há endpoint HTTP de escrita de execução sem autenticação (RBAC é v0.5). A API v2 só lê, mais a materialização idempotente.
7. **Fonte sintética não grava em feed real, e vice-versa.** Validado em `execution._check_source`.
8. **Eventos v0.1** (`operational_events`) ficaram `LEGACY_UNRECONCILED`, sem inferir data de serviço.
9. **Série IPTC**: adicionados os recortes distritais Parelheiros (78/79 %) e Marsilac (31/31 %), conforme o documento v4.0 e a pesquisa de 18/11/2026. **Não houve reconferência online nesta sessão.** A URL de 2023 foi corrigida de `/sptrans` para a página do relatório. Grupos de comparabilidade: `IPTC_2023_2024` e `IPTC_2025_metodo_atualizado`.

## 4. Migração do banco local real

```
antes:  feeds = GTFS_557a3f15fb06a024, DEMO_2026_FAKE; sem schema_migrations
migrate: {'applied': ['0002_v02_dominio.sql'], 'baseline_detected': True,
          'backup': 'runtime/backups/sigtp.20261202T191517696019Z.pre-0002.sqlite3'}
depois: schema_migrations = 0001 (baseline detectada), 0002; PRAGMA integrity_check = ok
        itinerários derivados: 4 + 4 (legados) + 4 (demo v0.2); fuso dos legados = NULL
```
Rollback: parar a API e copiar o arquivo de `runtime/backups/` sobre `runtime/sigtp.sqlite3`.

## 5. Rastreabilidade — classes C01–C34

Fonte única: `backend/sigtp/catalog.py` (`CLASSES`), exposta em `GET /api/v2/classes` e exportada em `docs/MATRIZ_RASTREABILIDADE_V02.csv`.

| Status | Classes |
|---|---|
| IMPLEMENTADO | C05, C07, C08, C09, C11, C18, C19, C23, C25, C26, C27, C30, C31 |
| PARCIAL | C02 (agencies), C03 (zones sintéticas), C04 (routes), C06 (stops), C10 (vehicles mínimo), C20 (audit_log), C24 (evidência textual) |
| NÃO IMPLEMENTADO | C01, C12, C13, C14, C15, C16, C17, C21, C22, C28, C29, C32, C33, C34 |

Não foram criadas tabelas vazias para classes sem dado ou fluxo (diretriz D da Entrega 1).

## 6. Perguntas Q01–Q15

| Status | Perguntas |
|---|---|
| IMPLEMENTADO_DEMO | Q04 (O1/Q2 por data de serviço, execução sintética) |
| PARCIAL | Q01, Q03, Q06, Q12 |
| NÃO IMPLEMENTADO | Q02, Q05, Q07, Q08, Q09, Q10, Q11, Q13, Q14, Q15 |

Detalhe e condicionantes: `GET /api/v2/questions`.

## 7. Indicadores

| Código | Situação |
|---|---|
| L1, L2 | `PUBLISHED_SECONDARY` (transcrição SPTrans, sem numerador/denominador) |
| O1, Q2 | `CALCULATED` por data de serviço; na demo, natureza `SINTETICO` |
| A1–A8, O2–O4, G1, Q1, Q3 | `NOT_CALCULABLE` — fichas registradas em C23 com status `SPECIFIED_NOT_IMPLEMENTED` |
| 11.2.1 | Não calculado como indicador oficial |

## 8. Regras R01–R16

IMPLEMENTADO: R02, R03, R04, R05, R06, R09, R11, R12, R13, R14. PARCIAL: R01, R07, R15. NÃO IMPLEMENTADO: R08 (RBAC), R10 (aprovação), R16 (ações). Evidência por regra em `GET /api/v2/rules`.

## 9. Processos P01–P11

P02 (rede versionada, ordem, distâncias), P03 (calendário, modelo, geração diária) e P04/P05 (execução e conciliação por instância, idempotência, revisões) têm fatia executável. P06 calcula apenas O1/Q2. P01 e P07–P11 seguem documentais.

## 10. Verificação

Ver `VERIFICACAO_AMBIENTE.md` (seção v0.2.1) para comandos, contagens e resultados.


## 11. Adendo v0.6.0 (02/12/2026)

As entregas v0.3 a v0.6 foram implementadas depois desta auditoria; o detalhamento está em `docs/16_ENTREGAS_V03_V06.md`. Rastreabilidade atualizada (fonte: `backend/sigtp/catalog.py`, exportada em `docs/MATRIZ_RASTREABILIDADE_V02.csv`):

- Classes: 23 implementadas, 6 parciais (C02, C04, C06, C10, C12, C20), 5 não implementadas (C01, C13, C22, C33, C34).
- Perguntas: Q02–Q07 e Q09 implementadas com demo; Q08, Q10 e Q12 implementadas; Q01 e Q11 parciais; Q13–Q15 não implementadas.
- Indicadores: L1/L2 publicados; A1–A5, O1–O4, G1, Q1–Q3 implementados; A6, A7, A8 e 11.2.1 não calculados.
- Regras: 13 implementadas; R01, R07 e R08 parciais.
