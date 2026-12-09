# Worker agents — inspeção segura de evidência (SPEC-42)

## Objetivo

Completar a recuperação de evidências com uma visão individual verificável de
origem, escopo, checksum e situação de retenção, sem disponibilizar o conteúdo
bruto armazenado.

## Entregas

- `src/team_amazon/evidence.py`: `EvidenceStore.get_evidence_metadata` valida
  operação/ID, retorna metadados e estado para a operação correta, mantém
  `content_available=False` e redige registros de outra operação como
  `evidence_scope_or_retention` pendente.
- `tests/test_evidence_contracts.py`: cobertura de origem/escopo, registro
  arquivado, ocultação cross-operation, IDs inválidos e ID inexistente.

## Histórias cobertas

- US-04-01: abrir evidência com origem, acesso e situação verificáveis.
- US-04-04: preservar isolamento e barreira de retenção durante recuperação.
- PRD-RF-42: metadados auditáveis sem exposição de bytes.

## Verificação

```text
python -m pytest -q tests/test_evidence_contracts.py
14 passed in 0.12s
```

## Limitações e autorização

O método é um contrato de domínio in-memory; endpoint, autorização de papel,
persistência Postgres/Supabase e visualização ficam sob o serviço raiz. O
registro desconhecido gera erro estável e registro de outra operação não revela
sua existência. Nenhuma integração externa, credencial ou mutação Amazon foi
acessada.
