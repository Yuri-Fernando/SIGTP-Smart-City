# ADR-002 — Mapeamento GTFS Schedule → domínio SIGTP (C05, C07, C25, C26, C09, C11, C27)

- Status: aceito (v0.2.1, 02/12/2026)
- Contexto: parecer final do professor (esclarecer C07 distância e C09 data); documento v4.0, seção 6.1

## Mapeamento

| GTFS | Classe SIGTP | Tabela | Regra |
|---|---|---|---|
| `agency.txt` | C02 (parcial) | `agencies` | `agency_timezone` obrigatório e único por feed → `feeds.timezone` |
| `routes.txt` | C04 (parcial) | `routes` | só ônibus (`route_type` 3 ou 700–799) |
| `stops.txt` | C06 (parcial) | `stops` | `stop_times` só pode usar `location_type` 0; `parent_station` deve ser `location_type` 1 |
| `shapes.txt` | geometria do C05 | `shapes` | pontos ordenados; `shape_dist_traveled` guardado como valor do produtor |
| padrão de `trips` + `stop_times` | **C05 Itinerário** | `itinerary_versions` | padrão = linha + sentido + shape + sequência de (parada, pickup_type, drop_off_type). **Não** agrupa só por `route_id`/`direction_id`. Versão = snapshot do feed |
| ocorrência em `stop_times` | **C07 ParadaItinerário** | `itinerary_stops` | PK própria; `UNIQUE(itinerário, sequence)`; o ponto pode repetir |
| `trips.txt` | **C25 ModeloViagem** | `trip_models` | recorrente; início/fim em segundos de serviço |
| `stop_times` horários | **C26 HorárioProgramadoParada** | `scheduled_stop_times` | por ocorrência C07; `exact` / `approximate` (`timepoint=0`) / `not_provided` (sem interpolação) |
| `calendar.txt` | C08 | `calendar` | fuso no snapshot |
| `calendar_dates.txt` | C31 | `calendar_dates` | adição/remoção aplicadas antes de gerar C09; feeds só com `calendar_dates` são válidos |
| (derivado) | **C09 ViagemProgramada** | `scheduled_trip_instances` | `UNIQUE(modelo, data_de_serviço)`; job idempotente |
| (fonte operacional) | **C11 ExecuçãoViagem** | `trip_executions` | sempre ligada à instância datada |
| (fonte operacional) | **C27 PassagemObservadaParada** | `observed_stop_passages` | FK para a ocorrência C07 do itinerário da instância (gatilho) |
| `frequencies.txt` (ônibus) | — | — | recusado: horários-modelo não são partidas programadas |
| GTFS-Flex, GTFS-RT, `transfers`, `pathways`, `fare_*` | — | — | fora do escopo v0.2; listados como ignorados no relatório do snapshot |

## C07 — como a distância é obtida

1. **Grandeza**: comprimento ao longo da geometria do itinerário do ônibus. Não é distância caminhável (A1) nem raio (IPTC).
2. **Com shape**: comprimento esférico da polilinha (R = 6.371.008,8 m, erro típico < 0,5 % em escala urbana). Cada parada é projetada no segmento mais próximo (projeção local equiretangular). Candidatas a até 60 m são agrupadas ao longo do traçado.
3. **Ordem e loops**: escolha global por programação dinâmica, com a posição ao longo do traçado não decrescente na ordem das ocorrências. Em um circular A→B→C→D→A, o primeiro A fica em 0 m e o último no fim do traçado.
4. **Ambiguidade**: se outra posição a mais de 120 m ao longo do traçado tiver custo total até 5 m pior, a ocorrência fica NULL (`ambiguous_projection`). O mesmo vale se ela estiver fora da tolerância (`off_shape`) ou se pular a ordem.
5. **Origem**: 0 m na primeira ocorrência válida (`origin_sequence`). Trecho = acumulada − acumulada anterior; NULL se a anterior for NULL.
6. **Sem shape**: distância NULL e método `unavailable`. A linha reta entre paradas consecutivas fica só em `approx_straight_line_m`, rotulada como aproximação.
7. **`shape_dist_traveled`**: nunca é assumido em metros. Compara-se a amplitude do produtor com o comprimento medido → `producer_values_consistent_with_meters`, `..._kilometers`, `producer_unit_inconsistent_or_unknown` ou `producer_values_absent`.

## C09 — data de serviço e instantes

- Horário GTFS → segundos desde a referência do dia de serviço (aceita > 24 h; sem módulo 24).
- Referência = meio-dia local da data de serviço − 12 h, no fuso `agency_timezone` (regra da especificação GTFS; correta em dias de troca de horário).
- Instante = referência + segundos, calculado em UTC (sem `datetime` ingênuo). São gravados UTC, horário local com offset e **data civil** separada da data de serviço.
- Exemplo testado: 25:10:00 do serviço de 01/12/2026 em `America/Sao_Paulo` → `2026-12-02T01:10:00-03:00` (UTC `04:10Z`), data civil 02/12.

## C11/C27 — estados e evidência

- Estados: `COMPLETED`, `PARTIAL`, `CANCELLED_CONFIRMED`, `INDETERMINATE`. Todos, exceto `INDETERMINATE`, exigem evidência (CHECK no banco).
- Sem registro algum = `NO_EVIDENCE` (derivado, nunca gravado como cancelamento).
- Revisões só por acréscimo; índice único parcial garante uma revisão vigente por instância.
- Idempotência por `ingest_key`; mesma chave com conteúdo diferente é rejeitada.
- Veículo opcional; um mesmo veículo não pode estar em duas execuções vigentes sobrepostas.
- Fonte `SINTETICO` só grava em feed sintético; `REAL_OBSERVADO` só em feed não sintético.

## Consequências

- (+) Os exemplos do Word (P1 0/0 m, P2 450/450 m; V01/V02 por data; 25:10 no dia seguinte) são reproduzíveis na demo e nos testes.
- (−) Feeds sem fuso declarado (legados) não materializam C09 até receberem `agency.txt` ou `--timezone`.
- (−) Variantes muito numerosas em feeds reais geram muitos itinerários. Métrica a acompanhar na v0.3 com o feed oficial.
