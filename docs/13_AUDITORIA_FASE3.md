# 13 — Rastreabilidade com a 3ª fase do projeto acadêmico

## Parecer do professor — condições e resposta técnica

| Comentário | Resposta acadêmica | Resposta técnica do repositório | Lacuna remanescente |
|---|---|---|---|
| Território piloto não selecionado | São Paulo definido como estudo documental | Métricas públicas de São Paulo referenciadas | Seleção real de zonas prioritárias para intervenção |
| Linha de base sem valores | Resultados publicados 2023–25, com 2025 como referência principal | CSV `published_indicators` e `provenance` | Cálculo GIS independente dos valores oficiais |
| A1 é aproximação do 11.2.1 | Indicador 11.2.1 separado de M0 e A1 | Proxy demo identificado como D1 e rotulado "NOT_11_2_1" | Implementação método ONU vigente |
| Definir população/denominador | Protocolo e universo definidos conceitualmente | Demo usa população artificial e total claro | IBGE grid e população real por zona |
| Desagregar sexo/idade/deficiência | Plano por fonte, sem inferência | Requisitos documentados, não expostos em API | Fontes adequadas, LGPD e viabilidade metodológica |
| Segurança, frequência, acessibilidade e custo | Separados no capítulo de medidas | GTFS planejamento e algumas métricas demonstrativas | Aferição real e instrumentos externos |
| Cadastro e rede caminhável | Plano GIS | Haversine só como demo | PostGIS + grafo pedestre |
| Pactuar responsável e meios de intervenção | P01–P11, plano institucional | Catálogo processual e critérios futuros | Não há pactuação/convênio real |

## Diferença entre academicamente adequado e produto pronto

O professor elogiou o modelo conceitual de processos e informação, mas solicitou diagnóstico medido, não só plano. A fase 3 já apresenta diagnóstico secundário publicado. O repositório aqui amplia **o escopo técnico**, mas não substitui o trabalho acadêmico: nem a turma, nem uma instituição governamental aprovaram requisitos de software, e este projeto não tem status de implantação oficial.

## Para submissão acadêmica

Usar documento Word em `academic/` como referência. Não entregar pasta ZIP como se fosse o exercício oficial sem conferir exigências. O trabalho técnico é extensão voluntária para portfólio/continuação de pesquisa.
