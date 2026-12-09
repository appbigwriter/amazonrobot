# ADR-001 — Stack inicial da interface

**Status:** aceito para o scaffold R0 · 8 de dezembro de 2026

## Decisão

Usar React 19, TypeScript estrito e Vite em `app/web`, com componentes de domínio
reutilizáveis em `app/ui`. O estado de contexto e as transições ficam em funções
puras; a integração real permanece atrás de contratos e fixtures explicitamente
marcadas como demonstração local.

## Motivos e limites

- Vite fornece build/teste rápido sem criar um backend fictício.
- TypeScript modela contexto, proveniência, revisão e estados da UI.
- Componentes sem dependência de uma biblioteca visual reduzem acoplamento no R0.
- Nenhuma credencial, chamada Amazon ou mutação externa é criada neste scaffold.

## Consequências

O adaptador de servidor deverá implementar os mesmos contratos antes do aceite de
integração. A UI nunca considera um clique como autorização: comandos exibem
processamento e aguardam retorno do domínio.
