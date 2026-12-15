# Dados reais conectados (v0.7.0) — fontes, método, resultados e limites

Acesso realizado em **15/12/2026**. Esta é a primeira rodada com dados reais do SIGTP: população do Censo 2022, malha de setores e distritos, pontos de ônibus oficiais e vias do OpenStreetMap, no recorte de **Parelheiros e Marsilac**. Os dados brutos **não estão no repositório**: ficam fora do git e do Drive (`D:\Cache Drive\Claude Temp\...`), e cada arquivo é identificado por SHA-256. O repositório contém o código que os baixa, valida e carrega, mais o relatório de resultados derivado.

> **O que isto não é.** Sem o GTFS da SPTrans (horários), não há como calcular o **A1** (que exige uma partida na data) nem o indicador oficial 11.2.1. O que foi calculado é o **A1C** (acesso a pé a um *ponto cadastrado*) e o **L1R** (reprodução em linha reta do raciocínio do IPTC). Ambos são `PROXY_DERIVADO` e nunca são gravados como A1.

## 1. Fontes

| Fonte | Conteúdo | Acesso | Tamanho | SHA-256 (16 primeiros) | Licença / termos |
|---|---|---|---|---|---|
| IBGE — Censo 2022, agregados por distrito (`demografia`) | moradores por sexo e faixa etária, 96 distritos de SP | FTP público do IBGE | 894.983 B | `3fab5f884e1978d8` | dados abertos do IBGE; citar a fonte |
| IBGE — agregados por distrito (`básico`) | conferência de totais | idem | 604.488 B | `c0ce6f26d8dd8dd3` | idem |
| IBGE — malha de distritos de SP (shapefile, SIRGAS 2000) | polígonos dos distritos | idem | 12.730.296 B | `7d666a655badb58a` | idem |
| IBGE — malha de setores censitários de SP | 506 setores de Parelheiros e Marsilac com população | idem | 86.608.666 B | `dd0a9a5439382437` | idem |
| IBGE — agregados por setor (`demografia`) | moradores e sexo por setor | idem | 22.554.090 B | `f8486233ce2f6559` | idem |
| GeoSampa — camada `ponto_onibus` (WFS, 22.591 pontos) | cadastro de pontos de ônibus, derivado do GTFS da SPTrans | serviço WFS da Prefeitura | 9.377.683 B | `65be2ca5a02b176a` | GeoSampa dados abertos — **conferir termos** antes de redistribuir |
| OpenStreetMap — vias da caixa do estudo (Overpass) | 34.551 vias baixadas, 34.397 usadas | espelho público do Overpass | 31.149.939 B | `64fac3c8da438872` | **ODbL © OpenStreetMap contributors** — atribuição obrigatória |

O CRS do IBGE (SIRGAS 2000) foi tratado como EPSG:4326: a diferença é inferior a 1 m e fica registrada no manifest.

## 2. O que foi carregado (banco de dados reais, fora do repositório)

| Etapa | Resultado |
|---|---|
| Distritos (C03) e população (C28) | 96 distritos; 11.441.079 moradores; 1.438 estratos (total, sexo e idade) |
| Setores (C03/C28) | 506 setores de Parelheiros e Marsilac; 1.518 estratos; a soma bate **exatamente** com o distrito (11.424 e 152.665) |
| Rede caminhável (C21/C29) | 267.066 nós, 283.377 segmentos, 296 componentes; o maior tem 62,7 % dos nós |
| Pontos de referência | 1.261 pontos na caixa do estudo (de 22.591 em SP); todos encaixam na rede |
| ETL | 6 execuções `CURATED`, nenhuma em quarentena |

