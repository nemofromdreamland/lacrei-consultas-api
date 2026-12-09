# Contrato: identificador da requisição (`X-Request-ID`)

Requisitos: FR-017 a FR-019. Decisões:
[research.md R9](../research.md#r9-identificador-da-requisição-adr).

## Entrada

Cabeçalho opcional `X-Request-ID`. É aceito somente se casar inteiro com
`^[A-Za-z0-9._-]{1,128}$` (só ASCII).

| Valor enviado | Resultado |
| --- | --- |
| `teste-123` | reaproveitado |
| `a.b_c-1` | reaproveitado |
| ausente | gera UUID4 |
| vazio | gera UUID4 |
| 129 caracteres válidos | gera UUID4 |
| contém espaço, `/`, `:`, quebra de linha ou caractere não ASCII | gera UUID4 |

## Saída

- **Toda** resposta (sucesso ou erro, de qualquer rota, inclusive 404 de rota inexistente e 400
  de host inválido) traz o cabeçalho `X-Request-ID` com o valor final.
- Respostas de erro trazem o mesmo valor em `error.request_id` ([erros.md](erros.md)).
- Todo registro de log emitido durante a requisição traz `request_id=<valor>`; fora de
  requisição, `request_id=-`.
- Valor gerado: UUID4 em texto minúsculo com hifens, 36 caracteres.

## Exemplos

```bash
curl -si -H "X-Request-ID: avaliacao-001" http://localhost:8000/api/v1/health/ | grep -i x-request-id
# X-Request-ID: avaliacao-001

curl -si -H "X-Request-ID: tem espaço" http://localhost:8000/api/v1/health/ | grep -i x-request-id
# X-Request-ID: <UUID4 novo>
```
