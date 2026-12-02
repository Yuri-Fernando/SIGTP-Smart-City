"""Traceability catalogue aligned with the final academic version 4.0 (ODS 11 / Meta 11.2).

Q01–Q15 are MANAGEMENT QUESTIONS; Q1–Q3 are QUALITY INDICATORS. They are different things.
Status vocabulary for implementation: IMPLEMENTADO, IMPLEMENTADO_DEMO, PARCIAL, NAO_IMPLEMENTADO.
"""

QUESTIONS = [
("Q01","Linhas/sentidos por bairro e faixa?","P02,P03","C03-C09,C25,C26,C31","Oferta vigente por interseção territorial e partidas elegíveis.","PARCIAL: oferta por data/faixa implementada (C09/C26); interseção territorial depende de polígonos C03 (v0.3)"),
("Q02","Moradores com acesso a pé?","P01,P02,P03,P06","C03,C06,C07,C09,C17,C21,C23,C25,C26,C28,C29","A1; 500 m caminháveis, população sem duplicidade.","NAO_IMPLEMENTADO: rede caminhável C21/C29 e população C28 ausentes; A1 = NOT_CALCULABLE"),
("Q03","Zonas com menor oferta/frequência?","P03,P06","C03,C06,C09,C17,C25,C26,C27,C28","A2/A5; planejado separado de observado.","PARCIAL: partidas programadas por data implementadas; A2/A5 por zona dependem de C03/C28"),
("Q04","Viagens concluídas, canceladas ou indeterminadas?","P03,P04,P05","C09,C11,C19,C25,C31","O1/Q2; uma instância por data; ausência ≠ cancelamento.","IMPLEMENTADO_DEMO: O1/Q2 por data de serviço; dados de execução apenas sintéticos"),
("Q05","Linhas com maior atraso de partida?","P04,P05,P06","C04,C09,C11,C25","O2 e P50/P90 do atraso em minutos, tolerância definida.","NAO_IMPLEMENTADO: tolerância não aprovada e sem AVL autorizado"),
("Q06","Onde a regularidade é pior?","P04,P05,P06","C04,C05,C07,C09,C11,C26,C27","O3; pares conciliados por parada/sentido/faixa.","PARCIAL: C27 por ocorrência C07 implementado; O3 não calculado (sem série observada)"),
("Q07","Duração P50/P90 por sentido/turno?","P04,P05,P06","C05,C09,C11,C25","O4; excluir registros inconclusivos.","NAO_IMPLEMENTADO: depende de execuções observadas"),
("Q08","Pontos com barreiras?","P02,P06,P07","C06,C14,C15,C23,C24,C32","A4 e cobertura de vistoria.","NAO_IMPLEMENTADO: formulários C14/C24 previstos na v0.5"),
("Q09","Diferenças de acesso por zona/grupo?","P01,P02,P03,P06","C03,C06,C17,C21,C23,C28,C29","A3; mesma base/método; estrato válido.","NAO_IMPLEMENTADO: depende de A1 e estratos C28"),
("Q10","Reclamações recorrentes aguardando ação?","P07,P08,P09","C15,C16,C24,C32","Contar por tipo/prazo; sem identificação pública.","NAO_IMPLEMENTADO: workflow C15/C16 previsto na v0.5"),
("Q11","Mudança após intervenção?","P09,P10","C09,C11,C16,C17,C18,C23,C30","A1/O1; antes/depois comparável, sem causalidade presumida.","NAO_IMPLEMENTADO: sem intervenção real; série C18 preparada"),
("Q12","Resultados reproduzíveis?","P05,P06,P11","C18,C19,C20,C23,C30,C32","Q1–Q3; distinguir transcrição de reprodução.","PARCIAL: C18/C19/C23/C30 com natureza da evidência; série IPTC marcada como transcrição"),
("Q13","Custo do transporte em relação à renda?","P01,P06","C03,C18,C23,C30,C33","A6; somente pesquisa válida; tarifa isolada não basta.","NAO_IMPLEMENTADO: sem pesquisa domiciliar autorizada"),
("Q14","Segurança viária no entorno das paradas?","P01,P06","C03,C21,C29,C34,C18,C23","A7; cobertura e extensão válidas.","NAO_IMPLEMENTADO: sem fonte de sinistros georreferenciada e rede C21"),
("Q15","Acesso potencial a destinos essenciais?","P02,P03,P06","C09,C21,C22,C25,C26,C28,C29,C23","A8; roteamento e tempo limite validados.","NAO_IMPLEMENTADO: roteamento caminhada–ônibus previsto na v0.4"),
]

