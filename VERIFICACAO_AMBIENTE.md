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
