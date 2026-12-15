# 04 — Datasets, aquisição, direitos de uso e governança

## 1. Catálogo verificável

| Fonte | Aplicação | Aquisição sugerida | Observação |
|---|---|---|---|
| SPTrans RIA 2025 | Medidas agregadas efetivamente publicadas | https://www.sptrans.com.br/relatorio-integrado-da-administracao-2025/ | HTML oficial; valores não recalculados |
| SPTrans RIA 2024 | Série e heterogeneidade territorial | https://www.sptrans.com.br/relatorio-integrado-da-administracao-2024/ | Conferir métodos divergentes dentro do documento |
| SPTrans RIA 2023 | Comparação documental | https://www.sptrans.com.br/relatorio-integrado-da-administracao-2023 | Não presumir séries homogêneas |
| SPTrans Olho Vivo | AVL/veículos em tempo real | https://www.sptrans.com.br/desenvolvedores/api-do-olho-vivo-guia-de-referencia/ | Chave de acesso, limites e termos |
| GTFS Schedule | Linhas, paradas, viagens planejadas | https://gtfs.org/documentation/schedule/reference/ | Não é execução real; verificar versão e licença feed |
| Transitland catalog SPTrans | Localizar feed/revisões possíveis | https://www.transit.land/data/feeds/f-6gy-sptrans | Agregador de terceiros: origem/atualidade e direitos a verificar |
| GeoSampa | Limites e camadas espaciais municipais | https://novogeosampa.prefeitura.sp.gov.br/ | Metadados, atualizações e licenças específicas |
| IBGE Censo 2022 | População/grids/desagregação disponível | https://www.ibge.gov.br/estatisticas/sociais/populacao/22827-censo-demografico-2022.html | Código espacial, escala e supressão estatística |
| OSM | Grafo viário/pedestre | https://www.openstreetmap.org/copyright | ODbL; atribuição e condições de reutilização |
| UN-Habitat 11.2.1 | Método global harmonizado | https://unhabitat.org/11-2-transport-system | Checar atualização de metadados |
| ONU ODS 11 | Objetivo e indicador | https://sdgs.un.org/goals/goal11 | Definição global, não base municipal |
| NASA 11.2.1 2023 | Comparação exploratória | https://data.nasa.gov/dataset/sdg-indicator-11-2-1-urban-access-to-public-transport-2023-release | Não substitui protocolo municipal/local e não incluído |

## 2. O que está realmente dentro do pacote

1. `datasets/observed/sptrans_indicators_2023_2025.csv`: **oito registros de medidas agregadas publicadas**, cuidadosamente rotulados como resultado secundário oficial publicado, sem microdados.
2. `datasets/demo/`: **totalmente inventado** pelo script `scripts/generate_demo_data.py` para testes de relacionamento e visualização.
3. `datasets/manifests/CATALOGO_FONTES.csv`: indica o que existe, o que está pendente e restrições de uso.
4. `academic/ODS11_META11_2_fase3_referencia.docx`: artefato anterior do projeto para manter alinhamento.

**Não estão no pacote:** relatório integral de terceiro, GTFS São Paulo completo, coordenadas reais de pontos de ônibus, dados pessoais de passageiros, credenciais SPTrans, malha IBGE/GeoSampa, ruas OSM, registros reais de AVL, comprovantes de auditoria institucional.

## 3. Importação GTFS: checklist

- Confirmar origem primária, link, data de obtenção, licença, período coberto e checksum do arquivo.
- Verificar se os arquivos obrigatórios estão presentes: `agency`, `routes`, `stops`, `trips`, `stop_times` (no protótipo, `agency` não é ingerido e deve ser validado em versão futura).
- Confirmar `calendar` e/ou `calendar_dates` e lógica de exceções; horários acima de 24h são válidos.
- Filtrar `route_type=3` (ônibus), com tipos estendidos 700–799; não confundir linhas e viagens.
- Validar lat/lon, integridade de `stop_id`, `route_id`, `trip_id`; limpar registros inválidos **antes** de usar indicadores.
- Analisar dados sem `wheelchair_boarding`, padrões de agência e codificações não UTF-8 (importador v0.1 exige UTF-8).
- Não sobrescrever outro snapshot; comparar versões por SHA-256, registrar data e resultados da validação.

O importador aceita a programação fixa de ônibus, com validação estrutural e transação por snapshot. A tela **Programação GTFS** identifica os arquivos fora do escopo encontrados na raiz do ZIP. Viagens de ônibus modeladas em `frequencies.txt` são recusadas para evitar apresentar horários de modelo como partidas. A auditoria cobre o subconjunto persistido. Para um feed municipal, faça também a comparação manual da programação e a verificação independente da licença.

## 4. Olho Vivo — plano de coleta futuro

A API oficial da SPTrans exige cadastro de desenvolvedor/chave. Abrange posições de veículos e outros dados da operação, sujeito a contrato e limitação de uso. Antes de integrar: revisar documentação de versão, token, requisições, autenticação e limites; criar coletor com timeout, retry com backoff, carimbo UTC e timezone local, checkpoint, retenção de raw e monitor de perdas. Não registrar chaves em Git ou logs. Confirmar permissão de armazenar e redistribuir dados derivados.

**Cuidado:** coordenada GPS isolada não comprova parada específica nem embarque. O matching requer tolerância espacial, sequência temporal, sentido, eventos de início/fim e taxa de cobertura.

## 5. Dados pessoais e LGPD

- Priorizar dados públicos agregados, nunca capturar CPF/biometria/histórico nominal sem finalidade institucional, base legal e avaliação de impacto.
- Dados socioeconômicos com estratos pequenos requerem minimização e agregação; não inferir deficiência pela ausência de informação.
- Dados de pessoas com deficiência/condições sensíveis exigem proteção reforçada e finalidade verificável.
- Nas análises e mapas públicos, bloquear reidentificação por pequenas contagens ou cruzamento espacial-temporal.
- Registro de consentimento não deve ser presumido como única base legal; avaliar a base apropriada para poder público com jurídico/encarregado.

## 6. Custos e operação

A versão 0.1 roda localmente sem serviços de nuvem. Para produção, prever custos de processamento de mapas, servidor, observabilidade, backup, armazenamento bruto, conexão contínua com AVL, certificação/licença de dados e equipe multidisciplinar. Não confiar em tiles públicos gratuitos como infraestrutura de mapa comercial de alta carga. Consultar política da fonte cartográfica.

## 7. Checklist de disponibilidade

| Dataset | Disponível no zip? | Pode gerar análise espacial real? |
|---|---|---|
| CSV RIA SPTrans agregado | Sim | Não, só relatório agregado |
| GTFS fixture | Sim (normalizada) | Não, rede totalmente inventada |
| GTFS real | Não | Parcial, oferta planejada |
| Malha populacional real | Não | Sim, após integração e qualidade |
| Grafo caminhável validado | Não | Sim, após integração e QA |
| GPS AVL | Não | Pode verificar operação com qualidade suficiente |
| Tarifas e acessibilidade | Não | Necessárias para avaliação multidimensional |


## Atualização de 15/12/2026 — fontes reais conectadas

IBGE (Censo 2022: agregados por distrito e setor, malhas), GeoSampa (`ponto_onibus`) e OpenStreetMap (vias, Overpass) estão carregados em um banco de dados reais separado. Endereços, datas de acesso, tamanhos, SHA-256 e licenças em `docs/17_DADOS_REAIS.md`. O GTFS da SPTrans e a API Olho Vivo continuam **não obtidos** (login do desenvolvedor).
