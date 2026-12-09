# Worker UI · S01

**Status:** concluído no escopo UI de base; integração de identidade permanece pendente.

## Stories/UI cobertas

- Shell persistente com navegação contextual e sessão demo explícita.
- Contexto, conta, marketplace, moeda e fuso visíveis no cabeçalho.
- Ações sensíveis usam `PermissionAction` e permanecem desabilitadas quando a
  competência local não é suficiente; a validação real continua no servidor.
- Padrão de seleção não confirma alteração antes do retorno de `onChange`.

## Evidência

- `app/web/src/main.tsx` renderiza a rota `/visao-geral` e páginas navegáveis sem
  backend.
- `app/ui/domain.ts` modela `OperationContext`, permissões e estados de dados.
- `tests/ui/domain.test.ts`: 2 testes passando (ausência ≠ zero; mudança de filtro
  invalida página/seleção).
- `npm run build`: sucesso; bundle Vite gerado em `app/web/dist`.
- `npm test -- --run`: 1 arquivo / 2 testes passando.

## Pendências

Sessão real, isolamento por operação e eventos de acesso exigem contrato do servidor;
nenhum aceite de integração é alegado por esta entrega.
