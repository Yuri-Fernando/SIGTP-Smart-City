# 08 — IA, otimização e análise preditiva: quando e como adicionar

## Princípio

**Não inserir um LLM como substituto de análise quantitativa.** Roteamento e acessibilidade são problemas topológicos/temporais com restrições; metas de política pública exigem evidência, não texto persuasivo. IA é útil depois que o dado foi saneado e a baseline determinística existe.

## Trilha A — previsão de demanda

**Problema:** estimar embarques agregados por linha/ponto/faixa para apoiar frequência. Requer validações/bilhetagem agregadas com acordo de compartilhamento e dados representativos. Features candidatas: dia/feriado, horário, escola, chuva (se licenciada), histórico de demanda, alterações de linha, região; cuidado com vazamento temporal. Baselines: média sazonal, naive por semana, SARIMAX; então LightGBM/XGBoost. Avaliação: MAE, RMSE, sMAPE com ressalvas, WAPE, erro por linha/faixa e distritos com baixa demanda, P50/P90 de erro, drift e sazonalidade. **Não treinar modelo em passageiros fictícios e publicar como desempenho urbano real.**

## Trilha B — predição de atraso

GPS/AVL histórico de qualidade, marcações de passagem por parada e programação vigente. Target deve definir atraso observado (`arrival_observed_at - arrival_scheduled_at`), com tratamento de cancelamentos, relógios, desvios, data de serviço GTFS. Separar treino/validação/teste temporal e por itinerário; comparar baseline de headway/tempo histórico com modelos de árvore. Avaliar MAE por ponto e hora, cobertura de observação, latência online e degradação em eventos extraordinários.

## Trilha C — otimização de oferta

Variáveis de decisão: frequência por linha e faixa, posição de novos pontos, itinerário candidato e capacidade de frota. Objetivos concorrentes: reduzir tempo de acesso a emprego/serviços, reduzir desigualdade territorial, custo operacional, emissões e restrições de segurança. Restrições: frota, turnos, piso de frequência, capacidade, malha viária, transferências, acessibilidade, orçamento, intervenção aprovada. Modelos: otimização inteira mista (MILP) quando formulável, heurísticas multiobjetivo, análise Pareto, simulação de agentes com validação. Não fazer otimização só com raio Haversine — ela ignora viagens e capacidade.

## Trilha D — detecção de anomalias

Erros de GPS, duplicidade de despacho, viagens não observadas, buracos em API. Priorizar regras determinísticas antes de isolation forest etc. Uma anomalia não equivale a fraude, cancelamento ou falha da operadora: revisão humana e qualidade de sinal são obrigatórias.

## Trilha E — agente de exploração de indicadores

Pode existir assistente textual que **consuma apenas endpoints de indicadores com proveniência**, monte filtros e explique limitações. Deve sempre mostrar período, método e fonte. Proibir geração de números sem consulta. Controles para consultas caras, prompt injection em dados externos, autorização de acesso e avaliações de factualidade.

## Critérios para liberar um módulo de IA

1. Fonte autorizada, documentada, temporalmente consistente.
2. Volume/qualidade suficientes e baseline determinística mensurada.
3. Problema com métrica de sucesso e validação fora da amostra.
4. Erro por grupo/território e tratamento de incerteza.
5. Auditoria de features, deriva, versões e responsável humano.
6. Evidência de ganho sobre solução simples.

## Exemplos de experimentos mensuráveis

| Experimento | Baseline | Comparação | Prova necessária |
|---|---|---|---|
| Chegada estimada | Mediana histórica por trecho/hora | Gradient boosting temporal | Redução MAE + cobertura em dias futuros |
| Demanda | Última semana/mesmo horário | LightGBM | WAPE por zona e robustez no horário de pico |
| Otimizar horário | Programação vigente | MILP com restrições | Acessibilidade e custo estimados, validação do operador |
| Detectar lacunas | Regras de missingness | Anomalia probabilística | Menos falso positivo e maior recall validado |

Nenhuma dessas frentes está implementada na versão 0.1.
