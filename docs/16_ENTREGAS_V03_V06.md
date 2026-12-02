# Entregas v0.3 → v0.6 — o que foi implementado, como foi verificado e o que depende de terceiros

Data: 02/12/2026. Todas as demonstrações usam dados **sintéticos** (`DEMO_V02_SINTETICO`, território `DEMO`, rede `DEMO_WALK_V04`). Nenhum dado real foi baixado ou coletado: o GTFS oficial da SPTrans exige aceite de termos pelo autor, e a API Olho Vivo exige token individual. Os caminhos para esses dados estão implementados e testados com fixtures, e o estado fica explícito (`BLOCKED_BY_CONFIGURATION`).

## v0.3.0 — Dados e ETL (Entrega 2)

| Item do plano | Implementação | Verificação |
|---|---|---|
| Snapshot raw imutável + SHA-256 | `etl.store_raw`: cópia única em `<db>/raw/<sha256>.<ext>`; recusa continuar se o arquivo raw foi alterado | `test_etl_raw_manifest_curated_and_idempotent` |
| Manifest | Hash, bytes e linhas por arquivo, relatório de validação, camadas; em `etl_runs.manifest_json` e `<db>/manifests/<sha>.json` | idem |
| Camadas raw → validado → curado, idempotência | `run_gtfs_etl`: validação completa antes de curar; reexecução → `ALREADY_CURATED` | idem |
| Quarentena | `etl_quarantine` com arquivo, linha, regra e detalhe; nada é curado se houver problema bloqueante | `test_etl_quarantines_invalid_snapshot_without_curating` |
| Relatório de validação (não bloqueante) | Arquivos recomendados ausentes, falta de fuso, paradas sem uso, viagens sem shape, shapes órfãos, calendário além de `feed_end_date` | manifest |
| Território C03 | `territory.load_zones`: GeoJSON EPSG:4326 (Polygon/MultiPolygon, furos), centróide e área por projeção local, nível, versão, ano de malha | `test_territory_loaders_quarantine_and_metrics` (quadrado de 200 m = 40.000 m² ± 1 %) |
| População C28 | `territory.load_population`: dimensão/categoria (total, sexo, idade, deficiência), não alocável, método de alocação; tudo-ou-nada | idem |
| Olho Vivo | `olhovivo.OlhoVivoClient`: token via `SPTRANS_OLHOVIVO_TOKEN`, sessão com cookie, intervalo mínimo, backoff exponencial, cache; `parse_positions` e `store_positions` (C12 idempotente, só `REAL_OBSERVADO`, `UNRECONCILED`) | `test_olhovivo_blocked_without_token_and_robust_with_fake_transport` (transporte falso; **nenhuma chamada real**) |
| Q1 completude | `etl.q1_completeness`: válidos ÷ recebidos por execução | `GET /api/v2/indicators/q1` |
| Validador oficial MobilityData | **Não executado** (requer Java/ferramenta externa) | pendente na carga real |

## v0.4.0 — GIS e indicadores reprodutíveis (Entrega 3)

| Item do plano | Implementação | Verificação |
|---|---|---|
| Rede caminhável C21/C29 | `walknet.load_walk_network`: vértices unificados (1e-7°), comprimento em metros, sentido, barreiras armazenadas e excluídas do roteamento, componentes conexos e participação do maior | `test_walk_network_topology_and_hand_calculated_path` (2 componentes, 30 barreiras) |
| A1 pela rede (≤ 500 m) | `access.evaluate`: Dijkstra multiorigem a partir de paradas com **embarque** (`pickup_type ≠ 1`) e ≥ 1 partida na data; população no centróide da zona com *snap* ≤ 100 m; não alocáveis no denominador; cobertura mínima de 80 % | `test_a1_walk_vs_straight_line_with_hand_checked_zones` |
| Oráculo manual | Z0602 a 100 + 300 + 14,1 = **414,1 m** de PA; Z0504 a 498 m de PB em linha reta, mas **não alcançada** por causa do rio | idem |
| Linha reta separada | `straight_line_comparison` só informativo, nunca gravado como A1 | idem |
| A2 por janela, A3 equidade | A2 = partida na janela; A3 = A1(periferia) − A1(referência) em p.p. | `test_a2_a3_strata_sensitivity_and_persistence` |
| Estratos C28 | A1 por `sexo:feminino` com denominador próprio (52 %), sem somar dimensões | idem |
| Sensibilidade | 400 / 500 / 600 m (monotônica) | idem |
| C17 → C18/C30 | `access.persist`: medição C17 e resultado C18 com fontes de oferta, rede e população; idempotente | idem |
| A5, O2, O3, O4 | `opsmetrics`: programado × observado separados; percentis *nearest-rank*; O2 com tolerância marcada como **parâmetro de demonstração não aprovado**; O3 só com pares correspondentes, pares não conciliados reportados | `test_operational_metrics_hand_calculated` (O4 = 16,17 / 31,5 min; O2 = 3/3, P50 = 20 s) |
| Q3 auditabilidade | resultados C18 com fonte, método, valor e contagens (ou justificativa) ÷ total | idem |
| Exportação CSV/GeoJSON com proveniência | `GET /api/v2/access/export` | `test_analytics_api_and_exports` |
| Painel GIS | Aba "Acesso e cenários": zonas por status, rede com barreiras, sensibilidade, exportações | `test_analytics_tab_renders_*` (1280/375 px) |
| PostGIS | **Adiado** — ver ADR-003 (Docker indisponível; sem rede real) | — |

