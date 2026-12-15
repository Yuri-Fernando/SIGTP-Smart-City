# Verificação da versão 0.2.0 — 18/11/2026

Execução no Windows com Python 3.10, usando os arquivos da própria pasta do projeto no G:.

| Checagem | Resultado |
|---|---|
| Dependências e `python -m pytest -q` | 29 testes passaram, incluindo importação antes do primeiro bootstrap, reversão de transação, calendário e paginação |
| Geradores CSV e ZIP | 9 paradas, 4 rotas, 16 viagens e 8 zonas na fixture. Duas gerações do ZIP produziram o mesmo SHA-256 |
| CLI GTFS | ZIP marcado como sintético. O snapshot tem 4 rotas, 9 paradas, 16 viagens e 72 registros de passagem. A reimportação retornou o mesmo identificador |
| API HTTP local | Saúde OK, dois snapshots e oito indicadores publicados. OpenAPI 3.1 e Swagger UI abertos no navegador |
| Programação de teste | 34 passagens às 06h em 18/11/2026 e zero às 06h em 21/11/2026. Conferidos inventário, troca de snapshot, rotas, paradas e paginação |
| Chromium a 1280 px e 375 px | Cinco abas, sem rolagem horizontal da página. Raio, cenário no mapa e limpeza conferidos. Dashboard sem erros no console e sem requisições externas |
| Sintaxe JavaScript | `node --check` passou para os dois scripts do frontend |
| Docker | `docker compose config --quiet` passou. Inicialização aguardando o daemon local do Docker Desktop |

Snapshot `GTFS_557a3f15fb06a024`.

SHA-256 `557a3f15fb06a0245184b5dac117e3814fd88f36c357730264f184bab8495fb1`.

As capturas verificadas estão em [docs/images](docs/images/). A aceitação com feed municipal autorizado, dados observados e carga representativa está no [roteiro de evolução](docs/09_EVOLUCAO_PRODUTO.md).


# Verificação da versão 0.2.1 — 01–02/12/2026

Windows 11, Python 3.10.8 canônico, FastAPI 0.136.3, Pydantic 2.12.5, pytest 9.0.1, Playwright 1.61.0 (Chromium), tzdata 2025.2. Projeto executado na pasta do Google Drive (G:).

| Checagem | Comando | Resultado |
|---|---|---|
| Baseline antes de alterar | `python -m pytest -q` | 29 passaram |
| Suíte completa v0.2.1 | `python -m pytest -q` | **61 passaram** (29 + 30 aceite + 2 UI). ~4–6 min no Drive; o tempo é E/S do Drive |
| Gerador demo v0.2 | `python scripts/build_demo_v02.py` | 9 tabelas GTFS + 2 CSV simulados + ZIP determinístico |
| Migração do banco real | `migrate('runtime/sigtp.sqlite3')` | baseline 0001 detectada; 0002 aplicada; backup `runtime/backups/sigtp.20261202T191517696019Z.pre-0002.sqlite3`; `integrity_check = ok` |
| Seed idempotente | `PYTHONPATH=backend python -m sigtp.seed` (2×) | sem duplicação |
| Importação ZIP v0.2 | `python scripts/import_gtfs.py datasets/demo/demo_v02_gtfs_sintetico.zip --source ... --license-status confirmed_redistributable` | `GTFS_c831b423d249cb0a`, marcado sintético, fuso America/Sao_Paulo, 3 rotas, 8 paradas, 10 viagens, 2 shapes, 4 itinerários; reimportação → `already_imported` |
| Materialização CLI | `python scripts/materialize.py GTFS_c831b423d249cb0a --from 2026-12-01 --to 2026-12-31` (2×) | 181 criadas; 2ª execução: 0 criadas, 181 presentes |
| Feed sem fuso | `python scripts/materialize.py GTFS_557a3f15fb06a024 ...` | recusado com mensagem explícita |
| C07 demo | — | CIRC-01: 0 / 600 / 1.100 / 1.700 / 2.200 m (PA repetido nas ocorrências 1 e 5); EX-550 V1: 0 / 600 / 1.400 / 2.000 / 2.800 m; EX-777 sem shape: NULL |
| C09 demo | — | E55-N2440 (serviço 01/12, 24:40–25:10) → `2026-12-02T00:40–01:10-03:00`, data civil 02/12; 25/12 sem viagens (exceção); EVT só em 09/12 |
| O1/Q2 demo 01/12 | `GET /api/v2/feeds/DEMO_V02_SINTETICO/operations?service_date=2026-12-01` | 8 elegíveis; 2 concluídas, 1 parcial, 1 cancelada confirmada, 4 sem evidência → O1 25,0 %, Q2 50,0 % (SINTETICO) |
| UI Chromium 1280/375 px | `test_ui_playwright.py` | aba Operação renderiza; sem erro de console, sem requisição externa, sem rolagem horizontal. Capturas: `docs/images/operacao-desktop.png`, `operacao-mobile.png` |
| Sintaxe JS | `node --check frontend/*.js` | ok |
| Linux / Docker | — | **não executado nesta sessão** (sem ambiente Linux; Docker Desktop não iniciado). `run_linux.sh` e `Dockerfile` não mudaram de estrutura; `tzdata` adicionado ao requirements |


