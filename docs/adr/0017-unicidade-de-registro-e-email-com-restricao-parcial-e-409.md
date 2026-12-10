# ADR 0017 — Unicidade de registro e e-mail com restrição parcial no banco e 409 `conflict`

- **Status:** aceita · **Data:** 2026-12-09 · **Spec:** 003-profissionais

## Contexto
Um segundo cadastro da mesma pessoa espalharia as consultas dela em dois registros. O clarify
decidiu que registro profissional e e-mail são únicos entre cadastros **ativos**, o registro sem
diferença de maiúsculas e espaços (`CRP 06/12345` = `crp06/12345`) e o e-mail sem diferença de
caixa, com os valores guardados como enviados. A spec pede 409, todos os campos em conflito de uma
vez, e 1 cadastro com 2 pedidos simultâneos (SC-006). Medido: o DRF 3.18 só cria validador
automático para `UniqueConstraint` com `fields`, não para restrição com expressões.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| Só verificação na aplicação | Simples | Dois pedidos simultâneos criam duplicata |
| Coluna `registro_normalizado` preenchida no `save()` | Índice simples | Dado duplicado e um caminho a mais para ficar inconsistente |
| `citext` para o e-mail | Comparação sem caixa nativa | Extensão a habilitar por migration, sem ganho sobre `Lower` |
| **Índices únicos parciais e funcionais + verificação prévia + conversão da `IntegrityError`** | Garantia no banco; 409 com os dois campos | Expressão repetida no modelo e no serviço |

## Decisão
`Meta.constraints` com `profissional_registro_unico_ativo`
(`Lower(Replace(registro_profissional, ' ', ''))`) e `profissional_email_unico_ativo`
(`Lower(email)`), ambas com `condition=Q(ativo=True)`. `services.conflitos_de_unicidade` compara
com as mesmas expressões no PostgreSQL (nunca `str.lower` em Python, que pode divergir do índice)
e o serviço levanta `ConflictError` com os campos em conflito. Se dois pedidos passarem juntos, o
banco recusa o segundo; a `IntegrityError` é capturada fora do `transaction.atomic()` e convertida
pelo nome da restrição (`exc.__cause__.diag.constraint_name`, psycopg 3); nome desconhecido é
relançado. `ConflictError` fica em `apps/core/exceptions.py` (a 004 reutiliza) e é a única exceção
fora de `ValidationError` cujo `details` vai para o envelope.

## Do que abrimos mão
- **Só o espaço comum (U+0020) é ignorado:** `CRP 06/12345` escrito com espaço não separável
  (U+00A0) conta como outro registro. Mitigação: tabulação e quebra de linha já são recusadas
  pela regra de texto; o teste `test_registro_com_espaco_unicode_conta_como_diferente` documenta o limite.
- **Registro não é validado contra o conselho:** um número inventado é aceito. Mitigação: o
  cadastro é feito pela equipe, que confere o registro fora do sistema.
- **O 409 revela que o dado existe:** quem tem token descobre que já há um cadastro ativo com
  aquele e-mail ou registro. Mitigação: só contas da equipe têm token, e o 409 não traz `id` nem
  outros dados do cadastro existente.
- **Uma consulta a mais por gravação:** a verificação prévia faz 2 `EXISTS` antes do `INSERT`.
  Mitigação: ambos usam os índices únicos, e a escala é de milhares de cadastros.

## Quando revisitar
Se houver integração com a base dos conselhos profissionais (validação do registro) ou se o 409
passar a ser exposto a quem não é da equipe.
