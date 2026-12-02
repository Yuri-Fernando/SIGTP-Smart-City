# ADR-004 — Governança: perfis, chaves de API com hash e fluxo P07–P11 com decisão humana

- Status: aceito (v0.5.0, 02/12/2026)
- Contexto: documento acadêmico v4.0, seção 4.1 (perfis), R08, R10, R16; classes C14, C15, C16, C24, C32

## Decisão

1. **Perfis** iguais aos do documento: gestor, planejamento, operadora, analista, atendimento, cidadão. A matriz de permissões fica em código (`governance.PERMISSIONS`), com o menor privilégio possível.
2. **Autenticação por chave de API** no cabeçalho `X-API-Key`, formato `sigtp_<id>_<segredo>`. Guarda-se apenas `PBKDF2-SHA256` (120.000 iterações, sal por chave); a comparação é feita em tempo constante. A chave é exibida uma única vez pelo CLI e pode ser revogada. Não há senha nem cadastro de passageiros.
3. **Escrita só autenticada.** A ingestão HTTP de execuções (antes restrita ao CLI) passou a exigir o perfil operadora. Leituras públicas são agregadas.
4. **Decisão humana obrigatória**: só o gestor decide uma ação, e a justificativa é exigida pela aplicação e por `CHECK` no banco.
5. **Separação de funções**: quem concluiu uma ação não pode verificá-la (aplicação + `CHECK`). A conclusão exige evidência C24 registrada.
6. **Ação com origem**: ocorrência C15 e/ou resultado de indicador C18 (`CHECK`), mais responsável, prazo e critério de aceite.
7. **Minimização de dados**: a descrição da ocorrência tem no máximo 500 caracteres e espaços normalizados. O resumo público (Q10) suprime contagens menores que 3.
8. **Limite de taxa** por chave nas rotas de escrita (30 requisições por minuto, janela deslizante, em memória).
9. **Trilha** em `audit_log` com o ator autenticado em cada transição.

## Consequências

- (+) O fluxo P07 → P08 → P09 → P10 é executável e testado ponta a ponta. G1 e A4 passam a ser calculáveis quando houver ações e vistorias.
- (−) O limite de taxa em memória não é compartilhado entre processos. Em implantação real, usar um proxy reverso ou um armazenamento compartilhado.
- (−) Não há TLS, rotação automática de chaves nem política de retenção automatizada; são pré-requisitos de qualquer implantação real.
- (−) A verificação de uma ação é administrativa e não prova melhoria territorial (R16): isso exige comparação com o mesmo protocolo (P10/R07).
