# Worker agents — S13

Escopo: handoff de decisões para o Orquestrador. `Proposal.authorization_required=True` por padrão e `ToolGateway` requer autorização determinística para modo action. Nenhum estado `sent` é fabricado pelos especialistas. Evidência: `test_gateway_isolates_account_and_requires_action_authorization`.

