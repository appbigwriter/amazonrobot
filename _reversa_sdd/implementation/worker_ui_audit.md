# Worker UI · auditoria final

**Data:** 8 de dezembro de 2026  
**Escopo:** `app/ui/**`, `app/web/**`, `tests/ui/**` e relatórios de implementação.  
**Regra:** fixtures são demonstração local; não há credencial, chamada Amazon ou
Supabase no cliente.

## Resultado verificável

`npm run build` passou e `npm test -- --run` passou com 2 arquivos e 27 testes.
O bundle foi produzido pelo Vite. O primeiro `npm install` encontrou um erro
transitório `ENOTEMPTY` no `node_modules`; uma nova execução concluiu.

## Implementado localmente

| Área | Evidência | Limite conhecido |
|---|---|---|
| SPEC-09 | Rotas persistentes, shell, banner de demonstração, estados e foco no comparador | Autorização/deep-link ainda precisam do servidor |
| SPEC-11 | Rota `/onboarding` com progresso pendente e lacunas explícitas | Persistência e entrevista adaptativa reais |
| SPEC-12 | Dashboard com cartões, filas distintas, fonte/definição, timestamp de snapshot e estados stale/partial/forbidden visíveis sem apagar dados anteriores | Snapshot real e smoke de atualização |
| SPEC-13 | Diagnóstico conectado com retry idempotente, estados waiting-data/error, caso/evidências persistidos, timeline auditada e tarefas/propostas retornadas, além de detalhe versionado e transições permitidas | Reabertura completa, filtro/paginação server-side por caso e smoke browser |
| SPEC-14 | Tabela contextual, ASIN/SKU, dossiê persistido por produto, versão, atributos/observações e evidências | Histórico, plano e vínculos de módulos do domínio |
| SPEC-15 | Rota de listings, rascunho revisável e requisitos de categoria com reset contextual, evidência e estados forbidden/indisponível | Submissão/publicação de versão e smoke browser |
| SPEC-16/17/18 | Rotas com painéis de readiness Ads/Personalização, requisitos, oferta/finanças, estados de aptidão, elegibilidade, custos e cobertura | Evidências, limites e decisões reais; sem smoke browser |
| SPEC-19/20/21/22/24 | Rotas governança/configuração/relatório/notificação com estados de acesso; fila, comparador antes/depois com base factual, aprovação server-authoritative, histórico/filtro/exportação de execução assistida, revogação, revalidação de despacho, barreira de pausa versionada, histórico de relatórios, timeline de auditoria e centro de notificações persistidas com leitura/preferências versionadas | Agrupamento avançado, tracking de entrega/acesso, canais externos, mutação adicional, rejeição/ajustes e smoke browser |
| SPEC-23 | Conversa contextual e chave de idempotência local | Persistência de caso/tarefa no domínio |
| SPEC-39 | Seletor de conta/marketplace, troca pendente, recusa e requestId | Revogação/runtime real |
| SPEC-40 | Zero ≠ ausente, origem, período, definição e stale | Adaptador SPEC-05 |
| SPEC-41 | Filtro, ordenação, paginação, seleção explícita, IDs estáveis, anúncio de seleção/ordenação e abertura por teclado | Cursor/consulta concorrente de API e smoke browser |
| SPEC-42 | Origem/revisão, indisponível com última observação, proibido, quarentena, trecho focável e solicitação de download; exportação de execuções com checksum/expiração e escopo server-authoritative | Download nativo e acessibilidade browser |
| SPEC-43 | Comparador modal, hash/revisão, retorno de foco, ação bloqueada por competência e estado desconhecido após falha retryable | Reconciliação server-side e decisão persistida |

## Testes de contrato local

- Ausência de métrica não é zero.
- Filtro invalida página e seleção.
- Resposta antiga de troca é descartada.
- ID duplicado é identificado.
- Comparação incompatível é recusada.
- Intenção repetida usa chave idempotente.
- Workflow não conclui sem evidência.

## Pendências objetivas para aceite de integração

1. Contratos reais de identidade, contexto, métricas, evidências, autorizações,
   casos, tarefas e decisões.
2. Adaptadores de servidor que revalidem operação, papel, versão e política.
3. Testes de browser/leitor de tela e concorrência com API real.
4. Persistência de rascunho, notificações, histórico e ações em voo.
5. Conectores Amazon/Supabase somente após schema/autorização aprovados.

As stories não listadas como comportamento local acima permanecem planejadas;
este incremento não declara integração real nem sucesso comercial.
