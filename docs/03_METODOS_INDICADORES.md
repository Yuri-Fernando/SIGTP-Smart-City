# 03 — Indicadores, linha de base, medidas e inferência

## 1. Desenho da pesquisa

**Pergunta central:** a oferta planejada e operada de transporte por ônibus em um município contribui para acesso conveniente, equitativo, seguro e acessível às oportunidades urbanas? O SIGTP organiza **dados** e **processos** para tornar os resultados verificáveis; não demonstra sozinho que uma intervenção causou melhoria.

**Território documental:** São Paulo, SP, Brasil. **Recortes futuros:** distrito, grade populacional, faixa horária, dia da semana, sentido, linha, renda/idade/sexo/deficiência se fonte adequada e legalmente disponível. **Período observado secundário:** relatórios 2023–2025. **Período experimental sintético:** 2026, somente demonstração de software.

## 2. Dados públicos SPTrans: resultados agregados

| Código | Período | Valor | Unidade | Fonte | Interpretação |
|---|---|---:|---|---|---|
| M0_DAY_300 | nov/2023 | 95,7 | % | SPTrans RIA 2023 | Ponto rede diurna até 300 m em linha reta |
| M0_DAY_300 | nov/2024 | 95,2 | % | SPTrans RIA 2024 | Mesmo título do indicador; verificar alterações de protocolo |
| M0_DAY_300 | nov/2025 | 95,9 | % | SPTrans RIA 2025 | Raio euclidiano 300 m; nova ponderação descrita em 2025 |
| M0_NIGHT_300 | nov/2023 | 65,1 | % | SPTrans RIA 2023 | Rede noturna, não equivalente à diurna |
| M0_NIGHT_300 | nov/2024 | 65,9 | % | SPTrans RIA 2024 | Seção específica de cobertura noturna |
| M0_JOBS_60 | nov/2025 | 20,2 | % | SPTrans RIA 2025 | Média de empregos formais acessíveis em até 60 min |
| M0_INTERVAL_BCPM | 2025 | 714 | s | SPTrans RIA 2025 | Intervalo médio BC/PM = 11 min 54 s |
| M0_OCCUPANCY_BCPM | nov/2025 | 1,31 | passageiro/m² | SPTrans RIA 2025 | Passageiros em pé/m² no pico manhã |

**Avisos:** números transcritos dos relatórios oficiais, NÃO extraídos por ETL espacial, NÃO recalculados e NÃO certificados independentemente. Há diferenças entre indicadores de atendimento, cobertura de malha viária e IPTC; não juntar métodos diferentes apenas porque porcentagens são parecidas. Em 2024 o relatório também menciona 65,8% em outro resumo da cobertura noturna; nesta base usa-se 65,9% da seção específica, com registro dessa inconsistência.

## 3. ODS oficial versus proxy

Indicador global 11.2.1: proporção da população com acesso conveniente ao transporte público desagregada por sexo, idade e pessoas com deficiência. Metadados UN-Habitat incluem análise de acessibilidade **pela rede de caminhada** a paradas de sistemas de baixa capacidade até 500 m, e até 1 km a sistemas de alta capacidade, com critérios de qualidade/serviço e agregação populacional. Conferir a versão vigente ao publicar indicadores.

`M0` SPTrans: 300 m **linha reta**; valor institucional relatado. `A1` proposto: proporção de residentes elegíveis com alcance **pela malha caminhável** a ponto ativo e oferta satisfatória. `D1` no backend: habitantes inventados alocados ao **centróide** de zona inventada cuja distância Haversine ao ponto sintético é <= raio. Portanto: **M0 ≠ A1 ≠ indicador global 11.2.1 ≠ D1**.

## 4. Fichas métricas propostas para implantação

Todas as métricas exigem `indicator_id`, `version`, `reference_period`, `territory_id`, `population_universe`, `numerator`, `denominator`, `value`, `unit`, `source_snapshot`, `method_sha`, `data_quality`, `completeness`, `operator`, `validated_at`, `privacy_class`, `limitations`.

| Código | Indicador | Fórmula / operação | Fonte e condição | Status |
|---|---|---|---|---|
| A1 | Cobertura caminhável com oferta | `100*Σpop_celulas_com_acesso/Σpop_celulas_validas` | caminhada validada, paradas, GTFS ativo, população | Não calculado |
| A2 | Oferta temporal | `100*Σpop_ao_alcance_ponto_com_oferta_na_faixa/Σpop_total` | calendário e horários por faixa | Não calculado |
| A3 | Desigualdade territorial | `A1_zona_vulneravel - A1_zona_referencia` (p.p.) | estratificação representativa | Não calculado |
| A4 | Acessibilidade física de paradas | `100*paradas_aprovadas_vistoriadas/paradas_vistoriadas_elegiveis` | checklist, auditoria e cobertura de vistorias | Não calculado |
| O1 | Viagens comprovadas | `100*viagens_executadas_com_evidencia/viagens_programadas_elegiveis` | GTFS + AVL/registro de execução | Não calculado |
| O2 | Pontualidade | `100*eventos_chegada_no_limite/n_eventos_chegada_validos` | timestamps observados e limite formal | Não calculado |
| O3 | Intervalo observado | `mediana(diff(horarios_observados_consecutivos))` por parada/linha | AVL com cobertura suficiente | Não calculado |
| O4 | Duração realizada | `mediana(h_fim_obs - h_inicio_obs)` | viagem observada completa | Não calculado |
| G1 | Intervenções verificadas | `100*intervencoes_aceitas_no_prazo/intervencoes_com_prazo_vencido` | ordens, execução e aceite | Não calculado |
| Q1 | Completude | `100*registros_com_campos_obrigatorios_validos/total_registros_elegiveis` | ETL e dados brutos | Parcial no demo |
| Q2 | Cobertura temporal observacional | `100*viagens_ou_janelas_observadas/janelas_elegiveis` | logs AVL, critérios explícitos | Não calculado |
| Q3 | Auditabilidade | `100*indicadores_com_fonte_metodo_versao/indicadores_publicados` | catálogo lineage | Parcial em dados documentais |

