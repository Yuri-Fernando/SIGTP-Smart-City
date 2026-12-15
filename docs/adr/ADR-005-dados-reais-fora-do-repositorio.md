# ADR-005 — Dados reais fora do repositório e do Drive, em banco separado; proxy cadastral rotulado

- Status: aceito (v0.7.0, 15/12/2026)
- Contexto: primeira carga de dados reais (IBGE, GeoSampa, OSM); plano F7; regras de licença e de natureza da evidência

## Decisão

1. **Dados brutos nunca vão ao git.** Cada fonte tem seu SHA-256 e seu manifest; o repositório guarda apenas o código de download, validação e carga, mais relatórios derivados com atribuição.
2. **Dados reais ficam em disco local (D:), fora do Google Drive**, porque a sincronização trava com muitos arquivos pequenos e arquivos grandes (87 MB de setores, 31 MB de vias). O orquestrador recusa um banco dentro do repositório.
3. **Banco separado** (`SIGTP_DB` aponta para o banco real). O banco da demonstração permanece sintético; nenhum dado real é misturado com os dados inventados.
4. **Uma fonte, uma natureza.** Fontes reais entram como `REAL_PUBLICADO` em C19 com licença registrada; cálculos próprios sobre elas são `PROXY_DERIVADO`.
5. **Sem oferta, não é A1.** Com apenas o cadastro de pontos, o acesso é medido como **A1C** (rede caminhável) e **L1R** (linha reta), em tabela própria, com códigos que o CHECK de `access_measurements` não aceita como A1. Nunca se grava um A1 sem partidas na data.
6. **Resíduos explícitos.** Diferenças entre o total e as classes informadas (sexo, idade) viram categorias derivadas, limitadas a 2 %; acima disso a carga é interrompida.
7. **Login de terceiros é decisão do titular.** O GTFS e a API Olho Vivo exigem cadastro e aceite de termos no nome do autor; o sistema não os obtém por espelhos nem por contas criadas em nome dele.
8. **Espelhos de serviços públicos** (Overpass) são tentados em ordem, uma requisição por vez, sem coleta em massa.

## Consequências

- (+) Resultados reais reprodutíveis do zero com um comando (`run_real_pipeline.py`); mesma saída numérica na recarga.
- (+) A comparação com o L1 da SPTrans é feita sem forçar igualdade e sem confundir medidas.
- (−) O recorte cobre só dois distritos. A cidade inteira exige índice espacial no banco (PostGIS, ADR-003) e uma carga maior.
- (−) O resultado depende de datas diferentes (Censo 2022, cadastro atual de pontos, série de nov/2023–2024) e de uma rede do OSM sem barreiras.