PROCESSES = [
("P01","Delimitar diagnóstico e governança"),("P02","Cadastrar e validar rede"),
("P03","Planejar oferta"),("P04","Registrar execução"),
("P05","Validar e conciliar"),("P06","Calcular acessibilidade e desempenho"),
("P07","Receber manifestações"),("P08","Priorizar e decidir"),
("P09","Executar alteração aprovada"),("P10","Verificar mudança"),("P11","Prestar contas"),
]

RULES = [
("R01","Identificadores e temporalidade","PARCIAL","PK/FK, vigência de feed e versões imutáveis de itinerário; vigência de linha (C04) ainda não modelada"),
("R02","Planejado × realizado × estimado","IMPLEMENTADO","evidence_nature em C19/C18; C09 separado de C11"),
("R03","Registro faltante","IMPLEMENTADO","NULL/NOT_CALCULABLE/NO_EVIDENCE distintos de zero"),
("R04","Sequência e geografia","IMPLEMENTADO","UNIQUE(itinerário, ordem), repetição permitida, acumulada não decrescente, método e CRS"),
("R05","Viagem do veículo × corrida do passageiro","IMPLEMENTADO","nenhuma tabela de passageiro nominal"),
("R06","GPS e bilhetagem condicionais","IMPLEMENTADO","execução opcional; ausência = NO_EVIDENCE"),
("R07","Comparação antes/depois","PARCIAL","grupo de comparabilidade no método C23; comparação automática não implementada"),
("R08","Segurança","NAO_IMPLEMENTADO","sem RBAC (v0.5); escrita via CLI local; API v2 só leitura + materialização idempotente"),
("R09","Acessibilidade ≠ proximidade","IMPLEMENTADO","proxy por centróide rotulado; A1 NOT_CALCULABLE"),
("R10","Governança","NAO_IMPLEMENTADO","sem fluxo de aprovação (v0.5)"),
("R11","Instância diária","IMPLEMENTADO","UNIQUE(modelo, data), exceções aplicadas, job idempotente"),
("R12","Horários","IMPLEMENTADO","segundos de serviço >24h, referência meio-dia−12h, data civil separada"),
("R13","Execução","IMPLEMENTADO","uma revisão vigente, cancelamento exige evidência, C27→C07 por gatilho"),
("R14","Proveniência","IMPLEMENTADO","C19 com natureza; C30 N:N; método C23"),
("R15","Estratos e unidades","PARCIAL","estrato em C18; C28 não implementado"),
("R16","Integridade das ações","NAO_IMPLEMENTADO","C16 previsto na v0.5"),
]