**Conferências e decisões de qualidade**
- A soma das faixas etárias é de 0,01 % a 1,2 % menor que o total em quase todos os distritos. A diferença (moradores sem faixa classificada) entra como categoria explícita e derivada, nunca somada às demais; diferença negativa ou acima de 2 % interrompe a carga.
- 25 setores não têm linha de demografia no IBGE e não têm moradores: a soma por distrito continua exata.
- Vias exclusivas de ônibus (`busway`) e equipamentos (`bus_stop`, `rest_area`, `escape`…) foram excluídos da rede de pedestres; ruas de sentido único para veículos continuam bidirecionais para pedestres.
- Quase toda a população alocada está no maior componente da rede. Zonas cujo centróide fica a mais de 150 m de qualquer via ficam **não alocáveis** e permanecem no denominador: 1.807 moradores em Parelheiros (1,2 %) e 1.532 em Marsilac (13,4 %, área rural e extensa).

## 3. Resultados (limiar de 500 m; dados reais, sem horários)

| Grupo | Moradores | A1C — a pé pela rede, ≤ 500 m | Linha reta, ≤ 500 m | **L1R — linha reta, ≤ 300 m** | L1 publicado pela SPTrans (nov/2024) | Cobertura avaliada |
|---|---|---|---|---|---|---|
| Parelheiros | 152.665 | 73,65 % | 90,72 % | 73,71 % | 79 % | 98,8 % |
| Marsilac | 11.424 | 42,74 % | 63,58 % | 41,12 % | 31 % | 86,6 % |
| Total do recorte | 164.089 | 71,50 % | 88,83 % | 71,45 % | — | 98,0 % |

**Sensibilidade do A1C ao limiar a pé** (Marsilac / Parelheiros / total): 300 m → 15,4 / 46,0 / 43,9 %; 400 m → 28,0 / 61,7 / 59,3 %; 500 m → 42,7 / 73,7 / 71,5 %; 600 m → 51,5 / 81,4 / 79,4 %.

### Como ler
1. **O caminho a pé reduz o acesso em cerca de 17 pontos percentuais** em Parelheiros (90,7 % em linha reta contra 73,7 % pela rede) e 21 em Marsilac (63,6 % contra 42,7 %). Medir só em linha reta superestima o acesso. É o achado central, agora com dados reais.
2. **Parelheiros e Marsilac continuam em extremos opostos**, como na série publicada: a ordem e o contraste se reproduzem.
3. **Comparação com o L1 da SPTrans.** Em Parelheiros a reprodução fica 5,3 p.p. abaixo do publicado (73,7 % × 79 %); em Marsilac, 10,1 p.p. acima (41,1 % × 31 %). Não se espera igualdade: o IPTC usa a grade estatística de 200 m ponderada por população e a rede de nov/2024, e esta reprodução usa o centróide do setor censitário (IBGE 2022) e o cadastro atual de pontos. Em Marsilac, setores rurais enormes tornam o centróide pouco representativo. A comparação valida a ordem de grandeza e o método, não é calibração.
4. Os valores **não são** A1 nem 11.2.1; um ponto cadastrado pode ter pouquíssimas partidas.

## 3b. Município inteiro: reprodução do L1 em linha reta (sem OSM, sem login)

Como o L1 é em linha reta, ele só precisa dos centróides dos setores e do cadastro de pontos. Foram usados **todos** os setores de São Paulo (26.889 com moradores; 412 sem; total 11.441.079, igual à soma dos distritos) e os **22.591 pontos** do GeoSampa.

| Medida (300 m, linha reta) | Reprodução SIGTP (Censo 2022 + pontos atuais) | Publicado pela SPTrans |
|---|---|---|
| **Município inteiro** | **95,8 %** | 95,7 % (nov/2023) · 95,2 % (nov/2024) · 95,9 % (nov/2025) |
| Parelheiros | 73,7 % | 78 % · 79 % |
| Marsilac | 41,1 % | 31 % · 31 % |

- Nos 96 distritos, **os dois menores valores são Marsilac (41,1 %) e Parelheiros (73,7 %)**, depois Vila Andrade (86,0 %), Jardim Paulista (86,7 %) e Jardim Helena (87,6 %). Só 2 distritos ficam abaixo de 80 % e 27 abaixo de 95 %.
- O total municipal cai entre os valores publicados nos três anos (95,2 a 95,9 %), em linha com uma reprodução independente que usa outra base de população e outro cadastro. **Isto valida o método e a ordem de grandeza; não é a série da SPTrans, não é A1 nem 11.2.1.**
- Sem rede de ruas, não há comparação a pé para a cidade inteira: isso exige o OSM do município e o banco espacial (F8).

