# ADR-001 — Runtime mínimo de domínio

**Status:** aceito para R0/R1 · 8 de dezembro de 2026

## Decisão

O runtime de domínio desta frente usa Python 3.11+ sem dependências externas,
em `src/team_amazon`, exercitado por `unittest`. O contrato compartilhado dos
agentes/UI continua em `app/contracts`; a ponte é intencionalmente por dados
serializáveis e será integrada no adaptador de servidor quando houver backend.

## Limites

`MockConnector` e o modo `assisted` não representam acesso Amazon real. Nenhuma
credencial, escrita externa ou conversão de moeda implícita é realizada. Uma
capacidade só pode ser marcada conectada após evidência independente de acesso.

## Consequências

O runtime pode ser testado offline e mantém autorização, proveniência,
idempotência e conflitos sem acoplar a UI. O backend futuro deve validar os
mesmos contextos no servidor e adaptar `app/contracts` sem duplicar decisões.
