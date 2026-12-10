# Briefing de delegação — stories UI e validação local

## Objetivo

Implementar, testar e documentar o lote de stories abaixo para acelerar o Team Amazon sem alterar o núcleo de integrações Amazon, as permissões de escrita, os contratos públicos ou o esquema do banco.

Este lote é deliberadamente limitado a interface, acessibilidade, estados de tela, paginação/filtros, download e evidências de navegador. A aceitação final continua sendo responsabilidade do orquestrador principal.

## Stories autorizadas

### Decisões, histórico e exportação

- **US-20-02** — Revisar antes e depois
- **US-20-04** — Acompanhar decisão e revogação
- **US-21-04** — Exportar escopo autorizado

### Contexto e concorrência

- **US-39-01** — Renderizar contexto autorizado
- **US-39-02** — Solicitar troca sem confirmação otimista
- **US-39-03** — Proteger rascunho e respostas concorrentes

### Indicadores e fontes

- **US-40-01** — Definir valor e estados tipados
- **US-40-02** — Exibir fonte e comparação compatível

### Tabelas e operação por teclado

- **US-41-01** — Definir linhas, colunas e estados
- **US-41-02** — Aplicar filtros e ordenação
- **US-41-03** — Paginar sem misturar consultas
- **US-41-04** — Selecionar alcance e operar por teclado

### Evidências e downloads

- **US-42-01** — Exibir origem e revisão exatas
- **US-42-02** — Apresentar conteúdo com segurança
- **US-42-03** — Integrar acesso e download
- **US-42-04** — Tratar fonte indisponível e acessibilidade

### Timeline e ordenação

- **US-44-01** — Renderizar eventos e ordenação estável
- **US-44-02** — Filtrar e paginar sem perder contexto

Total delegado: **18 stories**.

## Regras de segurança e escopo

1. Trabalhe em uma branch própria, com nome iniciado por `codex/delegated-ui-`.
2. Não leia, copie, altere ou exponha valores de `.env`, tokens, chaves ou credenciais.
3. Não execute chamadas de escrita para Amazon SP-API, Amazon Ads, Amazon Custom ou qualquer serviço externo.
4. Não altere migrations, tabelas, RLS, contratos públicos de API ou nomes de campos existentes.
5. Não altere a arquitetura de workers, orquestrador, conectores Amazon ou gates de autorização.
6. Reutilize componentes, hooks, tipos, estilos e padrões já existentes no projeto.
7. Se uma story parecer exigir mudança de backend ou contrato, registre a necessidade como bloqueio e não faça a mudança silenciosamente.
8. Não marque uma story como aceita apenas porque um teste unitário passou; registre claramente o que foi implementado e o que ainda depende de navegador, deploy ou validação humana.

## Processo de implementação

Para cada story:

1. Leia a spec correspondente em `_reversa_sdd/specs/` e o estado em `_reversa_sdd/implementation/STORY_STATUS.md`.
2. Localize a tela/componente existente e identifique os contratos já utilizados.
3. Implemente a menor mudança compatível com o comportamento existente.
4. Adicione ou atualize testes unitários e testes de componente.
5. Quando aplicável, adicione teste de navegador cobrindo foco, teclado, loading, erro, vazio, paginação e atualização concorrente.
6. Execute os testes direcionados e depois a suíte relevante do frontend.
7. Atualize a evidência da story no arquivo de auditoria correto, sem alterar o status para `accepted` sem os critérios completos.
8. Faça commits pequenos, agrupados por story ou por grupo funcional.

## Critérios técnicos comuns

- Estados de carregamento, vazio, erro e sucesso são explícitos.
- Filtros e ordenação não misturam respostas antigas com a consulta atual.
- Paginação preserva o contexto e reinicia corretamente quando o filtro muda.
- Foco de teclado é previsível e não há confirmação otimista de operações ainda não persistidas.
- Mensagens de erro não exibem segredos ou dados de outro contexto.
- Componentes têm nomes acessíveis, rótulos e anúncios adequados para leitor de tela.
- Download/exportação usa apenas o escopo autorizado e informa falhas de origem.
- A UI não inventa dados: quando a API não fornece valor, exibe estado de indisponibilidade/incerteza.
- Alterações mantêm compatibilidade com os testes existentes.

## Entrega obrigatória

Ao terminar, entregue um relatório com:

- stories implementadas;
- arquivos alterados;
- testes executados e seus resultados;
- stories ainda parciais e o motivo;
- bloqueios que dependem de deploy, navegador real, credencial ou validação humana;
- hash dos commits;
- instruções para reproduzir os testes.

Não faça merge direto em `master`. Entregue a branch e os commits para revisão do orquestrador principal.

## Fora do escopo desta delegação

Não trabalhar nas integrações SP-API, Listings Write, Pricing, Amazon Ads, Amazon Custom, logística, finanças, suporte Amazon, execução remota de agentes, publicação externa, ações em voo ou qualquer operação que altere estado fora do ambiente local.
