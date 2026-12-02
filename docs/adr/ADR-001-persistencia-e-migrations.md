# ADR-001 — Persistência SQLite com migrations versionadas e aditivas

- Status: aceito (v0.2.1, 02/12/2026)
- Contexto: P02–P05, C05–C11, C25–C27; plano da fase final, Entrega 0 item 3

## Contexto

Até a v0.2.0, o schema era aplicado com `CREATE TABLE IF NOT EXISTS` a cada inicialização. Não havia como saber a versão de um banco, nem como alterar tabelas existentes com segurança. A Entrega 1 precisa acrescentar colunas a tabelas v0.1 e criar o domínio C05–C34 sem perder bancos já em uso. O plano proíbe substituir o schema de uma vez e exige backup verificável ou rollback.

## Decisão

1. **SQLite continua** como armazenamento do protótipo. PostgreSQL/PostGIS entra na v0.4, opt-in, quando houver operações espaciais (rede caminhável) que justifiquem.
2. **Migrations numeradas** em `backend/sigtp/migrations/NNNN_nome.sql`, aplicadas em ordem por `sigtp.migrate.migrate()` e registradas em `schema_migrations`.
3. `0001_baseline_v01.sql` é o schema herdado, sem alteração. Um banco que tem `feeds` e não tem `schema_migrations` é reconhecido como baseline já aplicada, e o script não é reexecutado.
4. **Migrations aditivas**: só `ALTER TABLE ... ADD COLUMN` (anuláveis) e tabelas novas. Nenhuma coluna ou tabela v0.1 é removida. As rotas `/api/demo/*`, `/api/observed` e `/api/network/*` continuam funcionando.
5. **Backup antes de migrar** banco existente: API de backup do SQLite, `PRAGMA integrity_check = ok` e contagem igual por tabela. O arquivo vai para `runtime/backups/<db>.<timestamp>.pre-<versão>.sqlite3`.
6. **Uma transação por migration**. Em caso de erro, `ROLLBACK`, e a versão não é registrada.
7. **Integridade no banco**, não só na aplicação: `CHECK` para estados, unidades e métodos; `UNIQUE` parcial para “uma execução vigente por viagem”; gatilhos para C26/C27 apontarem para ocorrência do itinerário correto.
8. **Escrita operacional fora da API HTTP** até existir RBAC (v0.5). Importação, materialização e ingestão de execuções ficam em CLI local. A API expõe leitura e a materialização idempotente.

## Consequências

- (+) Banco v0.1/v0.2.0 migra no lugar, com backup verificado. Comprovado no `runtime/sigtp.sqlite3` real (ver `docs/AUDITORIA_V02.md`, seção 4).
- (+) Rollback simples: restaurar o arquivo de backup.
- (−) Colunas novas em tabelas antigas não podem ter `NOT NULL` sem default. A obrigatoriedade é garantida pelo importador e pelas tabelas novas.
- (−) Migrations “para baixo” não existem. O rollback é por backup, o que é aceitável para SQLite local. Em PostGIS (v0.4) será avaliado par up/down.

## Alternativas descartadas

- Alembic/SQLAlchemy: dependência e camada de ORM sem necessidade para um schema SQL pequeno e estável.
- Recriar o banco a cada versão: perde dados importados e não atende “preservar a v0.1”.
