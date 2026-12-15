# Relatório SIGTP — acesso a ponto de ônibus cadastrado (dados reais, sem horários)

Gerado em 2026-12-15T15:07:54.934161+00:00. Natureza: PROXY_DERIVADO. **Não é o A1** (exige partidas) nem o 11.2.1.

Pontos: 1261 (GeoSampa); não encaixados na rede: 0. Rede: OSM_PARELHEIROS_MARSILAC_2026.

| Grupo | População avaliada | A pé pela rede ≤ 500 m (A1C) | Linha reta ≤ 500 m | Linha reta ≤ 300 m (L1R) | L1 SPTrans publicado |
|---|---|---|---|---|---|
| Marsilac | 11.424 | 42.7 % | 63.6 % | 41.1 % | 31% (nov/2024) |
| Parelheiros | 152.665 | 73.7 % | 90.7 % | 73.7 % | 79% (nov/2024) |
| TOTAL | 164.089 | 71.5 % | 88.8 % | 71.5 % | — |

O L1R usa o centróide do setor censitário (IBGE 2022) e o cadastro atual de pontos; o L1 da SPTrans usa a grade de 200 m ponderada por população e a rede de nov/2024. A comparação é informativa e não pretende igualdade.

## Fontes

- SRC_GEOSAMPA_PONTOS
- SRC_IBGE_CENSO2022_SETOR
- SRC_OSM_PEDESTRE

## Limitações

- Cadastro de pontos sem horários: não é A1 (exige oferta) nem o indicador oficial 11.2.1.
- População no centróide do setor censitário, sem desagregação intrasetor.
- Rede do OSM sem camada de barreiras; calçadas só quando mapeadas.