# Verificação das versões 0.3.0 a 0.6.0 — 02/12/2026

Mesmo ambiente (Windows 11, Python 3.10.8). Docker Desktop desligado (PostGIS não verificável; ver ADR-003).

| Checagem | Comando | Resultado |
|---|---|---|
| Suíte completa | `python -m pytest -q` | **79 passaram** (61 + 16 de v0.3–v0.6 + 2 de UI da aba Acesso) |
| Sintaxe | `node --check frontend/*.js`; `python -m compileall backend/sigtp scripts` | ok |
| Migração do banco real | `migrate('runtime/sigtp.sqlite3')` | 0003, 0004 e 0005 aplicadas; backup `runtime/backups/sigtp.20261202T222312889748Z.pre-0003.sqlite3`; `integrity_check = ok` |
| Demo territorial | `python scripts/build_demo_v04.py` | 1.502 segmentos, 783 nós, 2 componentes, 30 barreiras; 181 zonas; 543 linhas de população |
| A1 reprodutível (CLI) | `python scripts/sigtp_cli.py access ... --date 2026-12-01 --report relatorio_a1.md` | A1 = 37,74 % (27.016 / 71.590), sensibilidade 20,32 / 37,74 / 41,70 %, SINTETICO |
| ETL via CLI | `python scripts/sigtp_cli.py etl-gtfs datasets/demo/demo_v02_gtfs_sintetico.zip --source "Demo v0.2" --synthetic` | CURATED, manifest gravado |
| Olho Vivo sem token | `python scripts/sigtp_cli.py olhovivo-collect --source-id SRC_X` | `BLOCKED_BY_CONFIGURATION`, código de saída 3, nenhuma requisição |
| Backup manual | `python scripts/sigtp_cli.py backup` | cópia verificada em `runtime/backups/` |
| UI Chromium 1280/375 px | `test_ui_playwright.py` | abas Operação e Acesso sem erro de console, sem requisição externa e sem rolagem horizontal; capturas `docs/images/acesso-*.png` |
| Linux / Docker / CI | — | **não executados nesta revisão** |


# Verificação da versão 0.7.0 — 15/12/2026

| Checagem | Resultado |
|---|---|
| Acesso às fontes públicas | IBGE (FTP e API), GeoSampa (WFS) e OSM (Overpass, espelho `overpass.private.coffee`) responderam; Overpass principal e outros espelhos falharam (502/504/erro de banco) |
| Portal SPTrans | páginas públicas acessíveis; **GTFS e Olho Vivo exigem cadastro de desenvolvedor**: não obtidos |
| Download e validação | 7 arquivos com SHA-256 registrado; soma dos setores = total do distrito (11.424 e 152.665) |
| ETL real | 6 execuções `CURATED`, 0 em quarentena (96 distritos, 506 setores, 267.066 nós, 1.261 pontos) |
| Reprodutibilidade | `run_real_pipeline.py --fresh` do zero → números idênticos à rodada anterior |
| Índice espacial | resultado igual à busca por força bruta em 240 consultas |
| Resultados | A1C 73,65 % / 42,74 %; L1R 73,71 % / 41,12 % (Parelheiros / Marsilac); ver `docs/resultados/` |
| Testes | **85 aprovados** (79 anteriores + 6 novos de dados reais/índice espacial) |
| Linux / Docker / CI | não executados nesta revisão |

| Município inteiro (L1R) | 26.889 setores, 22.591 pontos, 96 distritos: **95,8 %** (SPTrans publicou 95,2 % em nov/2024); menores: Marsilac 41,1 % e Parelheiros 73,7 % |
