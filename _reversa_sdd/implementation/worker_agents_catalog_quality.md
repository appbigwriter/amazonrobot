# Worker agents — qualidade de catálogo/listing

## Stories atendidas

- `inspect_catalog` exige contexto de operação/conta/marketplace e produto;
  mapeia ASIN, SKU e oferta com identidade composta e rejeita vínculos de
  outra conta/marketplace ou SKU ambíguo no mesmo contexto.
- Compara snapshot observado com expectativa e requisitos de categoria apenas
  quando estes são fornecidos; cada divergência carrega status, editabilidade
  e referências de evidência. Requisitos ausentes permanecem lacunas, sem
  defaults de categoria.
- Oferta existente comprovada escolhe `existing_offer`; variação sem regra
  confirmada e catálogo sem identidade ficam `needs_review`, sem inferir novo
  ASIN.
- Propostas são somente diffs revisáveis com `base_version`, evidências e
  verificação; base stale, editabilidade desconhecida ou evidência ausente
  bloqueiam a proposta. Nenhuma mutação externa é executada.

## Arquivos e verificação

- `src/team_amazon/catalog_quality.py`
- `tests/test_catalog_quality.py`: oferta existente, requisito ausente,
  base stale, variação, SKU duplicado, contexto cruzado e identidade vazia.
- `python -m pytest -q tests/test_catalog_quality.py tests/test_platform_runtime.py` —
  **25 passed**.
- Regressão focada dos módulos trabalhados — **118 passed**.

## Limitações

O validador opera somente sobre snapshots fornecidos; não consulta catálogo,
direitos de contribuição ou schemas externos, e não publica/lista produtos.
