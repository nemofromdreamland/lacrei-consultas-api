# ADR 0016 — Cadastro de profissionais com nome social, campos planos e listas fechadas

- **Status:** aceita · **Data:** 2026-12-09 · **Spec:** 003-profissionais

## Contexto
O cadastro de profissionais é o primeiro dado de domínio da API; a spec 004 liga cada consulta a
ele. A constituição (P5) pede o nome social como identificação principal, proíbe coletar o nome
civil e manda coletar só o necessário (LGPD). O clarify fechou 13 campos: nome social, pronomes,
profissão, registro no conselho, endereço em 7 partes, e-mail e telefone. Faltava decidir a forma:
endereço aninhado ou plano, profissão e UF como texto livre ou lista, e como representar
opcionais vazios.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Objeto `endereco` aninhado | Agrupa o endereço no JSON | Serializer e `PATCH` aninhados; filtros (`cidade`, `uf`) com nome diferente do campo |
| Profissão em tabela própria | Nova profissão sem nova versão | Tabela e rotas a manter para uma lista de 10 itens estável |
| Opcionais `null` | Distingue "não informado" de vazio | Dois valores de vazio para o mesmo significado |
| **Campos planos, `TextChoices` com códigos sem acento, opcionais como `""`** | Um campo do JSON = uma coluna = um filtro; URL sem codificação (`profissao=nutricao`) | Lista fechada no código |

## Decisão
Modelo `Profissional` em `apps/profissionais/models.py` com `id` UUID4, os 13 campos planos,
`ativo` interno e datas de controle; não existe campo de nome civil. `Profissao` (10 códigos, como
`terapia_ocupacional`) e `UF` (27 siglas) são `TextChoices`; o rótulo com acento fica só no código.
Opcionais (`pronomes`, `complemento`, `telefone`) são `CharField` com `default=""`, nunca `null`.
No serializer, todo texto é `SanitizedCharField`; a exceção é `profissao`, um `ChoiceField` que só
aceita os 10 códigos, então nenhum texto livre entra por ele (exceção citada no Constitution Check,
P3). A UF é aceita em qualquer caixa e guardada em maiúsculas. CEP e telefone aceitam só dígitos
ASCII (`[0-9]`), 8 e 10–11.

## Do que abrimos mão
- **Profissão nova exige nova versão:** uma 11ª profissão pede mudança em `Profissao` e deploy.
  Mitigação: o código `outra` cobre o caso enquanto isso; mudar `choices` não gera migration de
  dados.
- **CEP e telefone sem máscara:** `01310-100` e `(11) 99999-0000` respondem 400. Mitigação: a
  mensagem diz o formato esperado; o cliente remove a máscara.
- **Endereço só brasileiro:** UF e CEP fixos impedem profissional com endereço fora do Brasil.
  Mitigação: não há esse caso no escopo da Lacrei hoje.
- **E-mail validado só pelo formato:** não há confirmação de que a caixa existe. Mitigação: o
  cadastro é feito pela equipe, não por autoatendimento.

## Quando revisitar
Se a equipe precisar cadastrar profissões com frequência (tabela própria com rota de
administração) ou atender fora do Brasil (endereço internacional).
