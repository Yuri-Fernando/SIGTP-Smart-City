# 06 — Segurança, privacidade e conformidade

## Ameaças prioritárias

1. **Falso uso oficial:** interface deve deixar explícito que não representa SPTrans ou Prefeitura. Demonstração inventada precisa ter marcação persistente.
2. **Reidentificação:** combinar endereços, horário e linha pode revelar rotinas individuais; não é requisito para calcular acessibilidade agregada.
3. **Segredos:** nunca incluir chaves Olho Vivo, cookies de autenticação, acessos de banco ou credenciais em commit, logs ou arquivo de amostra.
4. **Dados externos não confiáveis:** GTFS é conteúdo de terceiros; validar tamanho, chaves, geometrias, calendários e licença. O importador usa `zipfile` sem `extractall`.
5. **Injeção/alteração:** consultas SQL parametrizadas; o código consulta dados, não oferece escrita pública.
6. **Falsa responsabilização administrativa:** priorização por algoritmo exige revisão humana, justificativa e contestação quando houver impacto sobre a população.
7. **Disponibilidade:** o mapa esquemático usa Leaflet local. Em rede isolada, dashboard, API e contrato JSON funcionam localmente. A interface Swagger em `/docs` depende dos assets externos configurados pelo FastAPI.

## Política inicial de dados

- Armazenar dados populacionais em agregados, com escala e vintage de referência.
- Para GPS de veículos, conservar somente o necessário para cálculo operacional, mediante autorização e política de retenção definida.
- Restringir acesso a detalhes pessoais de eventuais reclamações; oferecer canal alternativo sem internet.
- Estabelecer perfis `admin`, `gestor`, `operadora`, `analista`, `auditor`, `publico`, com autorização de fato implementada e testada antes da exposição.
- Definir finalidade, base legal, tempo de guarda, direitos e responsabilidades junto a encarregado e jurídico; documentação acadêmica não substitui avaliação legal.

## Controles de implementação que faltam

RBAC e login, TLS, rate limits, proteção CSRF para endpoints com estado, CORS restrito, headers seguros, centralização de logs, backup, gestão de credenciais, monitoramento, revisão de licença de mapas, política de incidentes, SAST/DAST, testes de carga, proteção de dados operacionais e segregação de ambientes. Por isso o Docker Compose vincula a porta a `127.0.0.1` por padrão.
