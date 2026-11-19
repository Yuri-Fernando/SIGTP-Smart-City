"""Process-question-data traceability from academic phase 3, minimal executable slice."""
QUESTIONS = [
("Q01","Quais linhas e sentidos atendem uma zona?","P02,P03","routes,trips,stop_times,stops","GTFS válido e geometrias das zonas"),
("Q02","Qual população alcança a pé ponto com oferta?","P01,P02,P06","zones,stops,stop_times","NÃO IMPLEMENTADO oficial: rede caminhável e população de alta resolução"),
("Q03","Quais zonas têm menor oferta por faixa?","P03,P06","zones,stops,trips,stop_times","Acessibilidade temporal exige vinculação espacial e calendário"),
("Q04","Quais viagens foram executadas ou não comprovadas?","P04,P05","trips,operational_events","Depende de despacho/GPS; não inferir cancelamentos"),
("Q05","Qual pontualidade efetiva por linha e período?","P04,P05,P06","stop_times,operational_events","Requer horários reais em pontos definidos"),
("Q06","Qual intervalo médio entre ônibus?","P03,P04,P06","stop_times,operational_events","Planejado != realizado"),
("Q07","Quais pontos necessitam inspeção de acessibilidade?","P02,P07,P08","stops,operational_events","Cadastro de vistoria ainda futuro"),
("Q08","Como varia a cobertura espacial por região?","P01,P02,P06","zones,stops","Proxy por centróide de DEMO; cálculo real exige polígonos"),
("Q09","Quais intervenções foram realizadas e verificadas?","P08,P09,P10","operational_events","Workflow de intervenção futuro"),
("Q10","Quais fontes apresentam pior qualidade?","P05,P06","feeds,stops,trips,stop_times","Disponível somente checagens básicas no MVP"),
("Q11","Qual acesso da população aos empregos em <=60 min?","P01,P03,P06","zones,trips,stop_times","Somente valor agregado publicado; roteamento multimodal não implementado"),
("Q12","Como evoluíram indicadores locais publicados?","P06,P10,P11","published_indicators,provenance","Comparar apenas mesmo método e período compativel"),
]
PROCESSES = [
("P01","Delimitar território e governança"),("P02","Cadastrar e validar rede"),
("P03","Planejar oferta"),("P04","Registrar execução"),
("P05","Validar e conciliar"),("P06","Calcular indicadores"),
("P07","Receber demandas"),("P08","Priorizar ações"),
("P09","Executar intervenção"),("P10","Reavaliar"),("P11","Publicar e prestar contas"),
]
