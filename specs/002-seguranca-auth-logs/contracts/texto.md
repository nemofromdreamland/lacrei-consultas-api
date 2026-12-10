# Contrato: regra de texto de entrada (`SanitizedCharField`)

Requisitos: FR-016 a FR-018. Decisão: [research.md R6](../research.md).

Campo de serializer em `apps/core/fields.py`, para todo texto de entrada da API (constituição
P3), exceto senhas.

```text
SanitizedCharField(max_length=<obrigatório>, multilinha=False, **opções do CharField do DRF)
```

Ordem de validação e resultado (400 `validation_error`, mensagem em `details.<campo>`):

| # | Entrada | Resultado | Mensagem |
| --- | --- | --- | --- |
| 1 | Espaços nas pontas | removidos; o restante segue | — |
| 2 | Vazio depois de remover espaços (com `allow_blank=False`, o padrão) | recusa | mensagem do DRF em pt-BR ("Este campo pode não estar em branco.", código `blank`) |
| 3 | Caractere de controle Unicode (`Cc`); em `multilinha=True`, `\n`, `\r` e `\t` são aceitos | recusa | "Este campo não pode conter caracteres de controle." |
| 4 | Marcação HTML, inclusive codificada (`&lt;b&gt;`, `&amp;lt;b&amp;gt;`) ou incompleta (`<script`) | recusa | "Este campo não pode conter HTML." |
| 5 | Mais que `max_length` caracteres (contados depois do passo 1) | recusa | mensagem do DRF em pt-BR, com o limite |

Exemplos:

| Entrada | Resultado |
| --- | --- |
| `"  Ana Souza  "` | `"Ana Souza"` |
| `"<b>Ana</b>"`, `"&lt;script&gt;"`, `"<img src=x onerror=1"`, `"<!-- x -->"` | recusa (HTML) |
| `"a < b"`, `"<3"`, `"5 > 3"` | aceito |
| `"Ana\u0007"` | recusa (controle) |
| `"linha 1\nlinha 2"` | recusa em campo de uma linha; aceito com `multilinha=True` |
| `"👩‍⚕️ Ana"` (emoji com ZWJ) | aceito |

Funções puras em `apps/core/sanitizers.py` (com type hints): `contem_html(texto: str) -> bool` e
`contem_controle(texto: str, multilinha: bool) -> bool`.

Senha (`password` do pedido de token): só `max_length=128`; espaços, marcação e caracteres de
controle são preservados. Exceção prevista na P3 desde a constituição 1.2.0; o ADR 0011 explica
a decisão. Única recusa além do tamanho: o caractere nulo (`\x00`), que o `CharField` do DRF
recusa em todo campo de texto (`ProhibitNullCharactersValidator`). Não é a regra de texto do
projeto, e os formulários do Django também recusam `\x00`, então nenhuma senha válida o contém.