Reproduzir: `python scripts/prepare_municipio_sp.py --dir "<pasta>"`, depois `sigtp_cli.py load-zones/load-population/load-stops` (fonte `SRC_GEOSAMPA_PONTOS_SP`) e `sigtp_cli.py access-cadastral --territory SP --zone-version censo2022-setor-mun --stops-source SRC_GEOSAMPA_PONTOS_SP` (sem `--network-id`).

## 4. Limites conhecidos desta rodada

- **Sem horários**: o GTFS da SPTrans não foi carregado (seção 5). O cadastro do GeoSampa foi gerado a partir do GTFS, mas só traz a localização dos pontos.
- **Rede do OSM sem camada de barreiras** (rios, ferrovias, muros): só aparecem como falta de conexão. Calçadas só quando mapeadas. 296 componentes indicam trechos desconectados que merecem revisão.
- **População no centróide do setor**, sem desagregação intrasetor; **sem estratos de deficiência** (não disponíveis nos agregados usados).
- **Cadastro atual × Censo de 2022 × série de nov/2023–2024**: três datas diferentes.
- Parâmetros do protótipo não calibrados: encaixe de 150 m, cobertura mínima de 80 %.
- Apenas dois distritos foram processados. A cidade inteira exige banco espacial e carga bem maior (ADR-003).

## 5. O que depende de você (e por quê)

| Item | Situação | Passo |
|---|---|---|
| **GTFS oficial da SPTrans** | Exige **login de desenvolvedor** no portal da SPTrans e aceite dos termos: ação em nome do titular da conta, que não foi feita. Não foi usado espelho de terceiros. | 1) Cadastro em `sptrans.com.br/desenvolvedores` → 2) baixar o GTFS → 3) `python scripts/sigtp_cli.py etl-gtfs <zip> --source "SPTrans GTFS <data>" --license internal_only` → 4) `python scripts/materialize.py <feed_id> --from AAAA-MM-DD --to AAAA-MM-DD` → 5) `sigtp_cli.py access --feed <feed_id> ...` para o **A1 real** |
| **API Olho Vivo** | Exige token do mesmo cadastro | definir `SPTRANS_OLHOVIVO_TOKEN` e rodar `sigtp_cli.py olhovivo-collect` |
| **Termos do GeoSampa** | Conferir a licença da camada antes de redistribuir | — |
| **Reconferir a série IPTC distrital** | Valores de Parelheiros e Marsilac vêm da pesquisa de 18/11/2026 e do documento acadêmico | abrir os relatórios SPTrans 2023/2024 |

## 6. Reproduzir

```bash
python -m pip install pyshp                                  # leitor de shapefile (puro Python)
python scripts/prepare_ibge_sp.py  --out "<pasta>"           # baixa do IBGE, confere somas, gera GeoJSON/CSV de distritos
# baixar manualmente (ou com os scripts de exemplo do documento): setores IBGE, ponto_onibus GeoSampa, vias OSM (Overpass)
python scripts/prepare_focal_sp.py --dir "<pasta>"           # setores, rede de pedestres e pontos do recorte focal
python scripts/run_real_pipeline.py --dir "<pasta>" --db "<pasta>/sigtp_real.sqlite3" --fresh
```

A execução completa a partir do zero reproduziu os mesmos números (conferido em 15/12/2026). O relatório gerado está em [docs/resultados/acesso_real_parelheiros_marsilac.md](resultados/acesso_real_parelheiros_marsilac.md).

**Atribuições obrigatórias:** Dados do IBGE — Censo Demográfico 2022. Pontos de ônibus: Prefeitura de São Paulo, GeoSampa. © OpenStreetMap contributors (ODbL).
