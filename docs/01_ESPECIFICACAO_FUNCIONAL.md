# 01 — Especificação funcional e rastreabilidade

## Propósito

Criar um Sistema de Informação de Gestão e Avaliação do Transporte Público Urbano por Ônibus (SIGTP), alinhado ao ODS 11 e à meta 11.2, capaz de apoiar planejamento, monitoramento e priorização de intervenções baseada em evidências. **Não se trata de um sistema de manutenção de veículos.**

## 1. Perfis e responsabilidades

| Perfil | Registra | Consulta | Decide | Regra |
|---|---|---|---|---|
| Gestor municipal | Metas aprovadas; intervenções | Diagnóstico, qualidade, impacto | Aprova ações, recursos e publicação | Decisão motivada, auditável |
| Planejamento de rede | Linhas, itinerários, calendário, paradas | Cobertura, oferta, desigualdades | Propõe alterações | Histórico de versões |
| Operadora | Execução observada, justificativas | Sua operação | Intervenções operacionais delegadas | Não reescreve indicador validado |
| Equipe de dados | ETL, validações, metadados | Fontes autorizadas | Rejeita dado inconsistente | Proveniência e idempotência |
| Fiscalização | Inspeções de ponto, acessibilidade | Registros necessários | Valida ocorrências | Evidência anexada |
| Usuário externo | Reclamação opcional | Dados públicos agregados | Não decide | Canal acessível/alternativo |
| Auditor | Registros e trilhas autorizadas | Histórico e rastreabilidade | Recomenda revisão | Acesso segregado |

**Implementado v0.1:** leitura pública de dados agregados/demonstrativos; os perfis acima são projeto **futuro**. Não afirmar RBAC funcional.

## 2. Processos P01–P11

| ID | Processo | Entradas | Saídas | Responsável proposto | Exceção crítica |
|---|---|---|---|---|---|
| P01 | Delimitar território | Limites, população, competência | Protocolo territorial | Gestor + planejamento | População desconhecida → indicador N/D |
| P02 | Cadastrar rede | Paradas, itinerários, GTFS | Rede versionada | Planejamento | Geometria inválida bloqueia publicação |
| P03 | Planejar oferta | Rede, demanda, calendário | Programação datada | Operadora + gestor | Conflito de veículo/itinerário |
| P04 | Registrar execução | Despacho, GPS, programação | Evento observado | Operadora | Ausência de evento ≠ cancelamento |
| P05 | Validar dados | Arquivos brutos, metadados | Lote aceito/rejeitado | Engenharia de dados | Deduplicar sem apagar histórico |
| P06 | Calcular indicadores | Base válida, população, regras | Valores e método | Análise de dados | Denominador ausente → N/D |
| P07 | Receber demanda | Relato, local, data | Protocolo | Atendimento | Anonimização quando apropriado |
| P08 | Priorizar intervenção | Indicadores, restrições | Proposta justificada | Gestor | Algoritmo não substitui decisão |
| P09 | Executar intervenção | Plano, ordem autorizada | Execução e evidência | Operadora/órgão | Registrar custo, período, motivo |
| P10 | Reavaliar | Antes/depois comparável | Resultado e incerteza | Gestão + análise | Efeito causal não presumido |
| P11 | Prestar contas | Série, amostra, qualidade | Painel e relatório | Gestor | Dados pessoais não publicados |

## 3. Regras de negócio RN

