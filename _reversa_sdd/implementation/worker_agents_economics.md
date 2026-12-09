# Worker agents — economics calculation

## Stories atendidas

- `EconomicInputs` é um contrato Pydantic estrito para cálculo `per_item`:
  preço, custo unitário, fees, shipping, taxes e packaging são obrigatórios;
  packaging não é inferido como zero.
- Valores monetários são `Decimal`, finitos, não negativos e limitados a
  `1_000_000_000` por campo; texto de entrada é limitado a 64 caracteres e a
  escala a seis casas, sem arredondamento silencioso. Moeda aceita somente
  `USD`/`BRL`; data observada é ISO `date`; campos extras e unidades diferentes
  de `per_item` são rejeitados.
- `calculate_economics` soma somente custos declarados e retorna custo,
  contribuição, contribuição percentual e break-even ACOS como strings
  decimais, sem float, FX, imposto inferido ou mutação Ads.
- Preço zero deixa percentuais como `None`; contribuição não positiva não
  produz break-even ACOS. Warnings estáveis deixam claro que é estimativa de
  custos declarados e não garantia de lucro.

## Arquivos e evidências

- `src/team_amazon/economics.py`
- `tests/test_economics.py`: cálculo, zeros explícitos versus ausência,
  preço zero, limites/NaN/infinito, moeda/unidade/extras e escala/expoentes
  excessivos.
- `python -m pytest -q tests/test_economics.py` — **15 passed**.

## Limitações

O módulo é puro e não persiste, consulta FX/Amazon/Ads, estima taxas, calcula
lucro líquido ou executa decisões. O serviço chamador deve guardar os inputs
originais como `source=operator_input` e preservar a moeda/contexto.
