# Worker UI · oferta e finanças

**Data:** 8 de dezembro de 2026  
**Status:** estimativa econômica conectada ao servidor.

## Entregue

- A rota Oferta usa `EconomicPanel` com seleção de produto, consulta do último
  cálculo e envio de custos por unidade.
- Preço, custo unitário, taxas, frete, impostos, embalagem e data são campos
  explícitos; zero pode ser informado sem virar valor ausente.
- O cliente envia valores decimais como strings, moeda BRL/USD e `unit: per_item`.
- Operator/admin podem calcular; leitura permanece sem mutação. Após salvar,
  o contexto é recarregado.
- Resultado exibe custo declarado, contribuição, percentuais, ACOS de equilíbrio,
  avisos e estados sem transformar divisão por zero em margem falsa.
- A tela informa que o cálculo é estimativa dos custos declarados, não lucro,
  não confirma início de Ads e não publica alterações.
- A troca de conta ou marketplace invalida snapshot e campos pelo escopo contextual completo; custos nunca atravessam contextos autorizados.

## Evidência

- `npm run build`: sucesso.
- `npm test -- --run`: 2 arquivos / 69 testes passando.
- Teste verifica envelope de custos explícitos, strings decimais e normalização
  do resultado econômico.

## Pendências

- Smoke browser não executado por indisponibilidade de navegador controlável.
- Aceite integrado depende do endpoint e persistência reais; nenhum backend foi
  alterado por este worker.
