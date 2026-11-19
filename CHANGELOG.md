# Changelog

## 0.2.0 — Fluxo local de programação e auditoria (18/11/2026)

- Q01, Q03, Q06, Q10 / P02, P03, P05, P11. Corrigido o carregamento da demonstração após uma primeira importação e adicionadas auditoria por snapshot e consulta GTFS no navegador.
- Backend, scripts, testes, frontend e documentação atualizados. Relatório de inventário e procedência com hash, calendário declarado e avisos de escopo. ZIP sintético reproduzível e reimportação idempotente.
- Q08 / P06. Laboratório esquemático com Leaflet local, atualização coordenada do raio e do cenário e N/D quando não há população. O método Haversine por centróide e os valores publicados da SPTrans foram preservados.
- Validação no Windows com 29 testes, importação idempotente, OpenAPI e Chromium em 1280 px e 375 px. Resultados em `VERIFICACAO_AMBIENTE.md`.
- O aceite com dados reais, o fuso da agência, as frequências, os shapes, o uso de malha caminhável e a carga metropolitana seguem na Entrega 1 e nas fases seguintes.

## 0.1.0 — Base do SIGTP (18/11/2026)

### Construído

- Backend FastAPI com endpoints documentados, dashboard, seed e storage SQLite.
- Dados SPTrans publicados 2023–2025, com origem/método em tabela própria.
- Rede de teste **inteiramente sintética**, gerador e GTFS ZIP fictício.
- Importador GTFS transacional offline, hash, filtro de ônibus, calendário de serviço e endpoints de feed.
- Proxy de cobertura por centróide e cenário geométrico, com avisos permanentes.
- Requisitos, arquitetura, indicadores, roadmap, pesquisa, riscos, prompts para Claude Code e 19 testes.

### Não entregue

- Feed oficial importado com validação de licença; população espacial real; rede caminhável; PostGIS; dados GPS; RBAC; APIs de escrita institucional; IA/otimização; deploy público.

### Limitação de validação

Testes de Python automatizados concluídos no ambiente de geração. Inspeção visual em browsers reais e carga de dados metropolitanos devem ser realizadas no ambiente de desenvolvimento.
