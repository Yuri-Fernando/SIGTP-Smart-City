"""Traceability catalogue aligned with the final academic version 4.0 (ODS 11 / Meta 11.2).

Q01–Q15 are MANAGEMENT QUESTIONS; Q1–Q3 are QUALITY INDICATORS. They are different things.
Status vocabulary for implementation: IMPLEMENTADO, IMPLEMENTADO_DEMO, PARCIAL, NAO_IMPLEMENTADO.
"""

QUESTIONS = [
("Q01","Linhas/sentidos por bairro e faixa?","P02,P03","C03-C09,C25,C26,C31","Oferta vigente por interseção territorial e partidas elegíveis.","PARCIAL: oferta por data/faixa (C09/C26) e zonas C03; interseção polígono–parada por zona ainda não exposta"),
("Q02","Moradores com acesso a pé?","P01,P02,P03,P06","C03,C06,C07,C09,C17,C21,C23,C25,C26,C28,C29","A1; 500 m caminháveis, população sem duplicidade.","PARCIAL: A1C/L1R reais em Parelheiros e Marsilac (rede OSM + Censo 2022 + cadastro de pontos); A1 aguarda o GTFS"),
("Q03","Zonas com menor oferta/frequência?","P03,P06","C03,C06,C09,C17,C25,C26,C27,C28","A2/A5; planejado separado de observado.","IMPLEMENTADO_DEMO: A2 por janela e A5 programado/observado; demo sintética"),
("Q04","Viagens concluídas, canceladas ou indeterminadas?","P03,P04,P05","C09,C11,C19,C25,C31","O1/Q2; uma instância por data; ausência ≠ cancelamento.","IMPLEMENTADO_DEMO: O1/Q2 por data de serviço; dados de execução apenas sintéticos"),
("Q05","Linhas com maior atraso de partida?","P04,P05,P06","C04,C09,C11,C25","O2 e P50/P90 do atraso em minutos, tolerância definida.","IMPLEMENTADO_DEMO: O2 e P50/P90 do atraso; tolerância é parâmetro de demonstração não aprovado"),
("Q06","Onde a regularidade é pior?","P04,P05,P06","C04,C05,C07,C09,C11,C26,C27","O3; pares conciliados por parada/sentido/faixa.","IMPLEMENTADO_DEMO: O3 com pares correspondentes e pares não conciliados reportados"),
("Q07","Duração P50/P90 por sentido/turno?","P04,P05,P06","C05,C09,C11,C25","O4; excluir registros inconclusivos.","IMPLEMENTADO_DEMO: O4 P50/P90 em viagens concluídas"),
("Q08","Pontos com barreiras?","P02,P06,P07","C06,C14,C15,C23,C24,C32","A4 e cobertura de vistoria.","IMPLEMENTADO: vistorias C14 + A4 e taxa de vistoria (sem vistorias reais carregadas)"),
("Q09","Diferenças de acesso por zona/grupo?","P01,P02,P03,P06","C03,C06,C17,C21,C23,C28,C29","A3; mesma base/método; estrato válido.","IMPLEMENTADO_DEMO: A3 por grupo de zonas e estratos C28 (sexo) na demo"),
("Q10","Reclamações recorrentes aguardando ação?","P07,P08,P09","C15,C16,C24,C32","Contar por tipo/prazo; sem identificação pública.","IMPLEMENTADO: ocorrências C15/ações C16 com RBAC e resumo público com supressão"),
("Q11","Mudança após intervenção?","P09,P10","C09,C11,C16,C17,C18,C23,C30","A1/O1; antes/depois comparável, sem causalidade presumida.","PARCIAL: série C18 e G1 prontos; comparação antes/depois exige intervenção real e mesmo protocolo"),
("Q12","Resultados reproduzíveis?","P05,P06,P11","C18,C19,C20,C23,C30,C32","Q1–Q3; distinguir transcrição de reprodução.","IMPLEMENTADO: C18/C19/C23/C30, Q1 por execução ETL e Q3 sobre o registro"),
("Q13","Custo do transporte em relação à renda?","P01,P06","C03,C18,C23,C30,C33","A6; somente pesquisa válida; tarifa isolada não basta.","NAO_IMPLEMENTADO: sem pesquisa domiciliar autorizada (C33 condicional)"),
("Q14","Segurança viária no entorno das paradas?","P01,P06","C03,C21,C29,C34,C18,C23","A7; cobertura e extensão válidas.","NAO_IMPLEMENTADO: rede C21 pronta; falta fonte oficial de sinistros georreferenciada (C34)"),
("Q15","Acesso potencial a destinos essenciais?","P02,P03,P06","C09,C21,C22,C25,C26,C28,C29,C23","A8; roteamento e tempo limite validados.","NAO_IMPLEMENTADO: sem destinos C22 nem roteamento caminhada–ônibus–caminhada"),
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
("R07","Comparação antes/depois","PARCIAL","grupos de comparabilidade (C23), mesmo método/parâmetros persistidos em C17; comparação automática não implementada"),
("R08","Segurança","PARCIAL","RBAC por chave com hash, limite de taxa, logs minimizados, backup CLI; sem TLS/retenção automatizada"),
("R09","Acessibilidade ≠ proximidade","IMPLEMENTADO","proxy por centróide rotulado; A1 NOT_CALCULABLE"),
("R10","Governança","IMPLEMENTADO","decisão de ação só pelo gestor, com justificativa obrigatória (CHECK no banco)"),
("R11","Instância diária","IMPLEMENTADO","UNIQUE(modelo, data), exceções aplicadas, job idempotente"),
("R12","Horários","IMPLEMENTADO","segundos de serviço >24h, referência meio-dia−12h, data civil separada"),
("R13","Execução","IMPLEMENTADO","uma revisão vigente, cancelamento exige evidência, C27→C07 por gatilho"),
("R14","Proveniência","IMPLEMENTADO","C19 com natureza; C30 N:N; método C23"),
("R15","Estratos e unidades","IMPLEMENTADO","C28 por dimensão/categoria; A1 por estrato sem somar dimensões sobrepostas"),
("R16","Integridade das ações","IMPLEMENTADO","origem, decisão humana, responsável, prazo, evidência e verificação por outro ator"),
]

