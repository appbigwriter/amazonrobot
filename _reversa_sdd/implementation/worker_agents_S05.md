# Worker agents — S05

`RulesAgent` mantém `source_ref`, `source_kind`, consulta e status de revisão; sem fonte retorna `waiting_data`. `Orchestrator.synthesize` separa fatos de hipóteses e registra autorizações pendentes. Conteúdo externo não altera allowlist. Evidência: contratos em `app/contracts` e testes de síntese.

