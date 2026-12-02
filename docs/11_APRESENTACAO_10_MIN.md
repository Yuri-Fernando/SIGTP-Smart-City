# 11 — Roteiro de apresentação acadêmica de 10 minutos

**0:00–1:00.** Problema e Meta 11.2. Cidade pode ter muitas paradas e continuar com baixa acessibilidade a empregos/serviços. Definir transporte **por ônibus urbano** e exclusão da manutenção.

**1:00–2:15.** Revisão após parecer do professor. Recorte São Paulo, modelo P01–P11, classes C01–C24, Q01–Q12, preocupação com baseline.

**2:15–3:30.** Dados reais SPTrans 2025: 95,9% proximidade em linha reta a 300 m; 20,2% acessibilidade média a empregos em até 60 min; 11min54s intervalo médio BC/PM. Unidades e períodos distintos. Explicar por que a Meta 11.2 não se reduz a proximidade.

**3:30–4:45.** Metodologia. M0 medido/publicado SPTrans; A1 proposta de acesso caminhável, não calculada; 11.2.1 requer protocolo ONU; simulação não é dado municipal.

**4:45–6:00.** Arquitetura P01–P11, fontes, classes e rastreabilidade. Mostrar separação GTFS (planejado) × GPS (observado) e dados não disponíveis.

**6:00–7:30.** Demo da API e dashboard: dados reais agregados e mapa sintético com aviso permanente. Testar alteração de raio e cenário. Não declarar que mapa reflete pontos reais.

**7:30–8:30.** Validação: CLI GTFS, OpenAPI, aba Programação GTFS e suíte automatizada. Informar que ainda não integrou GTFS real/IBGE/malha caminhável, e que o objetivo do curso é projeto conceitual apoiado em protótipo.

**8:30–9:30.** Próximas fases: reproduzir diagnóstico GIS com malha e grade populacional, depois acessibilidade e operação, depois otimização.

**9:30–10:00.** Conclusão: impacto social depende da decisão e avaliação institucional; software auxilia monitoramento, não é evidência automática de melhoria ambiental/social.

### Perguntas prováveis do professor

**Já mediu o 11.2.1?** Não. Há um indicador documental de 300 m euclidianos, distintos de distância caminhável e desagregações ONU.

**Como definiu a linha de base?** Recorte São Paulo e dados publicados 2025 da SPTrans, com método e período definidos. É baseline documental agregada, não cálculo espacial independente.

**Onde estão os dados do ônibus?** Rede operacional interna da demonstração é fictícia; o importador aceita GTFS real local mediante origem/termos verificáveis. A futura execução observada depende de AVL/autorização.

**Isso prova melhoria?** Não. Uma intervenção exige linha de base comparável, execução validada e reavaliação, preferencialmente controles.

**Qual seu diferencial?** Dicionário de métricas, rastreabilidade processo-dado-pergunta e transparência entre planejado/observado/estimado.


## Roteiro com a demonstração v0.2.1 (fase final, 09/12/2026)

Tudo offline: `python -m uvicorn sigtp.api:app --app-dir backend --port 8000`. Dizer em voz alta, no início da demo, que a rede e as execuções são **inventadas**.

| Tempo | Conteúdo | Onde mostrar |
|---|---|---|
| 0–1 min | ODS 11 / Meta 11.2 e o problema de acesso | Painel executivo |
| 1–2 min | Escopo: ônibus urbano, sem manutenção; planejado × realizado × acesso | Notice das abas |
| 2–4 min | Fluxo P01–P11 e papéis; foco em P02–P05 | Rastreabilidade |
| 4–6 min | **C07**: circular CIRC-01, PA repetido em 1 e 5, 0 → 2.200 m sobre o shape; EX-777 sem shape → NULL (não é linha reta nem caminhada). **C09**: E55-N2440, serviço 01/12, 25:10 → 02/12 01:10 | Operação v0.2: itinerário e tabela de instâncias/linha do tempo |
| 6–8 min | Linha de base L1/L2 (95,7 → 95,2 %; 65,1 → 65,9 %; Parelheiros 78 → 79 %; Marsilac 31 → 31 %) como dado secundário; A1 ≠ IPTC ≠ 11.2.1 (não calculados). O1 = 25 % e Q2 = 50 % na demo: 4 viagens **sem evidência**, não canceladas | Painel executivo + KPIs da Operação |
| 8–10 min | Riscos, lacunas (GTFS oficial, população, rede caminhável, AVL) e próximos passos v0.3–v0.6 | `docs/14_PLANO_V03_V06.md` |

Plano B (se o protótipo falhar): capturas `docs/images/operacao-desktop.png` e `operacao-mobile.png`, verificadas em 02/12/2026.