# code, name, formula/rule, unit, status, method_id
INDICATORS = [
("L1","Cobertura diurna IPTC (SPTrans)","População ponderada do grid a até 300 m (linha reta) de ponto da rede diurna / população × 100","%","PUBLISHED_EXTERNAL",None),
("L2","Cobertura noturna IPTC (SPTrans)","População ponderada do grid a até 300 m (linha reta) de ponto da rede noturna / população × 100","%","PUBLISHED_EXTERNAL",None),
("A1","Cobertura caminhável com oferta","100 × população alcançada uma vez por percurso caminhável ≤ 500 m a ponto ativo com oferta na data/faixa / população elegível","%","IMPLEMENTED","A1_SIGTP_WALK500_v1"),
("A2","Oferta temporal potencial","100 × população com ponto alcançável com ≥ 1 partida programada na data/faixa / população elegível","%","IMPLEMENTED","A2_SIGTP_v1"),
("A3","Equidade territorial","A1_grupo − A1_referência","p.p.","IMPLEMENTED","A3_SIGTP_v1"),
("A4","Paradas vistoriadas acessíveis","100 × paradas vistoriadas aprovadas / paradas vistoriadas elegíveis (+ taxa de vistoria)","%","IMPLEMENTED","A4_SIGTP_v1"),
("A5","Frequência programada e realizada","partidas distintas por parada/linha/sentido e janela ÷ horas; programado e observado separados","partidas/h","IMPLEMENTED","A5_SIGTP_v1"),
("A6","Comprometimento de renda","mediana de 100 × despesa mensal de ônibus ÷ renda domiciliar (pesos amostrais, renda > 0)","%","SPECIFIED_NOT_IMPLEMENTED","A6_SIGTP_v1"),
("A7","Segurança viária no entorno","sinistros registrados por km de rede caminhável avaliada, com gravidade e cobertura","sinistros/km","SPECIFIED_NOT_IMPLEMENTED","A7_SIGTP_v1"),
("A8","Acesso potencial a destinos essenciais","100 × população que alcança destino da categoria em tempo máximo / população elegível","%","SPECIFIED_NOT_IMPLEMENTED","A8_SIGTP_v1"),
("O1","Cumprimento comprovado","100 × viagens programadas elegíveis com conclusão comprovada / viagens programadas elegíveis","%","IMPLEMENTED","O1_SIGTP_v0.2"),
("O2","Pontualidade observada","100 × partidas observadas dentro da tolerância aprovada / partidas observadas elegíveis","%","IMPLEMENTED","O2_SIGTP_v1"),
("O3","Intervalo entre veículos","P50/P90 de |intervalo observado − previsto| em pares correspondentes","min","IMPLEMENTED","O3_SIGTP_v1"),
("O4","Tempo realizado de viagem","P50/P90 de chegada real − partida real em viagens concluídas com relógios válidos","min","IMPLEMENTED","O4_SIGTP_v1"),
("G1","Ações verificadas no prazo","100 × ações vencidas no período concluídas e verificadas até o prazo / ações com prazo no período","%","IMPLEMENTED","G1_SIGTP_v1"),
("Q1","Completude da fonte","100 × registros com campos obrigatórios válidos / registros elegíveis recebidos","%","IMPLEMENTED","Q1_SIGTP_v1"),
("Q2","Cobertura de observação","100 × viagens programadas elegíveis com evidência suficiente / viagens programadas elegíveis","%","IMPLEMENTED","Q2_SIGTP_v0.2"),
("Q3","Auditabilidade","100 × indicadores publicados com fonte, método, valor, versão e num./den. (ou justificativa) / indicadores publicados","%","IMPLEMENTED","Q3_SIGTP_v1"),
("11.2.1","Indicador ODS oficial","Metodologia ONU/UN-Habitat com desagregações por sexo, idade e deficiência","%","SPECIFIED_NOT_IMPLEMENTED","UN_SDG_11_2_1_REFERENCE"),
]