Denominador zero é `não calculável`, nunca zero forçado. `Frequência média` e `headway` não são conceitos intercambiáveis sem definir recorte. Em nenhum caso se afirma pontualidade calculada usando apenas GTFS Schedule.

## 5. Cobertura geoespacial futura

1. Selecionar **território oficial** e referência demográfica única (IBGE 2022 / grade, conforme resolução pública válida).
2. Importar limites, população, pontos e faixas de oferta com CRS registrado e integrar a mesma data de serviço.
3. Construir grafo pedestre com restrições: calçadas, travessias, declividade, barreiras e restrições de mobilidade.
4. Para cada ponto ativo, computar área caminhável baseada em custo da rede, não buffer circular.
5. Agregar células/população atendida sem dupla contagem, reportar células parcialmente interceptadas com método explícito.
6. Repetir por categoria de frequência, segurança, acessibilidade e período da semana.
7. Aplicar metodologia atualizada UN-Habitat para 11.2.1; incorporar desagregações quando metodologicamente sustentadas.
8. Avaliar sensibilidade a dados ausentes, densidade, escala das células, conectividade e critérios do método.

## 6. Linha de base e metas numéricas

A versão acadêmica possui **linha de base documental agregada, parcial** em 2025. Não existe uma baseline espacial reproduzida com microdados no software. Metas locais de 2030 do trabalho são **ilustrativas**, não oficiais. Antes de fixar metas reais: pactuar orçamento e competência; definir baseline pela mesma metodologia; estimar custo de intervenção; escolher horizonte e método; reservar conjunto de verificação.

Exemplo exclusivamente didático: se M0=95,9% e um órgão pactuar objetivo 96,5% até 2030, o avanço esperado é 0,6 ponto percentual. A diferença histórica entre 95,2% e 95,9% não prova efeito de nenhuma política e pode refletir atualização do método, fontes e da rede.

## 7. Validação e causalidade

- **Descritivo:** mudança num indicador (não prova causa).
- **Operacional:** viagens comprovadas (não mede acesso real sozinho).
- **Acessibilidade:** população potencialmente alcançável pela rede pedestre + serviço.
- **Quase-experimental futuro:** comparar antes/depois com controles territoriais apropriados, verificar tendências paralelas, sazonalidade, efeitos de deslocamento e mudanças de população.
- **Incerteza:** apresentar método, cobertura, missingness, cenários de sensibilidade, intervalos quando o desenho permitir, e vieses de dados.

Nenhum ganho de cobertura calculado pelo `POST /api/demo/scenario/add-stop` é uma estimativa causal; é só resultado geométrico sobre uma fixture inventada.

## Implementação v0.2.1 (fase final)

- **O1** (`O1_SIGTP_v0.2`) e **Q2** (`Q2_SIGTP_v0.2`) são calculados por data de serviço sobre instâncias C09 `SCHEDULED`: O1 = concluídas comprovadas / elegíveis; Q2 = (concluídas + parciais + canceladas confirmadas) / elegíveis. `INDETERMINATE` e `NO_EVIDENCE` não contam como evidência suficiente nem como cancelamento. Sem instâncias → `NOT_CALCULABLE`. Endpoint: `GET /api/v2/feeds/{feed}/operations`. Na demo, a natureza é `SINTETICO`.
- **C07** não é indicador: é a distância ao longo do itinerário do ônibus, usada como insumo operacional. Não deve ser confundida com os 500 m caminháveis do A1 nem com os 300 m em linha reta do IPTC. Método em `docs/adr/ADR-002-mapeamento-gtfs-dominio.md`.
- **L1/L2** estão em C18 como `PUBLISHED_SECONDARY` (sem numerador/denominador), com grupo de comparabilidade `IPTC_2023_2024`; 2025 está em `IPTC_2025_metodo_atualizado`.
- Demais fichas (A1–A8, O2–O4, G1, Q1, Q3, 11.2.1) estão registradas em C23 como `SPECIFIED_NOT_IMPLEMENTED` e aparecem como `NOT_CALCULABLE`.
