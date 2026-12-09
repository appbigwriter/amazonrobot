# Team Amazon — PRD, specs e planejamento

**Versão:** 1.0 · **Data:** 8 de dezembro de 2026 · **Status:** PLANEJADO

Pacote derivado do [Projeto Conceitual](../_reversa_docs/TEAM_AMAZON_PROJETO_CONCEITUAL.md). Contém 48 specs independentes, 192 stories e 23 sprints de referência S00–S22, distribuídas em 18 etapas funcionais F00–F17. Nenhuma funcionalidade foi implementada nesta entrega.

## Comece por aqui

1. [PRD detalhado](prd.md): objetivos, escopo, requisitos, releases e aceite.
2. [Índice de specs](sdd/README.md): componentes, páginas, elementos e agentes.
3. [Plano de sprints](planning/SPRINTS.md): sequência, carga e gates.
4. [Backlog de stories](planning/BACKLOG.md): todas as stories e sua origem.
5. [Rastreabilidade](planning/RASTREABILIDADE.md): cobertura do conceito e do PRD.
6. [Decisões e premissas](planning/DECISOES_E_PREMISSAS.md): questões a resolver antes das capacidades dependentes.
7. [Validação e aceite](planning/VALIDACAO.md): cenários transversais.
8. [Revisão documental](planning/REVISAO_DOCUMENTAL.md): conferências deste pacote.

9. [Inventário de páginas e elementos](planning/ELEMENTOS_E_PAGINAS.md): rotas, componentes reutilizáveis e elementos internos.

## Material de contexto

- [Brief](newproject-brief.md)
- [Síntese de ideação](ideation.md)
- [Personas funcionais](personas.md)

## Como usar

Escolher o release, resolver decisões bloqueadoras, refinar stories conforme a capacidade e iniciar desenvolvimento somente com critérios de Ready. Consultar a spec dona para cenários, campos, contratos e evidências exigidas.

As sprints usam capacidade hipotética de até 40 pontos, com estimativas relativas e sem datas. Isso não é velocidade medida nem compromisso de entrega. Contratos externos permanecem sujeitos a validação. Funcionalidades assistidas devem ser identificadas como tais.

## Estrutura

- `prd.md`: requisitos de produto.
- `sdd/`: specs independentes e índice.
- `planning/`: sprints, backlog, decisões, rastreabilidade e validação.
- `planning/backlog.json`: mesmas stories em formato estruturado.
- `tools/consolidar.py`: utilitário documental para regenerar índices e verificar referências; não é código da aplicação.
