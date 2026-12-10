# ADR 0011 — Regra única de texto que recusa HTML e caracteres de controle, com senha isenta

- **Status:** aceita · **Data:** 2026-12-09 · **Spec:** 002-seguranca-auth-logs

## Contexto
A constituição (P3) exige que todo texto de entrada seja validado em serializer: sem HTML, sem
caracteres de controle e com tamanho máximo. As specs 003 e 004 vão receber nome social e
observações de consulta, que são dados de saúde; a regra precisa ser única e reutilizável. As
Clarifications decidiram **recusar** (400) em vez de remover a marcação em silêncio. Também
decidiram que a senha fica fora da regra: remover espaços ou recusar `<` impediria a pessoa de
usar a própria senha.

## Opções consideradas
| Opção | A favor | Contra |
| --- | --- | --- |
| `bleach` ou `nh3` para remover HTML | Bibliotecas testadas | Dependência nova para remover, e a decisão foi recusar; `bleach` está descontinuado |
| Recusar qualquer `<` | Regra trivial | Bloqueia `a < b` e `<3` em observações |
| Recusar também a categoria Unicode `Cf` | Pega caracteres invisíveis | Quebra emojis compostos com ZWJ (`👩‍⚕️`) em nomes |
| **`SanitizedCharField` próprio com `html` e `unicodedata`** | Sem dependência (P8); regra única e testável | Expressão própria a manter |

## Decisão
`apps/core/sanitizers.py` (funções puras `contem_html` e `contem_controle`) e
`apps/core/fields.py` (`SanitizedCharField`, `max_length` obrigatório, `multilinha=False` por
padrão). Ordem: remove espaços nas pontas; recusa vazio (mensagem do DRF); recusa caracteres da
categoria `Cc`, exceto `\n`, `\r` e `\t` em campo multilinha; recusa HTML; recusa acima do
tamanho. HTML: o texto é decodificado com `html.unescape` até ficar estável (no máximo 3 vezes,
para pegar `&amp;lt;b&amp;gt;`) e procurado com `<[A-Za-z!/?]`, que pega tags abertas, fechadas,
incompletas (`<script` sem `>`), comentários e declarações. A versão da pesquisa,
`<\s*[A-Za-z!/?]`, recusaria `a < b` (achado I1 do `/speckit-analyze`) e foi corrigida antes de
implementar. Mensagens: "Este campo não pode conter HTML." e "Este campo não pode conter
caracteres de controle.".

**Senha fora da regra de texto.** O `password` do pedido de token usa só
`PasswordField(max_length=128, trim_whitespace=False)`: espaços, marcação e caracteres de controle
são preservados. A primeira versão do plano registrava essa isenção só neste ADR, sem emendar a
constituição; o `/speckit-analyze` apontou isso como achado D1 (CRITICAL), porque a Governance
manda ajustar a regra, nunca ignorá-la. A exceção passou a constar da P3 na constituição 1.2.0.
O risco que a regra combate (marcação ou controle exibidos, guardados ou registrados) não se
aplica a um valor que só é comparado com um hash e nunca é exibido nem registrado em log. A única
recusa além do tamanho é o caractere nulo (`\x00`): é o padrão do `CharField` do DRF
(`ProhibitNullCharactersValidator`) e dos formulários do Django para todo campo de texto, não a
regra deste ADR, e nenhuma senha criada pelo Django o contém.

## Do que abrimos mão
- **Recusa em vez de limpeza:** um cliente que mande `<b>Ana</b>` recebe 400 e precisa corrigir;
  nada é aceito pela metade. Mitigação: `details` indica o campo e o motivo.
- **Falsos positivos:** textos legítimos como `<a` ou `&lt;b&gt;` são recusados. Mitigação:
  `a < b`, `<3` e `5 > 3` passam (testados).
- **Caracteres `Cf` passam:** marcas de direção e espaços de largura zero não são recusados.
  Mitigação: não executam código nem viram marcação; emojis compostos continuam funcionando.
- **Senha sem a regra:** uma senha pode conter `<script>`. Mitigação: nunca é exibida, guardada
  como texto nem registrada em log (P3); o teste confere que ela chega intacta.

## Quando revisitar
Se alguma spec precisar aceitar texto rico (HTML permitido em lista fechada) ou se a regra
recusar textos legítimos com frequência em campos de domínio (003, 004).
