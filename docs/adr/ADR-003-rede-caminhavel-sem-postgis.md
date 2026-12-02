# ADR-003 — Rede caminhável e acesso em Python sobre SQLite; PostGIS adiado

- Status: aceito (v0.4.0, 02/12/2026)
- Contexto: plano v0.4 (PostGIS opt-in, rede caminhável, A1 ≤ 500 m pela rede); C17, C21, C28, C29

## Contexto

O plano previa PostgreSQL/PostGIS por migrations e Docker Compose opt-in. Na data desta versão:

- não há dado real de rede (OSM/GeoSampa), população (IBGE) ou GTFS oficial carregado;
- o Docker Desktop do ambiente de desenvolvimento estava desligado, e um schema PostGIS não poderia ser executado nem testado;
- o volume das demonstrações é de centenas de nós e zonas.

## Decisão

1. A rede caminhável (C21/C29) e a medição de acesso (C17) são implementadas em **Python puro sobre SQLite**: carga de GeoJSON, união de vértices por coordenada, componentes conexos por *union-find*, barreiras excluídas do roteamento, *snapping* ao nó mais próximo com tolerância e **Dijkstra multiorigem com corte no limiar**.
2. Comprimentos em metros por distância esférica (Haversine, R = 6.371.000 m) ao longo de cada segmento.
3. **Não foi entregue código PostGIS não testado.** A migração para PostGIS fica condicionada a: (a) carga de uma rede real com ordem de 10⁵ a 10⁶ segmentos, (b) medição de tempo e memória do caminho atual nessa carga, (c) Docker disponível para testes automatizados nos dois backends.
4. O contrato de dados (tabelas `walk_networks`, `walk_nodes`, `walk_segments`, `access_measurements`) foi desenhado para ser portável: geometria derivável de nós, comprimentos explícitos, nada dependente de funções espaciais do SQLite.

## Consequências

- (+) A1/A2/A3 reprodutíveis e testados hoje, com oráculo calculado à mão (zona Z0602 a 414,1 m; zona Z0504 alcançável em linha reta e bloqueada pelo rio).
- (+) Nenhuma promessa de infraestrutura que não foi executada.
- (−) O *snapping* por varredura é O(n) por ponto: adequado para a demo, insuficiente para a cidade inteira sem índice espacial (R-tree ou PostGIS/GiST).
- (−) Sem projeção métrica local (UTM 23S); o erro esférico é pequeno em escala urbana, mas deve ser comparado com SIRGAS 2000 / UTM na carga real.

## Critério de revisão

Revisar esta decisão quando a primeira rede real for carregada (tarefa 4.2 do plano) ou se uma consulta de A1 passar de 30 s.
