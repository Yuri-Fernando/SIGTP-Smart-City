# 🚌 SIGTP Smart City — Informação para gestão e avaliação do transporte público urbano

### Python 3.10 · FastAPI · SQLite · GTFS Schedule · Leaflet · Playwright · ODS 11

![Status](https://img.shields.io/badge/status-em%20desenvolvimento-yellow)
![Curso](https://img.shields.io/badge/UFSCar-Cidades%20Inteligentes-2563eb)
![ODS](https://img.shields.io/badge/ODS-11.2-f59e0b)
[![Testes locais](https://img.shields.io/badge/testes%20locais-29%20aprovados-0a8a0a)](VERIFICACAO_AMBIENTE.md)
[![Navegador](https://img.shields.io/badge/Chromium-1280px%20%2B%20375px-2a78d6)](VERIFICACAO_AMBIENTE.md)
![Versão](https://img.shields.io/badge/vers%C3%A3o-v0.2.0-64748b)
[![Licenciamento](https://img.shields.io/badge/licen%C3%A7a-a%20definir-64748b)](LICENCIAMENTO_A_DEFINIR.md)

<p align="center">
  <a href="docs/images/laboratorio-desktop.png"><img src="docs/images/laboratorio-desktop.png" width="88%" alt="Laboratório SIGTP com mapa esquemático da rede sintética, raio de cobertura e resultado de um cenário de parada"></a>
  <br>
  <em>Captura da aplicação local em Chromium. O mapa e o cenário usam dados sintéticos.</em>
</p>

## 🟡 Status

**Em desenvolvimento · projeto acadêmico em fase de finalização.**

O SIGTP é um projeto do curso de extensão **Introdução às Cidades Inteligentes: Conceitos, Processos e Sistemas**, da **Universidade Federal de São Carlos (UFSCar)**. A versão atual reúne o protótipo local, o registro dos métodos, a matriz de requisitos e as evidências de execução. A apresentação acadêmica e os detalhes do curso serão complementados conforme a finalização.

| Frente | Situação | Evidência ou próximo critério |
|---|---|---|
| Protótipo local | Validado no Windows | Dashboard, API e SQLite executados com a fixture original |
| Programação GTFS | Validada com dados sintéticos | Ingestão auditável e consultas por versão, dia e hora |
| Indicadores de contexto | Disponíveis | Oito registros agregados publicados pela SPTrans, com período e fonte |
| Laboratório espacial | Validado com dados sintéticos | Raio geodésico, cenários e interface a 1280 px e 375 px |
| GTFS municipal e população real | Planejado | Feed autorizado, amostra de conferência, base demográfica e recorte espacial |
| Empacotamento Docker | Configuração validada | Inicialização em contêiner pendente |
| Entrega acadêmica | Em finalização | Complementar o contexto da disciplina e organizar a apresentação |

## Descrição / Contexto

O **SIGTP** é um **Sistema de Informação para Gestão e Avaliação do Transporte Público Urbano por Ônibus**. Ele organiza o cadastro e a oferta programada em versões consultáveis, documenta referências publicadas e oferece um laboratório para explorar o efeito geométrico de uma parada hipotética.

São Paulo é o recorte documental do trabalho e a Meta 11.2 do ODS 11 orienta a pergunta de pesquisa. As rotas, as paradas, as viagens, as zonas e a população do laboratório foram criadas para a demonstração. A aplicação é um protótipo acadêmico independente.

## 🧭 Origem do Projeto

O trabalho do curso da UFSCar partiu da modelagem de processos, entidades, responsabilidades e perguntas de gestão. A implementação transforma parte desse modelo em um fluxo verificável. A mesma fonte pode ser importada novamente, identificada pelo hash e consultada por data de serviço.

O escopo acadêmico e suas dependências estão descritos na [auditoria da fase 3](docs/13_AUDITORIA_FASE3.md). O relatório original dessa fase fica no acervo local do autor.

## 🎯 Objetivo

- Ligar perguntas de gestão a dados, processos e requisitos verificáveis.
- Consultar a oferta **programada** de transporte por ônibus preservando a procedência de cada versão.
- Mostrar referências documentais e resultados experimentais com o método e as limitações à vista.
- Preparar um caminho para estudos de acesso a pé, cobertura territorial e qualidade da oferta com bases autorizadas.

## 🔬 Linha de Desenvolvimento

| Fluxo | Entrada | Saída comprovável |
|---|---|---|
| Cadastro e oferta (Q01, Q03, Q06 / P02, P03) | GTFS Schedule local ou fixture | Rotas, paradas cadastradas e passagens por dia de serviço |
| Qualidade e publicação (Q10 / P05, P11) | Estrutura importada e metadados | Relatório de qualidade com inventário, vigência e procedência |
| Cobertura (Q08 / P06) | Paradas e população sintéticas | Cobertura por centróide e variação geométrica de um cenário |
| Contexto de acesso (Q11, Q12) | Componente documental SPTrans | Indicadores publicados, com fonte, método e período |

As 12 perguntas acadêmicas e os processos P01–P11 estão na [especificação funcional](docs/01_ESPECIFICACAO_FUNCIONAL.md) e na aba **Rastreabilidade**.

## 🏗️ Arquitetura

```mermaid
flowchart LR
    OBS["Agregados publicados pela SPTrans"] --> SEED["Carga inicial"]
    DEMO["Fixture sintética"] --> SEED
    ZIP["ZIP GTFS Schedule local"] --> CLI["Validação e importação"]
    SEED --> DB[("SQLite")]
    CLI --> DB
    DB --> API["FastAPI / OpenAPI"]
    API --> UI["Dashboard web"]
    API --> GIS["Cobertura por centróide e cenário"]
    GIS --> UI
```

| Componente | Responsabilidade |
|---|---|
| `backend/sigtp` | API, consultas SQLite, validação GTFS, calendário, cálculo espacial e catálogo |
| `frontend` | Interface responsiva e mapa esquemático com Leaflet local |
| `datasets` | Fixture original, agregados documentais e catálogo de procedência |
| `scripts` | Geração da demonstração, importação e execução local |
| `backend/tests` | Verificação do domínio, calendário, importação, persistência e HTTP |
| `runtime` | Arquivos gerados de execução local, incluindo o banco SQLite |

A arquitetura, o esquema relacional e as decisões do MVP estão na [documentação de dados](docs/02_ARQUITETURA_E_DADOS.md).

## ⚙️ Funcionamento

1. A API carrega a fixture nativa e os indicadores documentais na inicialização, inclusive se houver um GTFS previamente importado.
2. O CLI lê um ZIP local, valida arquivos e relacionamentos, filtra viagens de ônibus e registra a versão com SHA-256, origem e licença declarada.
3. A importação grava as tabelas em uma transação. Uma reimportação do mesmo conteúdo preserva o identificador da versão.
4. O calendário semanal e suas exceções selecionam os serviços ativos. Horários GTFS a partir de 24h pertencem ao dia de serviço consultado.
5. No laboratório, a aplicação mede a distância Haversine do centróide de cada zona ao ponto sintético mais próximo. O percentual é ponderado pela população sintética total. A ausência de denominador aparece como N/D.
6. A simulação recalcula a cobertura com uma parada hipotética e mostra a diferença em pontos percentuais. O cenário é temporário.

## 📡 Dados e Contratos

| Fonte | Significado no SIGTP | Acesso |
|---|---|---|
| Agregados SPTrans de 2023 a 2025 | Valores publicados com fonte e método de referência | Painel executivo e `GET /api/observed` |
| Fixture nativa | Rede e população inventadas para demonstração | Análise espacial e `/api/demo/*` |
| GTFS Schedule importado | Oferta planejada da versão selecionada | Programação GTFS e `/api/network/{feed_id}/*` |
| Cenário de parada | Comparação geométrica sobre a fixture | `POST /api/demo/scenario/add-stop` |

A [metodologia](docs/03_METODOS_INDICADORES.md) define o indicador documental, o proxy sintético e os requisitos para o indicador oficial ODS 11.2.1. Os dados de entrada e as condições de uso estão no [catálogo de fontes](docs/04_FONTES_E_PROCEDENCIA.md).

## 🖥️ Aplicação

| Aba | O que conferir |
|---|---|
| **Painel executivo** | Indicadores publicados, períodos de referência e diferenças de método |
| **Análise espacial** | Rede fictícia, alcance por distância e efeito de uma parada hipotética |
| **Programação GTFS** | Origem e hash por versão, qualidade do feed, rotas, paradas e passagens paginadas |
| **Qualidade de dados** | Contagens, integridade e restrições da demonstração |
| **Rastreabilidade** | Matriz de perguntas, processos e entidades do trabalho |

## 🧠 Verificação / Modelagem

- **Dados e persistência.** Separação de fontes, inicialização após uma importação anterior, idempotência e reversão de transações inválidas.
- **Calendário.** Dias úteis, exceções, serviço após a meia-noite, ordenação e paginação das passagens.
- **Geometria.** Distância, ponderação, raio, cenário e ausência de denominador.
- **Navegador.** Troca de feed, mudanças de raio, reconsulta do cenário e 12 perguntas renderizadas, em duas larguras.
- **Contratos.** Swagger e JSON OpenAPI conferidos. O [workflow de testes](.github/workflows/tests.yml) está configurado para execução manual.

Consulte os comandos, o ambiente e os resultados no [registro da verificação](VERIFICACAO_AMBIENTE.md).

## 🧪 Desenvolvimento Experimental

O ensaio importa o mesmo ZIP antes do primeiro início e repete a operação para verificar o identificador. Em seguida, consulta passagens em um dia com serviço e em um sábado sem serviço na fixture. No mapa, altera o raio, insere um ponto e recalcula a cobertura do cenário.

O experimento verifica o comportamento do software sobre um cenário controlado. Estudos sobre acessibilidade e mudanças reais de oferta exigem bases autorizadas, um método territorial explícito e comparação com observações.

## 🛠️ Tecnologias

| Camada | Ferramentas |
|---|---|
| API e dados | Python 3.10, FastAPI, OpenAPI, SQLite |
| Interface | HTML, CSS, JavaScript e Leaflet 1.9.4 distribuído localmente |
| Intercâmbio | GTFS Schedule, CSV, JSON, ZIP e SHA-256 |
| Testes | pytest, TestClient, Playwright e Chromium |
| Execução | Uvicorn e configuração para Docker Compose |

## 📊 Resultados

Resultados da execução local registrada em 18/11/2026.

| Métrica de verificação | Resultado |
|---|---|
| Suíte automatizada | 29 testes aprovados |
| ZIP GTFS sintético importado | 4 rotas, 9 paradas, 16 viagens e 72 registros em paradas |
| Consulta às 06h de 18/11/2026 | 34 passagens programadas |
| Consulta às 06h de 21/11/2026 | Zero passagens programadas no calendário da fixture |
| Identidade do ZIP | Hash igual em duas gerações e ID preservado na reimportação |
| Interface | Cinco abas verificadas em 1280 px e 375 px |
| Base documental | Oito registros agregados publicados para consulta |

## 🖼️ Evidências

<p align="center">
  <a href="docs/images/programacao-desktop.png"><img src="docs/images/programacao-desktop.png" width="72%" alt="Programação GTFS com fonte sintética, SHA-256, calendário, inventário e tabela de paradas"></a>
  <br>
  <em>Programação GTFS com a versão sintética importada e seu inventário.</em>
</p>

- [Laboratório no desktop](docs/images/laboratorio-desktop.png) e [no celular](docs/images/laboratorio-mobile.png).
- [Programação GTFS no desktop](docs/images/programacao-desktop.png) e [no celular](docs/images/programacao-mobile.png).
- [Resultados e limites da verificação](VERIFICACAO_AMBIENTE.md).

## 🚀 Aplicações

- Ensino de sistemas de informação, mobilidade urbana e governança de dados.
- Demonstração de ingestão reprodutível e auditoria de programação de transporte.
- Validação de requisitos de uma futura análise de cobertura e oferta.
- Preparação de um piloto acadêmico com dados municipais autorizados.

## 🔭 Visão de Longo Prazo

Construir uma base territorial rastreável com versões da rede e do calendário, população de referência e trajetos caminháveis. Após essa etapa, estudar a distribuição da oferta por território e horário. Dados operacionais observados podem embasar avaliações de regularidade e pontualidade quando houver cobertura e qualidade suficientes.

## 🗺️ Roadmap

| Etapa | Escopo | Situação |
|---|---|---|
| 0 | Protótipo local, fixture, documentação e requisitos | Entregue |
| 1 | Auditoria por versão, consulta GTFS e piloto autorizado | Fluxo sintético validado. Piloto municipal pendente |
| 2 | População por recorte, geometria e auditoria de qualidade espacial | Planejada |
| 3 | Acessibilidade pela malha caminhável e análise da oferta por horário | Planejada |
| 4+ | Calibração com operação observada e avaliação de intervenções | Condicionada aos dados e à validação técnica |

Consulte o [roteiro de evolução](docs/09_EVOLUCAO_PRODUTO.md) para dependências e critérios de aceite.

## 🕓 Histórico e Mudanças

| Versão | Entrega |
|---|---|
| `0.1.0` | Primeira versão com API, SQLite, dados de demonstração e laboratório espacial |
| `0.2.0` | Inicialização corrigida, importação reproduzível, auditoria GTFS, paginação, mapa local e testes de ponta a ponta |

[Changelog completo](CHANGELOG.md).

## 🔮 Próximos Passos

1. Complementar os detalhes do curso e finalizar o material de apresentação acadêmica.
2. Validar um feed municipal autorizado contra uma amostra de rotas e horários da operadora.
3. Implementar fuso de agência, horários por frequência, geometrias e transferências com critérios independentes de verificação.
4. Incorporar população e a rede de caminhada de um território piloto e documentar o método antes de calcular indicadores territoriais.
5. Medir memória, tempo de importação e latência de consulta em escala representativa.

## ▶️ Como rodar localmente

Na raiz do repositório, com Python 3.10, instale as dependências e inicie o servidor.

```bash
python -m pip install -r backend/requirements.txt
python -m uvicorn sigtp.api:app --app-dir backend --host 127.0.0.1 --port 8000
```

Abra o [dashboard](http://127.0.0.1:8000), a [documentação interativa](http://127.0.0.1:8000/docs) ou o [contrato JSON](http://127.0.0.1:8000/openapi.json).

### Testar e importar a demonstração

```bash
python -m pip install -r backend/requirements-dev.txt
python -m pytest -q
python scripts/generate_demo_data.py
python scripts/build_demo_gtfs.py
python scripts/import_gtfs.py datasets/demo/demo_gtfs_original_sintetico.zip --source "Teste sintético original" --license-status confirmed_redistributable
```

Na aba **Programação GTFS**, selecione o ZIP sintético e consulte o dia 18/11/2026 às 06h. Experimente também 21/11/2026 e compare o resultado. A API do feed fornece os mesmos dados.

| Método | Caminho |
|---|---|
| GET | `/api/health` |
| GET | `/api/feeds` |
| GET | `/api/network/{feed_id}/quality` |
| GET | `/api/network/{feed_id}/routes` e `/api/network/{feed_id}/stops` |
| GET | `/api/network/{feed_id}/departures?service_date=2026-11-18&hour=6` |
| GET | `/api/demo/coverage?radius_m=500` |
| POST | `/api/demo/scenario/add-stop` |

Para dados próprios fictícios, o CLI também aceita `--synthetic`. Documente a origem e a licença de um feed de terceiros antes de importá-lo.

### Docker Compose

```bash
docker compose up --build
```

O Compose configura a porta em loopback e um volume local para o banco. A configuração foi conferida. A inicialização em contêiner depende da validação com o daemon ativo.

## 📁 Estrutura do Repositório

```text
backend/
  sigtp/           API, banco, calendário, importador, indicadores e catálogo
  tests/           Suíte automatizada
frontend/          Dashboard e biblioteca Leaflet local
datasets/
  demo/            Fixture e GTFS inteiramente sintéticos
  observed/        Agregados documentais e atribuições
  manifests/       Catálogo de fontes
docs/              Especificação, métodos, evidências e roteiro acadêmico
scripts/           Execução local, geração e importação
.github/           Workflow de testes manual
```

## 📚 Documentação

| Material | Conteúdo |
|---|---|
| [Requisitos e processos](docs/01_ESPECIFICACAO_FUNCIONAL.md) | Q01–Q12 e P01–P11 |
| [Arquitetura e dados](docs/02_ARQUITETURA_E_DADOS.md) | Esquema, integrações e decisões |
| [Métodos e indicadores](docs/03_METODOS_INDICADORES.md) | Fórmulas, denominadores e interpretação |
| [Fontes e procedência](docs/04_FONTES_E_PROCEDENCIA.md) | Origem, referência e uso dos dados |
| [Qualidade e testes](docs/05_QUALIDADE_E_TESTES.md) | Casos e critérios de aceite |
| [Segurança e LGPD](docs/06_SEGURANCA_LGPD.md) | Tratamento dos dados e limites operacionais |
| [Plano científico](docs/07_PLANO_CIENTIFICO.md) | Perguntas de pesquisa e desenho experimental |
| [Roteiro de evolução](docs/09_EVOLUCAO_PRODUTO.md) | Etapas, riscos e dependências |
| [Auditoria da fase 3](docs/13_AUDITORIA_FASE3.md) | Rastreabilidade da entrega acadêmica |
| [Verificação do ambiente](VERIFICACAO_AMBIENTE.md) | Comandos, resultados e pendências da validação |

## ⚠️ Limitações

- O piloto validado usa a fixture sintética. O recorte municipal real depende de GTFS autorizado e de conferência com a programação da operadora.
- O mapa do laboratório ilustra a distância geodésica por centróide. O indicador oficial **ODS 11.2.1** exige um método de acessibilidade, rede caminável e dados demográficos adequados.
- GTFS Schedule descreve a programação. A avaliação da operação exige evidência de passagem ou de viagem observada.
- O subconjunto atual trata horários fixos de ônibus. Frequências, geometrias, transferências e fuso da agência estão no roteiro de evolução.
- Escala municipal, implantação e operação contínua exigem validações específicas.

## Status Final

**🟡 Em desenvolvimento.** O protótipo local e suas evidências técnicas estão disponíveis. O projeto do curso de Cidades Inteligentes da UFSCar está sendo finalizado.

## Contexto / Observações

O trabalho usa São Paulo como recorte dos indicadores documentais. A representação espacial é uma demonstração acadêmica, e os valores agregados atribuídos à SPTrans são mantidos com sua procedência no conjunto de dados. O repositório documenta o protótipo desenvolvido pelo autor no contexto do curso.

## 🔗 Projetos Relacionados

- [BuildingEdge BMS Lab](https://github.com/Yuri-Fernando/BuildingEdge-BMS-Lab) · Telemetria predial e observabilidade.
- [Industrial Control Lab](https://github.com/Yuri-Fernando/Industrial-Control-Lab) · Controle industrial e integração de dados.
- [ReconPilot AI](https://github.com/Yuri-Fernando/reconpilot-ai) · Importação determinística e rastreabilidade de decisões.

## 🤖 Autor

**Yuri Fernando Dubbern** · Projeto acadêmico para o curso de Cidades Inteligentes da UFSCar. [Perfil no GitHub](https://github.com/Yuri-Fernando)

## Licença

O licenciamento do código original está **a definir**. A distribuição local do Leaflet inclui sua [licença BSD-2-Clause](frontend/vendor/leaflet/LICENSE). As regras do código, da documentação e das fontes de dados estão no [aviso de licenciamento](LICENCIAMENTO_A_DEFINIR.md).
