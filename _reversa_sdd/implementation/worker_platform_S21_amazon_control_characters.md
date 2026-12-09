# Worker Platform — S21 — rejeição de controles em configuração Amazon

## Slice

- Story relacionada: `US-03-02` — Conectar fonte e registrar cobertura.
- Lacuna: credenciais e identificadores vindos do ambiente rejeitavam apenas vazio ou whitespace periférico; controles ASCII internos, como CR/LF, ainda passavam pela configuração.
- Limite: nenhuma chamada Amazon real; os testes exercitam somente a construção do adapter.

## Alterações

- `src/team_amazon/amazon_read.py`
  - `AmazonSettings` rejeita caracteres de controle ASCII em client id, secret, refresh token, seller id e marketplace id.
  - Mantém o mesmo erro sanitizado `amazon_configuration_incomplete` e não registra os valores.
- `tests/test_amazon_read.py`
  - Adicionada cobertura parametrizada para todos os campos sensíveis/identificadores.

## Verificação

```text
python -m pytest -q tests/test_amazon_read.py
58 passed
python -m pytest -q tests/test_amazon_read.py tests/test_amazon_import_resumption.py tests/test_amazon_import_api.py
73 passed
python -m compileall -q src/team_amazon
git diff --check
```

## Pendências

Conexão Amazon real, validação externa e evidência oficial permanecem fora desta execução; o modo de escrita continua desabilitado.
