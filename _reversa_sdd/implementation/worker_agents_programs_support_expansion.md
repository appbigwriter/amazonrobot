# Worker agents — expansão de programas e suporte (SPEC-38)

## Objetivo

Fechar uma fatia operacional local para comparação de programas e revisão de
dossiês de suporte, preservando a separação entre parecer, aprovação e envio.

## Entregas

- `compare_programs(assessments, account_id, marketplace_id, need)` constrói
  matriz no contexto exato, ordena opções adequadas/condicionais/inconclusivas,
  preserva `missing_data` e não trata disponibilidade de outra região como
  disponibilidade local. Nenhuma adesão é solicitada.
- `review_support_dossier(dossier, context, reviewer_id, approved)` reaplica
  escopo, exige evidências e conteúdo limitado, redige segredos, registra
  revisor e mantém aprovação separada do despacho. Sem `authorization_ref`,
  aprovação permanece `pending_authorization`; mesmo aprovada, entrega fica
  `pending` e `external_mutation=not_executed`.

## Stories cobertas

| Story | Status local | Evidência |
|---|---|---|
| US-38-01 Matriz contextual | implementado para revisão | comparação por conta/marketplace/necessidade e indisponibilidade explícita |
| US-38-02 Parecer econômico/operacional | implementado para revisão | opções preservam requisitos, `economics_ref`, evidências e lacunas |
| US-38-03 Preparar/autorizar suporte | implementado para revisão | revisão de destinatário/canal/conteúdo/anexos com autorização separada |
| US-38-04 Acompanhar implantação/respostas | mantido | `record_support_event` existente separa enviado, resposta e resolução |

## Arquivos e testes

- Alterado `src/team_amazon/programs_support.py`.
- Expandido `tests/test_programs_support.py` para 11 cenários.
- Regressão combinada de agentes/domínios/orquestrador: **199 passed in 0.69s**.

## Revisão de segurança e limites

- Contratos são somente locais; não chamam APIs Amazon/Supabase nem enviam
  mensagens ou aderem a programas.
- Escopo estrangeiro é rejeitado na matriz ou mantido como
  `unavailable`/lacuna; não é convertido em elegibilidade local.
- Evidências, custos e requisitos permanecem referências explícitas; avaliação
  sem evidência não vira `suitable`.
- Revisão aprovada exige autorização registrada, mas não executa despacho.
  Idempotência/reconciliação do provedor e persistência de histórico continuam
  responsabilidade do serviço raiz.
- Conteúdo é redigido com `Redactor`; tamanho do corpo é limitado a 20.000
  caracteres para evitar payloads não controlados.
