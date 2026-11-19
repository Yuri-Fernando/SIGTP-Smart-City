# 12 — Registro de decisões, trade-offs e riscos

| ID | Risco | Severidade | Mitigação | Dono proposto |
|---|---|---|---|---|
| R01 | Importar GTFS sem direito de redistribuição | Alta | Capturar termos e licença, somente arquivo local autorizado | Juridico/dados |
| R02 | Confundir rede programada com observada | Alta | Tipo de evento e proveniência separados | Engenharia |
| R03 | Publicar proxy como ODS 11.2.1 oficial | Crítica | Nome, método e aviso persistentes | Responsável indicador |
| R04 | Comparar séries com mudança de método | Alta | Method version, backfill ou nota de ruptura | Pesquisa |
| R05 | Distorção espacial do centróide | Alta | Grid real, polígonos e análise de sensibilidade | GIS |
| R06 | Expor histórico pessoal | Crítica | Minimização, agregado e RBAC | Encarregado dados |
| R07 | Dependência Olho Vivo e rate limits | Média/alta | SLA, retry, fallback e documentação de indisponibilidade | Operação |
| R08 | Supor que adicionar parada melhora tempo total | Alta | Simulação multimodal e custos/segurança, validação operador | Planejamento |
| R09 | Falsa causalidade antes/depois | Alta | Controles e variáveis de confusão | Pesquisa |
| R10 | SQLite sob carga metropolitana | Média/alta | PostGIS, índices e particionamento | Backend |
| R11 | Credenciais vazadas no repo | Crítica | .gitignore, secrets scanning, rotação | DevSecOps |
| R12 | Uso indevido de tile público | Média | Respeitar atribuição e políticas, tile provider compatível | Frontend |

## Decisões importantes

- Não construir um monólito de 50 tecnologias antes de ter dados reais.
- Não priorizar estética sobre verificabilidade científica.
- Não criar fluxos de biometria, pagamentos, cartões e históricos pessoais como requisitos iniciais do piloto.
- Não promover automaticamente estimativa geométrica como recomendação institucional.
- Não atribuir a São Paulo os pontos/linhas inventados que aparecem no mapa fictício.
- Não executar custos em cloud antes de dimensionar demanda e aprovar orçamento.

## Política de contribuição

PRs pequenos com testes e atualização de dicionário de dados. Novo KPI exige definição verificável, origem, período, fórmula, nível de agregação e casos de falha. Novo dataset exige fonte, licença, ano, checksum, método e reprodução. Nova função de IA exige baseline determinística e avaliação.