# code, name, formula/rule, unit, status, method_id
INDICATORS = [
("L1","Cobertura diurna IPTC (SPTrans)","População ponderada do grid a até 300 m (linha reta) de ponto da rede diurna / população × 100","%","PUBLISHED_EXTERNAL",None),
("L2","Cobertura noturna IPTC (SPTrans)","População ponderada do grid a até 300 m (linha reta) de ponto da rede noturna / população × 100","%","PUBLISHED_EXTERNAL",None),
("A1","Cobertura caminhável com oferta","100 × população alcançada uma vez por percurso caminhável ≤ 500 m a ponto ativo com oferta na data/faixa / população elegível","%","SPECIFIED_NOT_IMPLEMENTED","A1_SIGTP_WALK500_v1"),
("A2","Oferta temporal potencial","100 × população com ponto alcançável com ≥ 1 partida programada na data/faixa / população elegível","%","SPECIFIED_NOT_IMPLEMENTED","A2_SIGTP_v1"),
("A3","Equidade territorial","A1_grupo − A1_referência","p.p.","SPECIFIED_NOT_IMPLEMENTED","A3_SIGTP_v1"),
("A4","Paradas vistoriadas acessíveis","100 × paradas vistoriadas aprovadas / paradas vistoriadas elegíveis (+ taxa de vistoria)","%","SPECIFIED_NOT_IMPLEMENTED","A4_SIGTP_v1"),
("A5","Frequência programada e realizada","partidas distintas por parada/linha/sentido e janela ÷ horas; programado e observado separados","partidas/h","SPECIFIED_NOT_IMPLEMENTED","A5_SIGTP_v1"),
("A6","Comprometimento de renda","mediana de 100 × despesa mensal de ônibus ÷ renda domiciliar (pesos amostrais, renda > 0)","%","SPECIFIED_NOT_IMPLEMENTED","A6_SIGTP_v1"),
("A7","Segurança viária no entorno","sinistros registrados por km de rede caminhável avaliada, com gravidade e cobertura","sinistros/km","SPECIFIED_NOT_IMPLEMENTED","A7_SIGTP_v1"),
("A8","Acesso potencial a destinos essenciais","100 × população que alcança destino da categoria em tempo máximo / população elegível","%","SPECIFIED_NOT_IMPLEMENTED","A8_SIGTP_v1"),
("O1","Cumprimento comprovado","100 × viagens programadas elegíveis com conclusão comprovada / viagens programadas elegíveis","%","IMPLEMENTED","O1_SIGTP_v0.2"),
("O2","Pontualidade observada","100 × partidas observadas dentro da tolerância aprovada / partidas observadas elegíveis","%","SPECIFIED_NOT_IMPLEMENTED","O2_SIGTP_v1"),
("O3","Intervalo entre veículos","P50/P90 de |intervalo observado − previsto| em pares correspondentes","min","SPECIFIED_NOT_IMPLEMENTED","O3_SIGTP_v1"),
("O4","Tempo realizado de viagem","P50/P90 de chegada real − partida real em viagens concluídas com relógios válidos","min","SPECIFIED_NOT_IMPLEMENTED","O4_SIGTP_v1"),
("G1","Ações verificadas no prazo","100 × ações vencidas no período concluídas e verificadas até o prazo / ações com prazo no período","%","SPECIFIED_NOT_IMPLEMENTED","G1_SIGTP_v1"),
("Q1","Completude da fonte","100 × registros com campos obrigatórios válidos / registros elegíveis recebidos","%","SPECIFIED_NOT_IMPLEMENTED","Q1_SIGTP_v1"),
("Q2","Cobertura de observação","100 × viagens programadas elegíveis com evidência suficiente / viagens programadas elegíveis","%","IMPLEMENTED","Q2_SIGTP_v0.2"),
("Q3","Auditabilidade","100 × indicadores publicados com fonte, método, valor, versão e num./den. (ou justificativa) / indicadores publicados","%","SPECIFIED_NOT_IMPLEMENTED","Q3_SIGTP_v1"),
("11.2.1","Indicador ODS oficial","Metodologia ONU/UN-Habitat com desagregações por sexo, idade e deficiência","%","SPECIFIED_NOT_IMPLEMENTED","UN_SDG_11_2_1_REFERENCE"),
]

