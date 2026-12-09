# Worker agents — evidências e contexto seguro

## Stories atendidas

- Anexos agora exigem IDs/contexto/origem válidos, bytes, tipo permitido,
  tamanho máximo e ID não duplicado; o conteúdo não é executado nem exposto,
  apenas seu checksum é mantido.
- Fatos exigem status/validade/revisão e referências de evidência existentes.
  Divergências preservam o conflito e marcam o fato consolidado como
  `disputed`, impedindo seu uso como fato corrente.
- `retrieve_context` retorna fatos, citações, conflitos e `pending` isolados
  por operação, atributo e retenção. Evidência descartada, escopo errado,
  conflito e validade expirada não viram dado utilizável.
- Recuperação trata conteúdo externo como dados; nenhum texto recuperado amplia
  autorização ou ferramentas.

## Arquivos e verificação

- `src/team_amazon/evidence.py`
- `tests/test_evidence_contracts.py`: conflito, escopo/descarte, duplicidade,
  proveniência ausente, recuperação por atributos e conteúdo adversarial.
- `python -m pytest -q tests/test_evidence_contracts.py tests/test_platform_runtime.py` —
  **23 passed**.
- Regressão focada dos módulos trabalhados — **112 passed**.

## Limitações

O armazenamento permanece in-memory e não garante autenticidade material do
arquivo. Persistência, política de retenção aprovada e autorização de download
continuam responsabilidade do serviço chamador.
