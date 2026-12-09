# Auditoria final — worker agents (SPEC-25..38)

Data: 2026-12-08. Auditoria baseada nos critérios de aceitação das specs, sem alterar PRD/specs.

## Implementado deterministicamente no escopo local

| Spec | Cobertura verificável | Deferred / limitação explícita |
|---|---|---|
| 25 Orquestrador | Triagem contextual, pergunta por conta/marketplace/produto ausente, fingerprint/`command_id` idempotente, DAG sem ciclos, síntese fato/hipótese/lacuna/proposta/autorização/conflito e encerramento inconclusivo. | Memória persistente, fila distribuída e handoff remoto.
| 26 Runtime | Registro versionado, esquema obrigatório, allowlist, escopo por conta/marketplace/produto, auditoria, pausa, limite de passos/custo e barreira de `action`. | Provedor/modelo, persistência e executor externo/reconciliação SPEC-08.
| 27 Conta | Inventário com origem/data/escopo, cobertura indisponível quando não há acesso, documentos e correção como proposta. | Consulta real, envio de suporte e confirmação externa de resolução.
| 28 Catálogo | Mapa ASIN/SKU/oferta com contexto, diffs, requisitos ausentes, caminho de oferta/revisão e rechecagem por `base_version`. | Direitos de contribuição, categorias reais e alteração de catálogo.
| 29 Mercado | Agrupamento de intenções com fonte, exclusão de termos incompatíveis e alternativas com limitações de frete. | Pesquisa/volume e concorrência reais.
| 30 Conteúdo | Auditoria de alegações sem evidência, conflitos e regras de marketplace ausentes como pendências; proposta revisável. | Geração visual, validação oficial e publicação.
| 31 Custom | Elegibilidade local, opções não fabricáveis, custo/prazo ausentes e proposta de fluxo verificável. | Execução comprador–produção e confirmação de programa.
| 32 Logística | Estoque/capacidade, unidade/período ausentes, stockout, cobertura regional e alternativas incompatíveis. | Oferta/frete/prazo reais e confirmação externa.
| 33 Finanças | Contribuição com fórmula explícita, moeda incompatível, receita zero, custo de personalização e versão de custos como gates. | Dados financeiros conectados, câmbio e política comercial persistente.
| 34 Ads | Gate exige aptidão/margem/capacidade/elegibilidade/orçamento, invalida readiness stale, cria plano limitado só quando pronto e sinaliza gasto desatualizado. | Reserva concorrente e executor de campanha real.
| 35 Inteligência | Confere período/métricas/base, moeda/denominador, histórico, baseline, confundidores e classificação inconclusiva. | Inferência estatística/causal e séries reais.
| 36 Experimentos | Hipótese/métrica/fonte/guardrails/autorizações/reaprovação; estado draft/ready e proposta de intervenção. | Monitor externo, pausa distribuída e execução de experimento.
| 37 Regras | Fonte/tipo/data obrigatórios, escopo incompatível, conflito, decisões afetadas e tarefas de revalidação sem apagar versão. | Indexação persistente e consulta autenticada.
| 38 Programas | Elegibilidade local, custos validados, recomendação condicionada/inconclusiva, alternativas e suporte com `send_status` não enviado por padrão. | Adesão, mensagens, protocolo e acompanhamento externo.

## Evidência

- `tests/agents/test_runtime.py`: barreira de ferramenta/escopo/autorização e limites.
- `tests/agents/test_specialists.py`: ausência de dados, propostas e contenção.
- `tests/agents/test_spec_acceptance_audit.py`: regressões para cada grupo SPEC-27..38.
- `tests/test_orchestrator.py`: deduplicação, ciclo e síntese.
- Execução: `python -m pytest -q` → **36 passed**; `python -m compileall -q app tests` concluído.

## Revisão de segurança e integração

Nenhum especialista chama Amazon, shell ou rede; todos trabalham sobre payload/fixtures. A saída é dado/proposta e não concede autorização. `ContextScope` impede acesso cruzado e `ToolGateway` registra negações. Valores desconhecidos permanecem `waiting_data`, `unavailable` ou `inconclusive`; não são convertidos em zero, saúde ou sucesso.

Supabase permanece bloqueado: o `.env` corrente aponta para outra aplicação. Não houve leitura/escrita; persistência somente após confirmação do schema `custom_amazonrobot` e atualização segura do ambiente. Até lá, a fonte é memória/fixtures e o bloqueio está registrado em `worker_agents_S22.md`.

