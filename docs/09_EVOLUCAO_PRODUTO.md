# 09 — Roadmap de implementação incremental, prioridades e critérios de aceite

## Status e escopo

Este pacote é uma base de engenharia já executável, **não um sistema urbano implantado**. A continuação deve preservar o que funciona e mudar por pequenas entregas com testes. Priorização por dependência e risco, não por entusiasmo tecnológico.

### Entrega 0 — Base executável (ENTREGUE neste pacote)

- Ambiente local, FastAPI, OpenAPI, SQLite, seed e dashboard.
- Dados oficiais agregados 2023–2025 e fixture inteiramente sintética.
- Importador GTFS básico + calendário + API genérica de consulta.
- Haversine, proxy por centróide, cenário geométrico.
- 19 testes e documentação.

**Aceite:** executar e passar testes, inspecionar OpenAPI, alterar raio e simular ponto, confirmar dados rotulados. **Não inclui deploy público**.

### Entrega 1 — GTFS e auditoria (em andamento)

**Validado com dados originais sintéticos.** Importação antes da primeira abertura, ZIP reproduzível, auditoria por snapshot, consulta de rotas/paradas/passagens por data e hora, separação visual de fontes e mapa esquemático local do laboratório.

| Prioridade | Próximo incremento | Evidência de aceite |
|---|---|---|
| P02/P05 · Alta | Validar um GTFS autorizado, registrar a data da versão e a evidência da licença | SHA-256 rastreável, confronto com amostra da operadora e registro de divergências |
| P03/P05 · Alta | Suportar `agency` e seu fuso, `shapes`, frequência e transferências por etapas | Fuso exibido, vínculos e geometrias testados, expansão somente para horários exatos e intervalos tratados como oferta |
| P02/P11 · Média | Mapa de paradas importadas e comparação de snapshots | Fonte/versão visíveis e inspeção da rede por linha, sem uso do proxy sintético |
| P05 · Média | Medir importação e consultas com escala representativa | Tempo, memória e latência p95 registrados, com decisão sobre indexação e banco baseada em carga |

**Bloqueios do piloto real:** GTFS local com origem/licença verificáveis, base populacional com versão e recorte, e auditoria do grafo pedestre. A próxima etapa de GIS deve começar com um território piloto e um cenário reproduzível.

- Selecionar feed autorizado e datado, verificar licença/uso; revisar importador para agências, shapes, frequencies, transferências e exceções.
- Exportar relatório de saúde por feed: n de rotas, paradas, viagens, consistência de calendário, coverage temporal e geometria, conflitos e erros.
- Expandir a seleção de feed já disponível para a visualização cartográfica e a comparação de versões.
- Suporte a versões e snapshots históricos, comparar mudança de rede por data.

**Aceite:** dados reais importados, rastreáveis por SHA e referência; consultas condizem com amostra manual; sem misturar linhas fictícias com reais; zero trips órfãs não justificadas; sem publicar direitos não verificados.

### Entrega 2 — GIS com dados populacionais reais

- Baixar e versionar malhas IBGE e/ou grade estatística + limites SP.
- Escolher granularidade espacial, CRS, método de ponderação e período.
- Testar importação de pontos, linhas e polígonos no recorte piloto. Considerar PostGIS quando a necessidade de consultas espaciais ou o benchmark justificar a migração.
- Calcular **M0 300 m euclidiano** com método explicitamente comparável ao relatório quando possível e confrontar diferença.
- Publicar mapas de cobertura e taxa de cobertura da amostra; registrar N/D por zona.

**Aceite:** pipeline independente reproduz determinado indicador espacial com fonte/denominador/versões; qualquer diferença da SPTrans é quantificada e explicada, não corrigida por ajuste arbitrário.

### Entrega 3 — Acessibilidade caminhável e oferta temporal

- Grafo de pedestres OSM + GeoSampa, passagens/barreiras e auditoria de campo.
- Motor de rota (NetworkX/igraph para piloto pequeno; OpenTripPlanner/OSRM/Valhalla conforme uso, licença e arquitetura) validado.
- A1 calculado como **métrica local proposta** e, em fluxo independente, implementar protocolo vigente para 11.2.1 sem confundir resultados.
- Matriz origem-destino por faixa, calendário e transferência, incluindo janela de serviço.

**Aceite:** documentação da rede caminhável, sensibilidade a limiar, comparações com trajetos reais, sem extrapolação de grupos demográficos ausentes.

### Entrega 4 — Observação da operação

- Autorização, token e terms da API Olho Vivo/AVL ou fonte institucional equivalente.
- Processo idempotente de coleta com timestamp, origem, atraso de ingestão, retentativas, deduplicação e monitor de lacunas.
- Matching AVL/GTFS com métricas de precisão/cobertura, reconstrução de passagem por ponto/viagem.
- Headway, cumprimento e pontualidade com denominador de eventos válidos.

**Aceite:** painel separa planejado, observado, estimado e indeterminado; amostras verificadas; métricas de perda de cobertura; não inventa cancelamento.

### Entrega 5 — Gestão e governança de intervenções

- Autenticação, RBAC, equipes/atribuições, plano, ordem, prazo, custo, execução, aceite e reavaliação.
- Tramitação auditável; transparência agregada e prestação de contas.
- Definir e pactuar indicadores com gestor, operadora e sociedade; estabelecer metas e limites de custo.

**Aceite:** toda decisão explica baseline, evidencia, responsável, prazo e motivo; reversões/versionamento; análise de eficácia distinguida de causalidade.

### Entrega 6 — Inteligência e produto escalável

- Engenharia de features, dados históricos e baselines.
- Previsão, otimização multiobjetivo e simulação validada.
- APIs autenticadas, filas, cache, observabilidade, disaster recovery e testes de carga.
- Avaliação de UX e acessibilidade, piloto com órgão ou pesquisa independente.

**Aceite:** impacto demonstrado por métricas definidas antes do teste e custo operacional viável. Sem resultados observados, não declarar sucesso urbano.

## Priorização imediata (registro de 18/11/2026)

1. Auditar README/código/testes e executar tudo localmente.
2. Corrigir defeitos concretos identificados, mantendo 19 testes ou mais.
3. Implementar relatório de validação GTFS por versão com testes de regressão.
4. Estender a consulta GTFS a um feed autorizado e comparar uma amostra com a programação de referência.
5. Planejar integração espacial real sem incorporar dados pessoais ou redistribuir feed não autorizado.

## Riscos por entrega

- E1: feeds históricos desatualizados, licença, calendário e operação de fontes de terceiros.
- E2: CRS/população/zoneamento, mudança metodológica e dupla contagem.
- E3: qualidade de calçadas/rotas, deficiência e acessibilidade em zonas de baixa densidade.
- E4: lacunas GPS e dependência API, falsos positivos, armazenamento por convenção temporal.
- E5: integração institucional, autorização e dados pessoais.
- E6: modelagem sem baseline, viés por bairro e custo de execução.

## Estimativas relativas de esforço (não cronograma prometido)

E0 concluído como pacote-base; E1 esforço moderado; E2/E3 altos; E4 moderado/alto se acesso a AVL; E5 alto por governança; E6 alto e dependente das anteriores. A disponibilidade de dados e autorização institucional pode dominar os prazos.
