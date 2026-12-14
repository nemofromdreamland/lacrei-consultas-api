# ADR 0037 — CPF/CNPJ da pessoa pagadora só em trânsito

- **Status:** aceita · **Data:** 2026-12-14 · **Spec:** 006-asaas-mock

## Contexto
Para criar uma cobrança, a Asaas exige um cliente com nome e CPF ou CNPJ (`POST /v3/customers`,
research R1.2). Até a spec 005, a API não guardava nenhum documento de pessoa, e a constituição
manda guardar o mínimo de dados pessoais (P5) e nunca registrá-los em log (P3). No clarify, ficou
decidido que o documento vem no pedido de cada cobrança, é validado, segue para a Asaas e não é
guardado (FR-032, SC-010). Base: research R10 e R7.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Guardar o documento cifrado | Reaproveita o cliente da Asaas | Dado pessoal guardado sem necessidade; chave de cifra a proteger |
| Buscar o cliente na Asaas por `cpfCnpj` | Sem duplicar clientes | O documento iria na URL (logs de proxy e da Asaas) |
| Guardar um hash do documento | Acha o cliente sem guardar o número | CPF tem só 11 dígitos: o hash é revertido por força bruta em minutos |
| **Documento só na memória do pedido, um cliente novo por cobrança** | Nada guardado, nada em log | Cliente repetido na Asaas; documento informado a cada cobrança |

## Decisão
`cpf_cnpj_pagador` é um `CpfCnpjField` (`apps/pagamentos/fields.py`), só de escrita: aceita dígitos
com `.`, `-` e `/`, exige 11 ou 14 dígitos, recusa sequência repetida e confere os dígitos
verificadores, com a mensagem fixa `CPF ou CNPJ inválido.`, que nunca repete o valor. O valor vai
só no corpo do `POST /v3/customers`, com o nome social da pessoa atendida e notificações
desligadas, e é descartado; a API guarda só o id do cliente na Asaas, que nunca aparece na
resposta. Os testes procuram o documento em todas as tabelas do app, nas respostas e nos logs
capturados (`test_transversal.py`), e um teste do repositório (`git ls-files`) recusa chave e
token reais em qualquer arquivo versionado: o prefixo da chave da Asaas seguido de 8 ou mais
caracteres de chave só passa se o valor tiver `ficticia`; o cabeçalho do webhook seguido de 8 ou
mais caracteres de token é recusado (`$WEBHOOK_TOKEN` e `<token>` passam); fora dos testes, a
variável `ASAAS_API_KEY` só aparece vazia, com `...`, com `<...>` ou com valor fictício.

## Do que abrimos mão
- **Reaproveitar o cliente da Asaas entre cobranças:** a conta da Lacrei Saúde na Asaas acumula
  um cliente por cobrança. Mitigação: a Asaas aceita duplicados; reaproveitar sem guardar o
  documento é a M-036.
- **A pessoa cliente da API informa o documento a cada cobrança:** mais um campo em todo pedido.
  Mitigação: aceita com ou sem pontuação; erro de digitação é pego pelos dígitos verificadores
  antes de qualquer chamada à Asaas.
- **O documento passa pela memória do processo:** um erro inesperado com o objeto do pedido
  poderia levá-lo a um traceback. Mitigação: o formatter JSON da 002 não registra a mensagem da
  exceção (ADR 0014), e o gateway levanta os erros da porta com `from None`.
- **O teste de segredos procura padrões, não segredos:** uma chave escrita de outro jeito (sem o
  prefixo, quebrada em duas linhas) passaria. Mitigação: busca final no histórico da branch antes
  do PR (T041) e a regra do AGENTS.md de nunca colar segredo.

## Quando revisitar
Se a Asaas permitir cliente sem documento, se o volume de clientes duplicados atrapalhar a
operação no painel, ou se a Lacrei Saúde passar a ter um cadastro de pessoas pagadoras com base
legal para guardar o documento.
