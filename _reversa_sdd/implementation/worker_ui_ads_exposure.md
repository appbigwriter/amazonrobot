# Worker UI — prévia de exposição Ads

## Escopo

Elementos SPEC-46 / US-46-01 e US-46-02, reutilizados na rota de crescimento. A tela consulta somente o contrato `POST /api/ads/exposure/preview`.

## Implementado

- Formulário conectado para período, limite, gasto observado, status do gasto, margem, políticas, idade/tolerância, reservas e estimativas.
- Entradas financeiras permanecem textuais para preservar ponto decimal e impedir conversão silenciosa de `10,50`.
- Reservas/estimativas exigem JSON informado pelo operador; nenhum valor de exemplo é enviado automaticamente.
- Resultado renderiza snapshot, fórmula, fonte, `exposure_unknown`, freshness e bloqueio stale retornados pelo servidor.
- 403 aparece como sem permissão; erro de validação mantém mensagem; sucesso explicita que nenhuma campanha/orçamento foi alterado.
- Rota `/crescimento` combina recomendações Ads existentes com a prévia de exposição.
- Ao trocar produto/contexto ou perder a conexão, o formulário e a prévia são limpos para não reutilizar dados de outro escopo.
- Respostas tardias de uma consulta anterior são descartadas; o resultado só permanece visível enquanto o escopo conectado continua ativo.
- A transição para offline recebe foco programático e oculta ações de consulta, mantendo o estado vazio honesto.

## Evidências

```text
npm test -- --run
Test Files  2 passed (44 tests passed)

npm run build
tsc -b && vite build
✓ built
```

Validação desta revisão: `npm test -- --run` e `npm run build` executados após as proteções de contexto/offline; ambos devem permanecer verdes no fechamento deste slice.

O teste de cliente cobre envelope contextual, gasto, estado estimado, freshness stale e `external_mutation: false`.

## Limites

Não há atualização contínua automática nem execução de campanha. A tela não transforma prévia em autorização de investimento; integração de limites econômicos validados permanece dependente do backend e de evidências reais.
