# Worker agents — programas, serviços e suporte

## Stories atendidas

- `assess_program` mantém avaliação por conta/marketplace com necessidade,
  disponibilidade regional, elegibilidade, requisitos, economia, evidências e
  alternativas. Região divergente não é tratada como disponível localmente.
- Recomendações são `suitable`, `conditional`, `unsuitable` ou `inconclusive`;
  economia/elegibilidade ausentes condicionam ou impedem a conclusão sem
  disparar adesão.
- `prepare_support_dossier` valida destinatário, canal, conteúdo, anexos e
  evidências, redige segredos e começa `not_requested` salvo autorização
  explícita; não envia mensagens.
- `record_support_event` exige referência externa para estado enviado e
  mantém `verifying` até resposta de regularização com confirmação; protocolo
  ou resposta genérica não encerra o caso.

## Arquivos e verificação

- `src/team_amazon/programs_support.py`
- `tests/test_programs_support.py`: matriz contextual, economia/elegibilidade,
  dossiê redigido, autorização, resposta versus resolução e erros de contrato.
- `python -m pytest -q tests/test_programs_support.py` — **7 passed**.
- Regressão focada dos módulos trabalhados — **168 passed**.

## Limitações

O módulo não consulta programas reais, adere, envia suporte ou inventa
protocolos. Persistência, autorização externa e reconciliação continuam fora
do escopo local.
