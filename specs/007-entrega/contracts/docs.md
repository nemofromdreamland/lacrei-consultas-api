# Contrato: arquivos de `docs/` (spec 007)

## `docs/ARQUITETURA.md` (novo)

Até cerca de 150 linhas, para quem não leu o código. Fatos de
[research.md R8](../research.md#r8-conteúdo-de-docsarquiteturamd).

1. **Visão geral**: 3 a 5 linhas (API Django + DRF, PostgreSQL, Render + Neon, Asaas atrás de uma
   porta), com termos explicados.
2. **Apps e responsabilidades**: tabela com `core`, `profissionais`, `consultas`, `pagamentos`,
   coerente com a seção "Estrutura" do `AGENTS.md`; regra de dependência (as regras ficam em
   `services.py`; `consultas` é chamada por `profissionais` para a exclusão).
3. **Caminho de uma requisição**: diagrama (Mermaid ou texto) com os middlewares na ordem de
   `config/settings/base.py`, a autenticação JWT, o limite de requisições, o serializer, o
   serviço, o ORM e o envelope de erro pelo `api_exception_handler`, com o `X-Request-ID` e o
   log de acesso.
4. **Fluxo da cobrança**: diagrama de sequência com pedido da cobrança, trava na consulta, porta
   (mock ou sandbox, 10 s), gravação, resposta; e o webhook com `asaas-access-token`, máquina de
   estados e 200. Link para `docs/ASAAS.md`.
5. **Onde ler mais**: ADRs principais, `docs/ROLLBACK.md`, `docs/ASAAS.md`.

Proibido: host de produção da Asaas, valores de token ou chave, dado pessoal.

## `docs/adr/0040-producao-unica-sem-staging-com-staging-documentado.md` (novo)

Modelo de `docs/adr/0000-modelo.md`, uma página, com as seções Contexto, Opções consideradas,
Decisão, Do que abrimos mão (preenchida) e Quando revisitar. Conteúdo de
[research.md R11](../research.md#r11-adr-0040-e-m-045).

## `docs/DECISOES_E_ERROS.md` (alterações)

- Índice de ADRs: linha do 0040.
- Melhorias: linha **M-045** "Staging de verdade", com os passos de
  [research.md R7](../research.md#r7-ambientes-e-o-staging-que-não-existe), esforço M e
  prioridade (Média), link para o ADR 0040.
- Seção "Uso de IA": o comentário vazio dá lugar a uma frase com link para a seção do README
  (sem duplicar o texto, FR-008).
- Novos erros encontrados durante a 007, se houver, como E-033 em diante.

## `docs/ROADMAP.md` (status)

"em especificação" (feito no specify) → "em implementação" (início do `/speckit-implement`) →
"em revisão" (PR aberto) → "concluída" (último commit antes do merge).

## `AGENTS.md`

Uma frase em "Stack e versões": a spec 007 não acrescenta dependência nem muda código; acrescenta
`docs/ARQUITETURA.md`, o ADR 0040 e seções do README (feito neste plano, research R12).