# class, name, status, persistence, note
CLASSES = [
("C01","ÓrgãoGestor","NAO_IMPLEMENTADO","—","Sem adesão institucional; registrar quando houver órgão parceiro (v0.5)"),
("C02","Operadora","PARCIAL","agencies","agency.txt do GTFS; vigência e vínculo C01 ausentes"),
("C03","ZonaAnálise","PARCIAL","zones","Zonas sintéticas com centróide; polígonos/CRS/versão de malha na v0.3"),
("C04","Linha","PARCIAL","routes","Linha por snapshot GTFS; vigência própria e status operacional ausentes"),
("C05","Itinerário","IMPLEMENTADO","itinerary_versions","Variante = sentido + shape + sequência + regras de embarque; versão = snapshot"),
("C06","PontoParada","PARCIAL","stops","location_type/parent_station; status e vigência próprios ausentes"),
("C07","ParadaItinerário","IMPLEMENTADO","itinerary_stops","Distância por trecho/acumulada sobre o shape, método, qualidade, NULL sem evidência"),
("C08","CalendárioServiço","IMPLEMENTADO","calendar + feeds.timezone","Fuso IANA no snapshot"),
("C09","ViagemProgramada","IMPLEMENTADO","scheduled_trip_instances","Data de serviço, instantes UTC/local, data civil, UNIQUE(modelo, data)"),
("C10","Veículo","PARCIAL","vehicles","Mínimo para alocação opcional e checagem de sobreposição; sem manutenção"),
("C11","ExecuçãoViagem","IMPLEMENTADO","trip_executions","Revisões, uma vigente, evidência obrigatória exceto INDETERMINATE"),
("C12","ObservaçãoPosição","NAO_IMPLEMENTADO","—","Depende de AVL autorizado (Olho Vivo) — v0.3/v0.5"),
("C13","MediçãoDemanda","NAO_IMPLEMENTADO","—","Sem contagens agregadas autorizadas"),
("C14","AvaliaçãoPonto","NAO_IMPLEMENTADO","—","Formulário de vistoria na v0.5"),
("C15","Ocorrência","NAO_IMPLEMENTADO","—","Workflow P07 na v0.5"),
("C16","AçãoMelhoria","NAO_IMPLEMENTADO","—","Workflow P08–P10 na v0.5"),
("C17","MediçãoAcesso","NAO_IMPLEMENTADO","—","A1 exige rede caminhável C21/C29 e população C28 (v0.4)"),
("C18","IndicadorHistórico","IMPLEMENTADO","indicator_results","Série IPTC publicada (sem numeradores inventados) e status NOT_CALCULABLE"),
("C19","FonteDados","IMPLEMENTADO","data_sources","Natureza: REAL_PUBLICADO, REAL_OBSERVADO, PLANEJADO, SINTETICO, PROXY_DERIVADO"),
("C20","Auditoria","PARCIAL","audit_log","Trilha de importação, materialização e revisões; sem ator autenticado"),
("C21","RedeCaminhável","NAO_IMPLEMENTADO","—","OSM/GeoSampa + PostGIS na v0.4"),
("C22","DestinoEssencial","NAO_IMPLEMENTADO","—","Insumo do A8 na v0.4"),
("C23","VersãoMetodologia","IMPLEMENTADO","indicator_methods","Métodos publicados externos e do SIGTP com status"),
("C24","Evidência","PARCIAL","trip_executions.evidence","Referência textual de evidência da execução; anexos/hash na v0.5"),
("C25","ModeloViagem","IMPLEMENTADO","trip_models","Trip GTFS recorrente, segundos de serviço"),
("C26","HorárioProgramadoParada","IMPLEMENTADO","scheduled_stop_times","Por ocorrência C07; exato/aproximado/não fornecido"),
("C27","PassagemObservadaParada","IMPLEMENTADO","observed_stop_passages","FK para C07 do itinerário correto (gatilho)"),
("C28","PopulaçãoEstrato","NAO_IMPLEMENTADO","—","Zonas demo têm população total sintética; estratos IBGE na v0.3"),
("C29","SegmentoCaminhável","NAO_IMPLEMENTADO","—","v0.4"),
("C30","IndicadorFonte","IMPLEMENTADO","indicator_result_sources","N:N resultado–fonte com papel"),
("C31","ExceçãoCalendário","IMPLEMENTADO","calendar_dates","Adição/remoção aplicadas antes de gerar C09"),
("C32","AtorResponsável","NAO_IMPLEMENTADO","—","Depende de RBAC (v0.5)"),
("C33","MediçãoCusto","NAO_IMPLEMENTADO","—","Tarifa publicada ≠ custo domiciliar; fonte condicional"),
("C34","EventoSegurança","NAO_IMPLEMENTADO","—","Fonte oficial georreferenciada condicional"),
]