# class, name, status, persistence, note
CLASSES = [
("C01","ÓrgãoGestor","NAO_IMPLEMENTADO","—","Sem adesão institucional; registrar quando houver órgão parceiro (v0.5)"),
("C02","Operadora","PARCIAL","agencies","agency.txt do GTFS; vigência e vínculo C01 ausentes"),
("C03","ZonaAnálise","IMPLEMENTADO","zone_versions","Zonas reais: 96 distritos e 506 setores (IBGE 2022), GeoJSON EPSG:4326 com versão e fonte"),
("C04","Linha","PARCIAL","routes","Linha por snapshot GTFS; vigência própria e status operacional ausentes"),
("C05","Itinerário","IMPLEMENTADO","itinerary_versions","Variante = sentido + shape + sequência + regras de embarque; versão = snapshot"),
("C06","PontoParada","PARCIAL","stops","location_type/parent_station; status e vigência próprios ausentes"),
("C07","ParadaItinerário","IMPLEMENTADO","itinerary_stops","Distância por trecho/acumulada sobre o shape, método, qualidade, NULL sem evidência"),
("C08","CalendárioServiço","IMPLEMENTADO","calendar + feeds.timezone","Fuso IANA no snapshot"),
("C09","ViagemProgramada","IMPLEMENTADO","scheduled_trip_instances","Data de serviço, instantes UTC/local, data civil, UNIQUE(modelo, data)"),
("C10","Veículo","PARCIAL","vehicles","Mínimo para alocação opcional e checagem de sobreposição; sem manutenção"),
("C11","ExecuçãoViagem","IMPLEMENTADO","trip_executions","Revisões, uma vigente, evidência obrigatória exceto INDETERMINATE"),
("C12","ObservaçãoPosição","PARCIAL","avl_observations","Cliente Olho Vivo e armazenamento idempotente; sem coleta (token ausente) e sem map matching"),
("C13","MediçãoDemanda","NAO_IMPLEMENTADO","—","Sem contagens agregadas autorizadas"),
("C14","AvaliaçãoPonto","IMPLEMENTADO","stop_assessments","Checklist, protocolo C23, validade; não vistoriado derivado"),
("C15","Ocorrência","IMPLEMENTADO","occurrences","Protocolo, escopo obrigatório, descrição minimizada, fluxo de estados"),
("C16","AçãoMelhoria","IMPLEMENTADO","improvement_actions","Origem, decisão humana justificada, prazo, critério de aceite, verificação por outro ator"),
("C17","MediçãoAcesso","IMPLEMENTADO","access_measurements","A1/A2 por rede caminhável com população, rede, método e oferta registrados"),
("C18","IndicadorHistórico","IMPLEMENTADO","indicator_results","Série IPTC publicada (sem numeradores inventados) e status NOT_CALCULABLE"),
("C19","FonteDados","IMPLEMENTADO","data_sources","Natureza: REAL_PUBLICADO, REAL_OBSERVADO, PLANEJADO, SINTETICO, PROXY_DERIVADO"),
("C20","Auditoria","PARCIAL","audit_log","Trilha de importação, materialização, revisões e governança com ator autenticado"),
("C21","RedeCaminhável","IMPLEMENTADO","walk_networks","Versão, CRS, componentes e relatório topológico"),
("C22","DestinoEssencial","NAO_IMPLEMENTADO","—","Insumo do A8 na v0.4"),
("C23","VersãoMetodologia","IMPLEMENTADO","indicator_methods","Métodos publicados externos e do SIGTP com status"),
("C24","Evidência","IMPLEMENTADO","evidences","Um proprietário por evidência, hash opcional, estado de validação"),
("C25","ModeloViagem","IMPLEMENTADO","trip_models","Trip GTFS recorrente, segundos de serviço"),
("C26","HorárioProgramadoParada","IMPLEMENTADO","scheduled_stop_times","Por ocorrência C07; exato/aproximado/não fornecido"),
("C27","PassagemObservadaParada","IMPLEMENTADO","observed_stop_passages","FK para C07 do itinerário correto (gatilho)"),
("C28","PopulaçãoEstrato","IMPLEMENTADO","population_strata","Estratos reais de total, sexo e idade do Censo 2022; resíduos derivados e explícitos"),
("C29","SegmentoCaminhável","IMPLEMENTADO","walk_segments","Comprimento em metros, sentido, barreira excluída do roteamento"),
("C30","IndicadorFonte","IMPLEMENTADO","indicator_result_sources","N:N resultado–fonte com papel"),
("C31","ExceçãoCalendário","IMPLEMENTADO","calendar_dates","Adição/remoção aplicadas antes de gerar C09"),
("C32","AtorResponsável","IMPLEMENTADO","actors + api_keys","Perfis do Word 4.1, chaves PBKDF2, revogação"),
("C33","MediçãoCusto","NAO_IMPLEMENTADO","—","Tarifa publicada ≠ custo domiciliar; fonte condicional"),
("C34","EventoSegurança","NAO_IMPLEMENTADO","—","Fonte oficial georreferenciada condicional"),
]
