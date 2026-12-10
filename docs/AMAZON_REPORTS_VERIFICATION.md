# Verificação Amazon Reports

Data da verificação: 10 de dezembro de 2026.

Foi executada uma leitura limitada do relatório concluído mais recente usando
o fluxo SP-API Reports (`GET` de reports, detalhe e documento). Nenhum relatório
foi criado, solicitado ou alterado e `external_mutation` permaneceu `false`.

Resultado observado no ambiente atual:

- sem `AMAZON_SP_API_REPORT_TYPE`, a listagem retornou HTTP 400 de forma
  redigida;
- com `AMAZON_SP_API_REPORT_TYPE=GET_MERCHANT_LISTINGS_ALL_DATA`, a listagem
  retornou `observed`;
- a leitura do relatório mais recente retornou `waiting_data` porque não há
  relatório concluído disponível;
- nenhum item de relatório foi obtido e nenhuma mutação externa ocorreu.

Conclusão: o transporte e a autorização básica de Reports estão operacionais,
mas a sincronização contínua depende de um tipo configurado e de um relatório
concluído. O readiness agora aponta a ausência do tipo de relatório antes do
worker ser habilitado.

A sincronização oficial encaminha `nextToken` entre páginas de Reports, baixa
cada relatório concluído da página atual e devolve o cursor ao `CheckpointSync`;
falhas preservam o último cursor persistido. A cobertura real continua
condicionada à existência de relatórios concluídos na conta.

Nenhum token, identificador de conta, marketplace, URL de documento ou payload
foi registrado.
