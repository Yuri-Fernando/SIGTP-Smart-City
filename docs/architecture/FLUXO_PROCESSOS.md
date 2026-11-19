# Fluxo conceitual P01–P11 e situação implementada

```mermaid
flowchart LR
 A[P01 Território] --> B[P02 Rede]
 B --> C[P03 Oferta]
 C --> D[P04 Execução]
 D --> E[P05 Qualidade]
 E --> F[P06 Indicadores]
 F --> G[P08 Priorização]
 H[P07 Demandas] --> G
 G --> I[P09 Intervenção]
 I --> J[P10 Reavaliação]
 J --> K[P11 Prestação de contas]
 K -. ajuste -> B
```

**Implementado:** subconjuntos de P02/P03 (importação e consultas GTFS), P05 (regras de integridade e testes), P06 (proxy sintético e indicadores oficiais transcritos), P11 (dashboard básico). **Especificado, não implementado:** P01 completo institucional, P04 real, P07–P10 workflow, P11 com acesso público institucional.
