# Worker UI — resiliência do dashboard

## Escopo

Melhoria de leitura parcial para SPEC-12: dashboard e status de integrações são consultas independentes e não devem apagar dados já exibidos quando uma delas falha.

## Implementado

- `loadData` usa `Promise.allSettled` para separar falha do dashboard de falha de integrações.
- Dashboard bem-sucedido com status de conexão indisponível fica `partial`, preservando cartões/filas.
- Falha do dashboard com dados anteriores fica `stale`; sem dados anteriores permanece `error`/`forbidden` conforme resposta.
- Erro de integrações informa que dados principais foram consultados, sem sinalizar saúde falsa.
- Painel exibe `partial`, `stale` e `forbidden` mesmo quando há cartões anteriores, incluindo o timestamp do snapshot retornado pelo servidor.
- Composição de rotas limpa produto/proposta/comparador pelo escopo contextual completo, impedindo que seleções e ações de uma conta atravessem a troca de marketplace.
- `loadData` possui guarda global de request: respostas tardias de dashboard/integrações são descartadas após troca de contexto, logout, revogação ou entrada/saída da demonstração.
- A troca de contexto limpa o snapshot e o status de integrações somente após a pré-validação do próximo escopo; assim, falha posterior não rotula dados da conta anterior como `stale`.
- Avisos `partial` e `stale` do dashboard agora oferecem recuperação explícita (`Atualizar`); estados `forbidden` continuam sem prometer retry que não muda autorização.
- O cabeçalho também diferencia consulta em andamento, dados parciais, último snapshot, acesso negado e erro; não chama um snapshot desatualizado de “dados atualizados”.
- Filas exibidas durante a demonstração recebem `Exemplo local`; o rótulo `Persistido` fica reservado às respostas server-authoritative.
- Estados vazios no modo demonstração informam ausência de exemplos persistidos, sem solicitar conexão ou sugerir que a sessão local esteja desconectada.
- Quando o dashboard fica `partial` por falha da consulta de integrações, o card preserva a última resposta conhecida, mas a identifica como `Última observação`; o estado retornado atual não é simulado.
- No modo demonstração, o card de conexões informa que integrações não são consultadas, em vez de solicitar uma chave de acesso.
- Métricas sem identificador retornado usam chave determinística por rótulo/período; o cliente não cria IDs aleatórios a cada refresh nem altera o valor server-authoritative.
- O aviso de estado do dashboard recebe foco quando `partial`, `stale` ou `forbidden` surge após consulta; o foco opcional não altera outros usos de `StateView`.
- Estados de sincronização Amazon fora do vocabulário conhecido são apresentados como `Estado não reconhecido`, sem expor código cru como status compreendido.
- Chips de métricas traduzem estados conhecidos (`Parcial`, `Sem permissão`, `Falha ao consultar` etc.); valores inesperados ficam em `Estado não reconhecido`.
- Resposta 403 do dashboard limpa snapshot e status de integrações antes de marcar `forbidden`; dados de um escopo não autorizado não permanecem visíveis como fallback.
- Quando dashboard e integrações falham juntos por 403, o aviso mantém a negativa de autorização e não afirma que os dados principais foram consultados.
- Métricas em carregamento usam o estilo visual pendente existente; nenhum estado fica sem classe por causa de `status-loading` inexistente.
- Evidências também contam como conteúdo retornado/existente ao classificar snapshots; respostas sem métricas, mas com fontes persistidas, não são marcadas como vazias por engano.
- Filas do dashboard agora têm destinos internos acessíveis: casos e tarefas abrem Equipe, propostas abrem Aprovações; query strings preservam a seleção profunda quando o item foi retornado pelo servidor.
- Estados conhecidos de casos e tarefas são traduzidos (inclusive `Em verificação`); resultados/efeitos adicionais continuam ausentes quando não retornados pelo contrato.
- Estados de propostas também usam rótulos editoriais (`Ajustes solicitados`, `Aprovada`, etc.), com fallback do helper de domínio para valores não reconhecidos.
- Tarefas explicitam quando `nextAction` não é retornada pelo contrato e mostram o critério disponível; nenhuma próxima ação é inferida no cliente.
- Badge de proposta usa a classe semântica do domínio (`aprovada`, `rejeitada`, `ajustes` etc.), em vez de apresentar toda revisão como pendente.
- Badges de caso e tarefa também refletem estados concluído, bloqueado, falha e aguardando informação, mantendo a distinção visual entre trabalho pendente e encerrado.
- O rodapé do shell diferencia sessão conectada em consulta, parcial, stale, erro e acesso negado; não chama a sessão de “dados atualizados” sem consulta bem-sucedida.
- Helpers de dashboard classificam sessão conectada sem retorno como “nenhum dado retornado” e marcam conexões como última observação somente quando a própria consulta de integrações falha.
- Ações das filas agora carregam seleção profunda (`case_id`, `task_id`, `proposal_id` e revisão) na URL; a rota preserva query strings, o caso inicia no item solicitado, a tarefa recebe foco no cartão correspondente e a aprovação abre a revisão server-authoritative correspondente quando retornada.
- Ações repetidas das filas têm `aria-label` contextual com título/identificador e revisão, tornando os links profundos distinguíveis para teclado e leitor de tela.
- Timestamps do snapshot e da última importação passam por formatação segura; valores inválidos são sinalizados como horário não reconhecido e nunca viram “Invalid Date”.
- Cartões de métricas reutilizam a mesma formatação segura para o horário de atualização exibido na definição/origem.
- O contêiner da visão operacional anuncia `aria-busy=true` durante consultas, mantendo o texto de atualização e a recuperação existentes.
- O botão de atualização fica indisponível durante `loading`, evitando requisições concorrentes; continua disponível para recuperação após `partial`, `stale` ou erro quando há conexão.
- Filas vazias agora distinguem demonstração, desconexão, falta de permissão e consulta `stale`; o cliente não afirma “nenhum item persistido” quando não pôde confirmar a resposta.
- Quando dashboard e integrações falham juntos, o painel de conexões preserva o estado `stale` mesmo sem resposta de integrações, em vez de voltar a “Não consultadas”.
- Falha isolada do dashboard não rebaixa uma resposta de integrações concluída: o card mostra “Estado retornado” quando sua consulta atual teve sucesso.
- Filas com itens antigos recebem “Última observação” quando o dashboard está `stale`; o selo “Persistido” fica reservado à consulta confirmada.
- A classe visual do selo acompanha o texto: filas stale usam `status-stale`, não o estilo de consulta pronta.
- Métricas preservadas em snapshot `stale` exibem “Última observação” e aviso de confirmação no próprio cartão, sem alterar o valor retornado.
- O rótulo global stale só substitui métricas originalmente `ready`; estados individuais `error`, `forbidden` e `partial` continuam visíveis.
- Durante `loading`, cartões existentes exibem “Atualizando…” e declaram que o valor anterior está sendo mantido até a resposta, em vez de parecerem frescos.
- Sem métricas anteriores, o bloco principal usa estado `loading` durante a primeira consulta; não mostra vazio antes de o servidor responder.
- Filas que preservam itens durante `loading` também usam “Última observação” até a nova resposta confirmar o snapshot.
- Filas vazias propagam `loading`, `error`, `partial`, `stale` e `forbidden` ao `StateView`, exibindo retry quando aplicável em vez de mascarar falha como vazio.
- Mensagem complementar de métricas diferencia consulta falha, falta de permissão, carregamento, demonstração e ausência real de indicadores.
- Bloco sem métricas preserva estados `partial`/`stale` no `StateView`, com retry e cópia de confirmação pendente, em vez de colapsar para vazio.
- Durante um refresh, o status de integrações anterior é identificado como “Última observação” até a nova resposta chegar; o snapshot não é apagado nem tratado como fresco.
- Em uma primeira falha sem snapshot de integrações, o selo é “Não confirmadas”, não “Última observação”; o cliente não sugere histórico que não recebeu.
- O aviso textual do cabeçalho da visão operacional é uma região `status` polida e atômica, anunciando mudanças de consulta/frescor sem duplicar o aviso de erro ou parcial.
- Resposta principal vazia com integração complementar falhando agora é `partial`, não `stale`: a consulta principal respondeu e não há snapshot antigo inventado.
- Retry concluído com dashboard e integrações bem-sucedidos substitui o aviso anterior de erro/parcial por confirmação factual da consulta; falhas parciais continuam preservadas.
- Sem resposta de integrações durante a primeira consulta, o painel usa estado `loading` e “Consultando…”; uma observação antiga continua identificada separadamente.
- Durante uma atualização com snapshot de integrações anterior, o card agora sinaliza “Atualizando…” e anuncia que os detalhes são a última observação; só volta a “Estado retornado” após nova resposta confirmada.
- O card de conexões reutiliza os rótulos de sincronização compartilhados e mantém o código de erro sanitizado visível mesmo quando existe uma importação anterior; falha não é ocultada por timestamp antigo.
- Sincronização Amazon parcial ou falha oferece navegação para Produtos (“Continuar importação”/“Revisar importação”); o dashboard não executa mutação nem presume completude.
- Falha 403 da consulta de integrações agora aparece como “Acesso negado”/estado `forbidden`, separada de `stale`; um snapshot anterior não é tratado como autorizado para nova decisão.
- O cartão Amazon explicita cobertura parcial, checkpoint pendente e falha de sincronização; o operador não precisa inferir completude apenas do selo de status.
- A mensagem dinâmica de cobertura parcial usa região `status` ao vivo, mantendo a atualização acessível sem depender de cor ou mudança visual isolada.
- Filas vazias em estado `partial` agora informam que a ausência não foi confirmada, em vez de afirmar que não há itens persistidos.
- Primeira falha de integrações sem snapshot usa estado vazio sem semântica stale; “Não confirmadas” não implica que uma observação antiga exista.
- Falha stale da integração oferece retry localizado no próprio card; 403 permanece sem retry automático e explica a autorização negada.
- Cartões de métricas associam notas de atualização, frescor e cobertura via `aria-describedby`, mantendo ressalvas disponíveis para leitor de tela junto do valor.
- Retries do dashboard recebem rótulos contextuais (“Atualizar visão geral”, “Atualizar indicadores” e o nome da fila), evitando controles indistinguíveis para teclado e leitor de tela.
- Mudanças de filas para `partial`, `stale` ou `forbidden` agora movem o foco para o estado contextual, preservando leitura e recuperação por teclado.
- Quando um snapshot de integrações fica stale ou é negado pelo servidor, o aviso recebe foco após a resposta; a atualização não depende apenas de região viva.
- O foco do aviso não é roubado durante `loading`; ele é aplicado somente após a resposta stale/403, preservando a leitura do resultado final da consulta.
- Um 403 de integrações sem snapshot também move foco para o estado `forbidden`; vazio e loading continuam sem foco intrusivo.
- Rótulo “Última observação” em métricas só é aplicado a valores originalmente `ready`; falha, falta de permissão e cobertura parcial continuam explícitas durante stale global.
- Filas de casos mostram verificação confirmada, pendente ou resultado não confirmado a partir do contrato retornado; status “concluído” não é tratado como sucesso sem `verified`.
- Quando o servidor retorna `report` em um caso autorizado, a fila mostra o resultado observado; sem esse campo, nenhum efeito comercial é inventado.
- A visão geral agora repete explicitamente conta, marketplace, moeda e fuso no corpo do dashboard, distinguindo contexto autorizado de demonstração local.

## Evidências

```text
npm test -- --run
Test Files  2 passed (2)
Tests       73 passed (73)

npm run build
tsc -b && vite build
✓ built
```

## Limites

O smoke browser e teste contra API live permanecem pendentes; o comportamento é implementado no compositor de estado do frontend e as autoridades continuam no servidor.
