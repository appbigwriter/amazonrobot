# Worker agents — evidência vinculada a hipóteses (SPEC-13 / US-13-02)

## Objetivo

Distinguir uma referência de evidência de uma comprovação utilizável no caso.
Cada vínculo preserva origem, período e status; material em quarentena fica
acessível como pendência, mas não pode confirmar hipótese nem encerramento.

## Entregas

- `src/team_amazon/case_lifecycle.py`
  - `link_case_evidence`: valida ID, tipo/origem, timestamps, período e status;
    registra `EvidenceLinked`, detecta duplicidade e marca `usable`;
  - `record_finding`, transição e reabertura recusam referências conhecidas
    como `quarantined`, `archived` ou `discarded`;
  - caso inicial carrega coleção explícita `evidence_links`.
- `tests/test_case_lifecycle.py`: dez cenários incluindo vínculo com período,
  quarentena sem confirmação, origem ausente e ID duplicado.

## Stories

| Story | Status local | Evidência |
|---|---|---|
| US-13-02 Relacionar hipóteses e evidências | implementado para revisão | vínculo auditável por hipótese; quarentena vira pendência e não fundamento. |
| US-06-03 Exigir transições e verificação | reforçado | evidência não utilizável não sustenta confirmação, fechamento ou reabertura. |

## Verificação

```text
python -m pytest -q tests/test_case_lifecycle.py
10 passed in 0.10s
```

## Limites e autorização

- Nenhum arquivo foi enviado, consultado externamente ou persistido fora do
  processo; o contrato não acessa Amazon, Supabase ou credenciais.
- Referência desconhecida continua aceita como entrada para integração futura;
  a persistência raiz deve resolver origem/escopo real antes de permitir uso.
- Retenção, quarentena, armazenamento e autorização de leitura permanecem no
  serviço de evidências/persistência, com transação e auditoria de servidor.
