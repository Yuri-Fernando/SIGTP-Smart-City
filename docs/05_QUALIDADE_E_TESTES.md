# 05 — Plano de validação e critérios de qualidade

## 1. Testes existentes

- `test_geo.py`: identidade de distância, valor aproximado 1 grau, média ponderada, sem população -> N/D, monotonicidade do cenário, raio inválido.
- `test_seed_api.py`: separação entre publicação e simulação, API e OpenAPI, parâmetros de POST, ordenação, IDs inexistentes.
- `test_gtfs.py`: filtro ônibus versus trem, idempotência SHA, GTFS acima de 24h, transação reversível em dado incorreto, rejeição de calendário ausente.
- `test_schedule.py`: dias úteis/fim de semana, `calendar_dates` adicionando/removendo serviço, consulta parametrizada por data de serviço.

### Comando

```bash
python -m pip install -r backend/requirements-dev.txt
python -m pytest -q
```

**Baseline de testes:** 19 aprovados no ambiente da geração em 18/11/2026. Não substituir esse relato por alegações de CI: ainda não há GitHub Actions provisionado, nem ambiente Windows testado nesta geração.

## 2. Fluxo de aceitação local

1. Rode a suite, gere os CSVs e o ZIP e importe em um banco vazio em `runtime/`.
2. Abra a API e confirme a presença da fixture nativa, do ZIP sintético e dos indicadores documentais. Reimporte o ZIP e verifique o mesmo identificador.
3. Em Programação GTFS, confira SHA-256, janela declarada, rotas e paradas. Consulte o dia de serviço 2026-11-18 às 06h, depois 2026-11-21 para o cenário sem serviço.
4. Verifique `/openapi.json`, altere o raio no laboratório, simule um ponto e limpe o cenário. Repita em 1280 px e 375 px.

### Checagens adicionais antes de dados reais

| Módulo | Teste negativo | Teste de aceitação |
|---|---|---|
| GTFS | Zip bomb, muitos arquivos, encoding, campos ausentes, trips duplicadas | Snapshot só importado se íntegro e datado |
| Calendário | Exceptions em feriados, `24:xx`, frequência, serviços de variantes | Datas específicas batem com operadora |
| Geoespacial | CRS errado, polígonos inválidos, stop isolado, barreira | Metros reais e sem dupla contagem |
| AVL | GPS ausente, duplicado, atraso de ingestão, teleporte | Cobertura temporal e fonte explícita |
| Indicadores | Denominador zero, lacuna de dados, mudança de metodologia | Reprodutibilidade e logs |
| Acessibilidade | Rotas impossíveis, passagens bloqueadas, declive | Auditoria manual e amostra verificada |
| Segurança | Token em log, acesso indevido, enumeração de dados pessoais | RBAC auditado, testes OWASP |
| UI | Interface Swagger indisponível sem CDN, tela móvel, classificação de fonte pouco clara | Sem misturar real e demo, acessibilidade WCAG |
| Carga | Importação com 1M+ linhas, queries espaciais por distrito | SLAs acordados e custo quantificado |

## 3. Data quality

Em cada fonte reportar: completude, integridade referencial, validade geográfica, unicidade dos IDs, vigência temporal, consistência entre arquivos, pontualidade de atualização, origem e método, possibilidade de reproduzir cálculo e autorização de uso. Uma medição confiável requer denominador verificável e versão cartográfica associada.

**Proposto:** manter `dq_run`, `dq_rule`, `dq_result` com ID do lote, severidade, total, casos inválidos, procedimento de correção, operador, data e hash de evidência. Falhas graves bloqueiam publicação; avisos permitem publicação com ressalvas.

## 4. Reprodutibilidade

- Cada execução deve referir `source_sha256`, `schema_version`, `metric_version`, `run_id`, data, timezone e parâmetros.
- Registrar a versão de todos os dados, inclusive população e fronteiras administrativas.
- Evitar consultas que mudem silenciosamente quando feed de GTFS passa a apontar para a versão mais recente.
- Dados simulados jamais devem ser incorporados em baseline municipal.

## 5. Aceite da fase 0

`python -m pytest`: sucesso; `GET /api/health`: `ok`; navegador abre `/`; interface distingue evidência pública e simulação; `/api/observed` apresenta fontes; cenário nunca muda indicadores SPTrans; prova de importação transacional com GTFS de teste.

## 6. Observabilidade futura

Expor métricas: taxa de erro HTTP, latência p50/p95, quantidade de snapshots, atraso do feed, taxa de mensagens inválidas, percentuais de zonas/viagens observadas, disponibilidade, cobertura de testes e taxa de exclusão por método. Alertar para ruptura de série, dado ausente e mudança de checksum. Evitar registrar token e dados pessoais em métricas e traces.