- **RN01:** linha é serviço planejado; itinerário é sequência ordenada por sentido/variante; viagem é uma instância de execução/programação; corrida é deslocamento de uma pessoa — conceitos distintos.
- **RN02:** qualquer viagem deve ter `trip_id`, `route_id`, serviço e horários; a confirmação de execução exige registro observacional autorizado.
- **RN03:** um registro sem GPS ou despacho é **não observado**; jamais classificá-lo como cancelado por inferência automática.
- **RN04:** calendário GTFS deve aplicar `calendar_dates` sobre a base semanal. Datas após a vigência não geram oferta automaticamente.
- **RN05:** `25:10:00` é horário GTFS válido, referente ao dia de serviço, não ao horário civil 25h.
- **RN06:** a publicação de um indicador deve informar unidade, população, período, denominador quando aplicável, método, fonte, versão e limitação.
- **RN07:** número sintético, valor medido e estimativa derivada possuem categorias explícitas e não se misturam em séries.
- **RN08:** o acesso conveniente não é sinônimo de cobertura euclidiana a 300 m; o indicador 11.2.1 requer protocolo específico.
- **RN09:** consulta de histórico individual de passageiros não entra no MVP. Optar por agregado e minimização.
- **RN10:** não expor serviços operacionais de escrita sem autenticação, controle de acesso e auditoria.
- **RN11:** itinerário/linha têm vigência; importações identificadas por hash e fonte não substituem dados anteriores silenciosamente.
- **RN12:** um projeto de intervenção precisa ter baseline, custo, responsável, risco, meta, prazo e protocolo de verificação antes de ser aprovado.

## 4. Perguntas de negócio Q01–Q12

O catálogo executável fica em `backend/sigtp/catalog.py`. As perguntas completas estão disponíveis via `GET /api/questions`. Nenhuma pergunta pode ser dita respondida se suas fontes exigidas ainda não estão integradas.

| Q | Requisito principal | Resultado | Estado MVP |
|---|---|---|---|
| Q01 | Cadastro de linhas e pontos | Rede e sentidos disponíveis | Parcial, somente demo/GTFS |
| Q02 | Rede caminhável, população, paradas | População com acesso a pé | NÃO disponível; proxy demo separado |
| Q03 | Oferta por faixa e região | Zonas pouco atendidas | Parcial (GTFS; sem GIS real) |
| Q04 | Execução observada | Percentual de viagens comprovadas | NÃO disponível |
| Q05 | Pontualidade real | Percentis/percentuais de atraso | NÃO disponível |
| Q06 | Intervalos entre ônibus | Headway planejado/real | Programação consultável; real NÃO |
| Q07 | Checklist de acessibilidade de parada | Prioridades de vistoria | NÃO disponível |
| Q08 | Cobertura geoespacial | Cobertura por zona | Proxy inteiramente sintético |
| Q09 | Intervenções e aceitação | Ações verificadas no prazo | NÃO disponível |
| Q10 | Testes de dados | Integridade das fontes | Parcial, testes básicos |
| Q11 | Tempo de acesso a emprego | Empregos acessíveis <=60 min | Indicador publicado agregado 2025 |
| Q12 | Histórico e evolução | Série contextualizada | Publicação histórica parcial |

## 5. Critérios de conclusão do MVP

1. Abrir painel local e visualizar linha de base agregada oficial atribuída à fonte.
2. Inspecionar Swagger em `/docs` e provar endpoints por testes.
3. Mostrar mapa com rótulo sintético persistente e alterá-lo por raio.
4. Simular novo ponto, verificar que acrescentar ponto não pode reduzir cobertura geométrica.
5. Importar ZIP GTFS local e demonstrar `calendar_dates`, trips acima das 24h e consulta de partidas programadas.
6. Não permitir que indicadores oficiais incluam população ou viagens da fixture demonstrativa.
7. Documentar limitações de inferência causal, fontes e licenças.

## 6. Critérios de conclusão do produto futuro

Monitoramento de viagens observadas, papéis de acesso, PostGIS, mapa real com filtros por período, dados populacionais documentados, validação caminhável, processo de intervenção com estado/aceite, alertas, controle de versões e auditoria institucional. A integração com SPTrans dependerá dos termos de serviço e credenciais.

## Atualização da fase final (v0.2.1): perguntas Q01–Q15

O documento acadêmico v4.0 reorganizou as perguntas gerenciais em **Q01–Q15** (Q13 custo em relação à renda, Q14 segurança viária no entorno das paradas, Q15 acesso potencial a destinos essenciais). A lista vigente, com processos, classes, medida e situação de implementação, está em `backend/sigtp/catalog.py`, em `GET /api/v2/questions` e em `docs/MATRIZ_RASTREABILIDADE_V02.csv`. Perguntas Q01–Q15 não devem ser confundidas com os indicadores de qualidade Q1–Q3.
