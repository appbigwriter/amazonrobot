# Worker agents — S02 (especialistas assistidos e contexto)

## Stories e arquivos

- Registro/isolamento de agentes: `app/agents/specialists.py`, com modo `assisted`/fixtures explícito e `ContextScope` obrigatório.
- Agentes iniciais: `AccountHealthAgent`, `CatalogAgent`, `MarketAgent`, `ContentAgent`, `CustomAgent`, `LogisticsAgent`, `FinanceAgent`, `AdsAgent`, `IntelligenceAgent`, `ExperimentsAgent`, `RulesAgent` e `ProgramsAgent`.
- API pública em `app/agents/__init__.py`; contratos em `app/contracts`.

## Evidências

`tests/agents/test_specialists.py` demonstra que ausência de avisos não vira selo de saúde, catálogo produz proposta revisável sem mutação, custos ausentes permanecem pendentes e estoque zerado gera contenção. `python -m pytest -q`: 16 testes aprovados.

## Revisão de autorização, evidência, dados e idempotência

Todos os especialistas retornam achados/propostas, nunca chamam Amazon nem enviam mensagens. Propostas exigem autorização e verificação; referências de evidência são preservadas. Ausência, indisponibilidade e resultado inconclusivo permanecem explícitos. O orquestrador (SPEC-25) deduplica `command_id`/fingerprint; runtime fixa a versão por execução.

## Limitações

Não há cobertura de categoria/marketplace real, conectores ou cálculo estatístico; `mode=assisted` é a única integração implementada e todos os valores externos devem vir de importação/fixture. A integração posterior deve reexecutar com adaptadores validados.

