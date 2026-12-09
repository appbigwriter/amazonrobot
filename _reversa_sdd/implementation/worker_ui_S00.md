# Worker UI · S00

**Status:** concluído para o escopo de interface R0 (8 de dezembro de 2026).

## Entrega

- ADR de stack em `app/ui/ADR-001-stack.md`.
- Scaffold React + TypeScript estrito + Vite em `app/web`.
- Nenhuma chamada Amazon/Supabase, credencial ou dado de produção incluído.

## Evidência

`npm install --no-audit --no-fund` (em `app/web`) concluído. O primeiro install encontrou
`ENOTEMPTY` transitório em `node_modules`; a segunda execução concluiu. Build e testes
foram executados no fechamento de S01/S02.

## Pendências

Adaptador de servidor e contratos reais permanecem bloqueados até a definição do schema
e autorização. Fixtures exibem o rótulo “Demonstração local”.
