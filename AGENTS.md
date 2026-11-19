# AGENTS — SIGTP Smart City

Antes de editar, ler `README.md`, `docs/03_METODOS_INDICADORES.md`, `docs/09_EVOLUCAO_PRODUTO.md` e `PESQUISA_COMPLETA_E_MELHORIAS.txt`.

## Política de autonomia

- Trabalhar em mudanças pequenas, testáveis, com diff revisável.
- Não sobrescrever o relatório Word da fase 3 sem solicitação.
- Não alterar valores reais publicados sem verificar fonte oficial e registrar motivo, URL, método e data.
- Não baixar e incluir GTFS/OSM/GeoSampa/IBGE terceiros sem checar licença/redistribuição.
- Não introduzir chaves, cookies, tokens ou registros pessoais no repositório.
- Não inventar dados reais ou afirmar integração SPTrans sem evidência.
- Não afirmar indicador ONU 11.2.1 com simples proximidade geodésica.
- Não trocar SQLite por arquitetura complexa só por estética: medir demanda e demonstrar benefício.
- Não ativar pagamentos, servidor público, custos em nuvem ou automações externas sem autorização.

## Checagens obrigatórias

```bash
python -m pip install -r backend/requirements-dev.txt
python -m pytest -q
python scripts/generate_demo_data.py
python scripts/build_demo_gtfs.py
python scripts/import_gtfs.py datasets/demo/demo_gtfs_original_sintetico.zip --source "Teste sintético original" --license-status confirmed_redistributable
```

O último comando atualiza banco local em `runtime/`. Ele não substitui a fixture principal do dashboard. Após mudanças, inspecionar OpenAPI e UI em 1280 px e 375 px.

## Entrega esperada de qualquer PR

Motivação; requisito Qxx/Pxx; arquivos tocados; testes/resultado; mudança de método/dado; novos riscos; próximos itens não resolvidos. Se um teste ou pipeline não puder rodar, reportar o bloqueio explícito.

@.claude/CLAUDE.md