Resultados na demo (01/12/2026, 500 m): **A1 = 37,74 %** (27.016 / 71.590 hab.); em linha reta seria 53,81 %; sábado 05/12 = 18,23 %; A2 7h–9h = 30,96 %; A3 = −46,31 p.p. (periferia 6,12 % × referência 52,43 %); sensibilidade 20,32 / 37,74 / 41,70 %; 500 hab. não alocáveis; cobertura avaliada 99,3 %.

## v0.5.0 — Operação, governança e intervenções (Entrega 4)

| Item do plano | Implementação | Verificação |
|---|---|---|
| RBAC | Perfis do documento (seção 4.1), matriz `PERMISSIONS`, chaves PBKDF2 com revogação | `test_keys_are_hashed_and_revocable` |
| P07 ocorrências C15 | protocolo `OC-AAAAMMDD-NNNNN`, escopo obrigatório, descrição minimizada, transições válidas | `test_full_workflow_p07_to_p10_with_rbac` |
| P08 decisão humana | só gestor, justificativa obrigatória (aplicação + CHECK) | idem + `test_separation_of_duties_and_db_checks` |
| P09 execução com evidência C24 | início só se aprovada; conclusão exige evidência | idem |
| P10 verificação | outro ator (separação de funções) | idem |
| C14 vistorias + A4 | checklist booleano, validade, A4 e taxa de vistoria; "não vistoriado ≠ acessível" | `test_assessments_a4_and_authenticated_execution` (A4 = 50 %, 2/8 vistoriadas) |
| G1 | ações aprovadas com prazo no período verificadas até o prazo | idem workflow (1/1) |
| Ingestão autenticada de execução | `POST /api/v2/executions` só para operadora | idem |
| Limite de taxa, logs minimizados | `RateLimiter` (janela deslizante); auditoria com ator | `test_rate_limiter_sliding_window` |
| Supressão de células pequenas | resumo público Q10 com `<3` | workflow |
| Backup/restore | `sigtp_cli.py backup` (API de backup do SQLite com verificação) | manual |
| Map matching AVL → C09 | **Não implementado** (sem AVL real autorizado) | — |

## v0.6.0 — Otimização e previsão (Entrega 5, com salvaguardas)

| Item do plano | Implementação | Verificação |
|---|---|---|
| Otimização de frequências | `scenario.frequency_scenario`: mochila de múltipla escolha resolvida **exatamente** por programação dinâmica; veículos = ⌈ciclo/intervalo⌉; pontuação = população alcançada a pé × frequência limitada; peso opcional de equidade; fronteira de Pareto frota × pontuação | `test_frequency_scenario_is_simulation_within_fleet` |
| Salvaguarda | Saída rotulada `SIMULACAO`; nada é gravado; sem demanda, custo, capacidade viária ou escala de condutores | idem (instâncias iguais antes/depois) |
| Previsão | `forecast.evaluate_baselines`: só **baselines** (ingênuo e sazonal ingênuo), *rolling origin* sem vazamento, MAE/RMSE por dobra; recusa série sintética sem rótulo explícito; `INSUFFICIENT_DATA` abaixo de 3 estações + dobras | `test_forecast_harness_only_baselines_and_guards` |
| Modelo de ML treinado | **Não treinado** — sem série real; qualquer modelo futuro precisa superar os baselines nas mesmas dobras | — |
| RAG / assistente | **Não implementado** (fora da prioridade; exigiria fontes rastreáveis reais) | — |

Cenário na demo (frota 8, peso 1×): CIRC-01 a cada 10 min (3 veículos), EX-550 a cada 15 min (5 veículos), EX-777 sem serviço; pontuação 24.451. É um exercício sobre dados inventados, não uma recomendação.

## Comandos

```bash
python scripts/build_demo_v04.py                     # território e rede sintéticos (determinístico)
python scripts/sigtp_cli.py etl-gtfs datasets/demo/demo_v02_gtfs_sintetico.zip --source "Demo" --synthetic
python scripts/sigtp_cli.py access --territory DEMO --zone-version demo-v0.4 --network-id DEMO_WALK_V04 \
       --feed DEMO_V02_SINTETICO --date 2026-12-01 --report relatorio_a1.md
python scripts/sigtp_cli.py scenario --territory DEMO --zone-version demo-v0.4 --network-id DEMO_WALK_V04 \
       --feed DEMO_V02_SINTETICO --date 2026-12-01 --fleet 8
python scripts/sigtp_cli.py actor-create "Gestora de teste" --role gestor
python scripts/sigtp_cli.py olhovivo-collect --source-id SRC_AVL     # retorna BLOCKED_BY_CONFIGURATION sem token
```
