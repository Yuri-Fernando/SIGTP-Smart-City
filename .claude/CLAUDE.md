# Claude Code — instruções persistentes do SIGTP

**Projeto:** SIGTP Smart City, transporte urbano por ônibus, ODS 11 / Meta 11.2. Autor acadêmico: Yuri Fernando Dubbern.

## Contexto obrigatório

Consultar `README.md`, `PESQUISA_COMPLETA_E_MELHORIAS.txt`, `AGENTS.md`, `docs/01_ESPECIFICACAO_FUNCIONAL.md`, `docs/02_ARQUITETURA_E_DADOS.md`, `docs/03_METODOS_INDICADORES.md`, `docs/09_EVOLUCAO_PRODUTO.md` antes de modificar grandes módulos.

## Estado real de execução

- FastAPI, SQLite e frontend JavaScript local com laboratório esquemático e consulta GTFS por snapshot.
- Indicadores SPTrans observados **apenas como agregados transcritos de RIA 2023–2025**; sem dados brutos da rede do município.
- Fixture de rede, população e coordenadas **inventada** (marcação persistente). GTFS sintético ZIP incluído.
- Importador de GTFS local com validação, filtro de ônibus e auditoria por snapshot. Serviços de ônibus definidos em frequencies são recusados. Shapes, transfers e agency seguem na Entrega 1.
- Métrica demo é cobertura de população sintética por **centróide a uma distância Haversine**, que **não é** 11.2.1 ONU e não reproduz metodologia SPTrans.
- A aplicação não tem autenticação de produção, acesso Olho Vivo, PostGIS, IA ou avaliação de impacto causal.

## Primeira sequência de ações

1. Verificar árvore de arquivos e `python -m pytest -q`; não alterar nada sem inventário.
2. Ler `docs/09_EVOLUCAO_PRODUTO.md`. Iniciar **Entrega 1** com GTFS real legalmente adquirido, ou usar GTFS sintético até direitos confirmados.
3. Auditar importador GTFS para duplicatas, tamanhos, GTFS-Flex/GTFS-RT não cobertos, `frequencies.txt`, `agency.txt`, `shapes.txt`, `transfers.txt`, validação completa de `calendar_dates` e 24h+.
4. Estender o relatório de qualidade por snapshot para fuso, geometrias e validação independente do feed autorizado.
5. Permitir visualizar em mapa um feed importado, com etiqueta e proveniência visíveis. Não combinar fontes sem consentimento.
6. Escrever testes para cada falha/feature e reportar cobertura e limitações.

## Regras não negociáveis

- Nenhum dado sintético pode alimentar indicadores públicos SPTrans.
- `Unknown`/`Not observed` não é `Canceled`, `0` nem `false`.
- `GTFS Schedule` = programado, `AVL` = observado; nunca confundir.
- `11.2.1` exige método ONU aplicável e desagregações; a distância 300 m SPTrans e a 500 m por rede são medidas distintas.
- Manter README e docs de fontes sincronizados com código e bases.
- Proteger LGPD, direitos OSM e tokens Olho Vivo; sem scraping agressivo ou uso de tiles em alta carga.
- Pedir autorização para qualquer deploy, mudança de infraestrutura com custo, publicação em GitHub ou contato institucional.

## Metodologia de desenvolvimento

Fazer mudanças pequenas e reversíveis. Em cada etapa: declarar escopo, implementar, executar `pytest`, smoke test API, inspecionar frontend e registrar resultado em `CHANGELOG.md` com itens concluídos e pendentes. Priorizar verificabilidade científica sobre features de IA.
