# 07 — Plano de pesquisa aplicada / desenho de experimentos

## Tema candidato

**Mensuração reprodutível da acessibilidade ao transporte público por ônibus e avaliação de cenários de intervenção territorial com dados abertos.**

### Problema

Uma cidade pode ter elevada proximidade de paradas e, ainda assim, oferecer baixo acesso a oportunidades devido à frequência, conectividade, segurança, barreiras de pedestre e distribuição espacial de empregos. O caso SPTrans 2025 documenta 95,9% de proximidade euclidiana a ponto diurno e 20,2% de empregos formais acessíveis em até 60 minutos em média, **medidas distintas que não devem ser lidas como causalidade**.

### Hipóteses testáveis (quando existirem microdados)

- H1: distância caminhável e oferta por faixa explicam diferenças de acesso melhor que distância euclidiana isolada.
- H2: zonas periféricas apresentam menor número de oportunidades acessíveis em 60 min, controladas características territoriais.
- H3: intervenções simuladas de oferta frequente podem melhorar acessibilidade modelada mais do que inserção indiscriminada de pontos.
- H4: incerteza de fonte (calendário, GPS, rede caminhável) altera a ordem de priorização de intervenções.

**H1–H4 são hipóteses propostas, não resultados nem conclusões validadas.**

## Plano de investigação

1. Revisão de literatura sobre mobilidade sustentável, accessibility-based planning, GTFS, população em grids, equidade, rede caminhável e avaliação quase-experimental.
2. Definição dos distritos/zonas e do calendário a avaliar; versão de todas as fontes.
3. Construção de base GTFS municipal e checagem das malhas caminháveis.
4. Cálculo de M0 reproduzido quando os metadados permitirem; comparar com publicado, explicar diferença.
5. Cálculo de A1 e A2 por cenários e parâmetros.
6. Escolha de casos contrastantes: zona central, periférica, com concentração de emprego e baixa cobertura.
7. Cenários de intervenção: alteração de horário, novo acesso, integração, rotas alternativas; verificar restrições de operação e custos.
8. Sensibilidade aos limiares, qualidade de dados e agregação espacial; relatar faixa de incerteza.
9. Resultados: tabelas, mapas, métodos, explicações causais **somente se desenho adequado**.

## Desenho de validação

- Dados de treinamento e validação separados por tempo e território se modelagem preditiva vier a ser utilizada.
- Baseline de engenharia com roteamento exato e técnicas determinísticas antes de modelos de IA.
- Comparar métricas (erro de viagem, tempo de computação, robustez de atualizações, cobertura geográfica, fairness), não apenas acurácia.
- Escalonar limitações: falta de rede/calçada acessível, horários previstos não realizados, vieses espaciais, datas de referência diferentes e falta de dados sobre grupos vulneráveis.

## Produções possíveis

Artigo de métodos e governança de dados; painel GIS público educacional; conjunto de testes de conformidade GTFS; framework de indicadores para gestão urbana. **Não afirmar parceria institucional, uso em produção nem publicação antes da ocorrência.**
