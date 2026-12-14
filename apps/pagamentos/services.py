"""Regras de negócio dos pagamentos (spec 006; data-model.md "Serviços").

Funções testáveis sem HTTP, com `agora` injetável (padrão `timezone.now()`) e gateway
injetável (padrão `obter_gateway()`, uma instância por pedido). Valores sempre em `Decimal`, com a
conta feita em centavos inteiros (nunca `float`).

Travas (research.md R7): criar trava só a linha da consulta; cancelar e o webhook travam só a
linha da cobrança. Nenhum caminho trava uma cobrança e depois uma consulta, então não há impasse.

Logs (R13): só identificadores, operação, tipo do erro e resultado; nunca CPF/CNPJ, nome, link de
pagamento, chave, token ou corpo da Asaas.
"""

import contextlib
import logging
import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from psycopg import errors as erros_do_banco
from rest_framework.exceptions import NotFound, ValidationError

from apps.consultas.models import Consulta, SituacaoConsulta
from apps.consultas.services import MENSAGEM_PROFISSIONAL_INVALIDO
from apps.core.exceptions import ConflictError, GatewayError
from apps.pagamentos.constants import DIAS_ATE_VENCIMENTO
from apps.pagamentos.gateway import obter_gateway
from apps.pagamentos.gateway.porta import (
    CobrancaRemotaInexistente,
    GatewayFalhou,
    GatewayPagamentos,
    PedidoCobranca,
)
from apps.pagamentos.models import (
    SITUACOES_ATIVAS,
    Cobranca,
    ContaRecebimento,
    SituacaoCobranca,
)
from apps.profissionais.models import Profissional

logger = logging.getLogger("api.pagamentos")

# Mensagens exatamente como em contracts/erros.md e contracts/cobrancas.md.
MENSAGEM_CONSULTA_INEXISTENTE = "Consulta não encontrada."
MENSAGEM_CONSULTA_CANCELADA_COBRANCA = "Esta consulta está cancelada e não pode receber cobrança."
MENSAGEM_CONSULTA_INICIADA_COBRANCA = "Esta consulta já começou e não pode receber cobrança."
MENSAGEM_SEM_CONTA = (
    "A pessoa profissional desta consulta não tem conta de recebimento. "
    "Cadastre a conta antes de cobrar."
)
MENSAGEM_COBRANCA_ATIVA = "Esta consulta já tem cobrança pendente ou paga."
MENSAGEM_CANCELAR_PAGA = (
    "Esta cobrança já foi paga e não pode ser cancelada. Faça o estorno no painel da Asaas."
)
MENSAGEM_JA_CANCELADA = "Esta cobrança já está cancelada ou estornada."
# Mensagens exatamente como em contracts/contas-recebimento.md.
MENSAGEM_CONTA_REPETIDA = (
    "Esta pessoa profissional já tem conta de recebimento. Altere a existente."
)
MENSAGEM_PROFISSIONAL_IMUTAVEL = (
    "A pessoa profissional de uma conta de recebimento não pode ser trocada."
)

# Restrição parcial do banco: no máximo uma cobrança pendente ou paga por consulta (FR-002).
RESTRICAO_COBRANCA_ATIVA = "cobranca_uma_ativa_por_consulta"

# Fuso das datas de vencimento e pagamento (research.md R12).
FUSO_VENCIMENTO = ZoneInfo("America/Sao_Paulo")

_CENTAVO = Decimal("0.01")

# Transições que o webhook aplica (FR-016, contracts/webhook-asaas.md): evento → (situações de
# origem, situação de destino). Qualquer outra combinação é ignorada. Nenhum destino é origem do
# mesmo evento, então repetir um evento não muda nada (FR-017, SC-004).
TRANSICOES_WEBHOOK: dict[str, tuple[frozenset[str], str]] = {
    "PAYMENT_RECEIVED": (
        frozenset({SituacaoCobranca.PENDENTE, SituacaoCobranca.VENCIDA}),
        SituacaoCobranca.PAGA,
    ),
    "PAYMENT_CONFIRMED": (
        frozenset({SituacaoCobranca.PENDENTE, SituacaoCobranca.VENCIDA}),
        SituacaoCobranca.PAGA,
    ),
    "PAYMENT_OVERDUE": (frozenset({SituacaoCobranca.PENDENTE}), SituacaoCobranca.VENCIDA),
    "PAYMENT_DELETED": (
        frozenset({SituacaoCobranca.PENDENTE, SituacaoCobranca.VENCIDA}),
        SituacaoCobranca.CANCELADA,
    ),
    "PAYMENT_REFUNDED": (frozenset({SituacaoCobranca.PAGA}), SituacaoCobranca.ESTORNADA),
}

# Campos de data do pagamento no evento, em ordem de preferência (research.md R9).
CAMPOS_DATA_PAGAMENTO = ("clientPaymentDate", "paymentDate", "confirmedDate")

# Resultados de `aplicar_evento`, para o log do webhook.
RESULTADO_APLICADO = "aplicado"
RESULTADO_IGNORADO = "ignorado"
RESULTADO_DESCONHECIDA = "desconhecida"
RESULTADO_CONFLITO = "conflito"


def calcular_divisao(valor: Decimal, percentual: int) -> tuple[Decimal, Decimal]:
    """Divide `valor` entre a pessoa profissional e a Lacrei Saúde (FR-011, research.md R5).

    A parte da pessoa profissional é `percentual`% do valor, arredondada para baixo ao centavo;
    o resto fica com a Lacrei Saúde. As duas partes somam exatamente o valor. Devolve
    `(valor_profissional, valor_lacrei)`, as duas com 2 casas.
    """
    valor_centavos = int(valor.quantize(_CENTAVO) * 100)
    parte_profissional = valor_centavos * percentual // 100
    parte_lacrei = valor_centavos - parte_profissional
    return Decimal(parte_profissional).scaleb(-2), Decimal(parte_lacrei).scaleb(-2)


def calcular_vencimento(inicio_consulta: datetime, agora: datetime) -> date:
    """Vencimento da cobrança (FR-037, research.md R12).

    `DIAS_ATE_VENCIMENTO` dias corridos depois do pedido, limitado à data da consulta e nunca
    antes do dia do pedido; as datas são as de `America/Sao_Paulo`.
    """
    hoje = timezone.localdate(agora, timezone=FUSO_VENCIMENTO)
    dia_da_consulta = timezone.localdate(inicio_consulta, timezone=FUSO_VENCIMENTO)
    vencimento = min(hoje + timedelta(days=DIAS_ATE_VENCIMENTO), dia_da_consulta)
    return max(vencimento, hoje)


def _travar_consulta(consulta_id: uuid.UUID) -> Consulta:
    """Relê a consulta com trava; inexistente → 400 do campo `consulta`.

    Sem `select_related` (armadilha 5): no PostgreSQL, `FOR UPDATE` sem `OF` travaria também a
    linha da pessoa profissional e quebraria a ordem das travas da 004.
    """
    consulta = Consulta.objects.select_for_update().filter(pk=consulta_id).first()
    if consulta is None:
        raise ValidationError({"consulta": [MENSAGEM_CONSULTA_INEXISTENTE]})
    return consulta


def _verificar_cobravel(consulta: Consulta, agora: datetime) -> ContaRecebimento:
    """Confere, nesta ordem, o que impede a cobrança (409) e devolve a conta de recebimento."""
    if consulta.situacao == SituacaoConsulta.CANCELADA:
        raise ConflictError({"consulta": [MENSAGEM_CONSULTA_CANCELADA_COBRANCA]})
    if consulta.inicio <= agora:
        raise ConflictError({"consulta": [MENSAGEM_CONSULTA_INICIADA_COBRANCA]})
    # Lida sem trava, depois da trava da consulta (armadilha 5).
    conta = ContaRecebimento.objects.filter(profissional_id=consulta.profissional_id).first()
    if conta is None:
        raise ConflictError({"consulta": [MENSAGEM_SEM_CONTA]})
    if Cobranca.objects.filter(consulta=consulta, situacao__in=SITUACOES_ATIVAS).exists():
        raise ConflictError({"consulta": [MENSAGEM_COBRANCA_ATIVA]})
    return conta


def _e_restricao_de_cobranca_ativa(erro: IntegrityError) -> bool:
    diagnostico = getattr(erro.__cause__, "diag", None)
    return getattr(diagnostico, "constraint_name", None) == RESTRICAO_COBRANCA_ATIVA


def criar_cobranca(
    dados: dict[str, Any],
    agora: datetime | None = None,
    gateway: GatewayPagamentos | None = None,
) -> Cobranca:
    """Cria a cobrança na Asaas e só então a grava (FR-001 a FR-003, FR-007, FR-009; R7).

    `dados`: `consulta` (instância ou UUID), `valor`, `forma_pagamento` e `cpf_cnpj_pagador`,
    já validados pelo serializer. O documento só é passado à porta, nunca gravado (FR-032).

    Sob a trava da consulta: 409 se cancelada, já iniciada, sem conta de recebimento ou com
    cobrança ativa (nessa ordem, sem chamar a Asaas). Depois, a porta na ordem `criar_cliente` →
    `buscar_cobranca_por_referencia` → (`cancelar_cobranca` da órfã) → `criar_cobranca`. A
    referência `"<consulta>.<n>"` é determinística: depois de um tempo esgotado, a próxima
    tentativa usa a mesma e remove a órfã. Qualquer falha da porta → `GatewayError` (502), nada
    gravado.
    """
    consulta_id = getattr(dados["consulta"], "pk", dados["consulta"])
    with transaction.atomic():
        consulta = _travar_consulta(consulta_id)
        # O relógio é lido depois da trava: a espera não conta a favor (E-018).
        agora = agora or timezone.now()
        # O prazo de 10 s da Asaas começa quando o gateway é criado: só depois da trava (E-031).
        gateway = gateway or obter_gateway()
        conta = _verificar_cobravel(consulta, agora)

        valor = dados["valor"]
        percentual = settings.PAGAMENTOS_PERCENTUAL_PROFISSIONAL
        valor_profissional, valor_lacrei = calcular_divisao(valor, percentual)
        vencimento = calcular_vencimento(consulta.inicio, agora)
        numero = Cobranca.objects.filter(consulta=consulta).count() + 1
        referencia = f"{consulta.pk}.{numero}"

        operacao = "criar_cliente"
        falha: str | None = None
        try:
            cliente_id = gateway.criar_cliente(
                consulta.nome_social_pessoa_atendida, dados["cpf_cnpj_pagador"]
            )
            operacao = "buscar_cobranca_por_referencia"
            orfa = gateway.buscar_cobranca_por_referencia(referencia)
            if orfa is not None:
                operacao = "cancelar_cobranca"
                # Já removida na Asaas: o resultado desejado já existe (R6).
                with contextlib.suppress(CobrancaRemotaInexistente):
                    gateway.cancelar_cobranca(orfa.id)
            operacao = "criar_cobranca"
            remota = gateway.criar_cobranca(
                PedidoCobranca(
                    cliente_id=cliente_id,
                    forma=dados["forma_pagamento"],
                    valor=valor,
                    vencimento=vencimento,
                    referencia=referencia,
                    carteira=conta.carteira,
                    valor_profissional=valor_profissional,
                )
            )
        except GatewayFalhou as erro:
            falha = type(erro).__name__
        if falha is not None:
            # Fora do `except`: nenhuma exceção da porta fica presa ao 502.
            logger.warning(
                "Falha ao criar cobrança na Asaas. consulta=%s operacao=%s erro=%s",
                consulta.pk,
                operacao,
                falha,
            )
            raise GatewayError()

        conflito = False
        try:
            with transaction.atomic():
                cobranca = Cobranca.objects.create(
                    consulta=consulta,
                    referencia=referencia,
                    valor=valor,
                    forma_pagamento=dados["forma_pagamento"],
                    percentual_profissional=percentual,
                    valor_profissional=valor_profissional,
                    valor_lacrei=valor_lacrei,
                    carteira_profissional=conta.carteira,
                    vencimento=vencimento,
                    link_pagamento=remota.link,
                    asaas_id=remota.id,
                    asaas_cliente_id=cliente_id,
                )
        except IntegrityError as erro:
            if not _e_restricao_de_cobranca_ativa(erro):
                raise
            conflito = True
        if conflito:
            # Segunda garantia (R7): um caminho sem a trava esbarra na restrição do banco.
            raise ConflictError({"consulta": [MENSAGEM_COBRANCA_ATIVA]})

    logger.info(
        "cobranca_criada cobranca=%s consulta=%s asaas_id=%s",
        cobranca.pk,
        consulta.pk,
        cobranca.asaas_id,
    )
    return cobranca


def _travar_cobranca(cobranca_id: uuid.UUID) -> Cobranca:
    """Relê a cobrança com trava, sem `select_related` (armadilha 5); inexistente → 404."""
    cobranca = Cobranca.objects.select_for_update().filter(pk=cobranca_id).first()
    if cobranca is None:
        raise NotFound()
    return cobranca


def cancelar_cobranca(cobranca_id: uuid.UUID, gateway: GatewayPagamentos | None = None) -> Cobranca:
    """Cancela a cobrança na Asaas e grava `cancelada` (FR-036, research.md R6).

    Trava só a linha da cobrança; a consulta não é tocada. `paga` → 409 (o estorno é no painel da
    Asaas); `cancelada` ou `estornada` → 409; nos dois casos sem chamar a Asaas. `pendente` ou
    `vencida` → remove na Asaas; se ela já não existe lá, conta como cancelada. Outra falha da
    porta → `GatewayError` (502) e nada muda.
    """
    with transaction.atomic():
        cobranca = _travar_cobranca(cobranca_id)
        # Depois da trava: a espera não consome o prazo de 10 s da Asaas (E-031).
        gateway = gateway or obter_gateway()
        if cobranca.situacao == SituacaoCobranca.PAGA:
            raise ConflictError({"non_field_errors": [MENSAGEM_CANCELAR_PAGA]})
        if cobranca.situacao in (SituacaoCobranca.CANCELADA, SituacaoCobranca.ESTORNADA):
            raise ConflictError({"non_field_errors": [MENSAGEM_JA_CANCELADA]})

        falha: str | None = None
        try:
            gateway.cancelar_cobranca(cobranca.asaas_id)
        except CobrancaRemotaInexistente:
            pass  # Já removida na Asaas (no painel): o resultado desejado já existe (R6).
        except GatewayFalhou as erro:
            falha = type(erro).__name__
        if falha is not None:
            # Fora do `except`: nenhuma exceção da porta fica presa ao 502.
            logger.warning(
                "Falha ao cancelar cobrança na Asaas. cobranca=%s operacao=%s erro=%s",
                cobranca.pk,
                "cancelar_cobranca",
                falha,
            )
            raise GatewayError()

        cobranca.situacao = SituacaoCobranca.CANCELADA
        cobranca.save(update_fields=["situacao", "atualizado_em"])
    logger.info("cobranca_cancelada cobranca=%s asaas_id=%s", cobranca.pk, cobranca.asaas_id)
    return cobranca


def _como_data(valor: date | str | None) -> date | None:
    """Data do evento: `date` (do serializer) ou texto `AAAA-MM-DD`; vazio → `None`."""
    if not valor:
        return None
    if isinstance(valor, date):
        return valor
    return date.fromisoformat(valor)


def _data_pagamento(pagamento: dict[str, Any], agora: datetime) -> date:
    """Primeira data presente na ordem de preferência; sem nenhuma, o dia do recebimento."""
    for campo in CAMPOS_DATA_PAGAMENTO:
        data = _como_data(pagamento.get(campo))
        if data is not None:
            return data
    return timezone.localdate(agora, timezone=FUSO_VENCIMENTO)


def _gravar_transicao(cobranca: Cobranca, campos: list[str]) -> bool:
    """Grava a transição; `False` se esbarra na restrição de uma cobrança ativa por consulta.

    Acontece quando uma cobrança `vencida` é paga depois que a consulta ganhou outra cobrança
    (E-030). Responder 500 faria a Asaas repetir o aviso até interromper a fila.
    """
    try:
        with transaction.atomic():
            cobranca.save(update_fields=campos)
    except IntegrityError as erro:
        if not _e_restricao_de_cobranca_ativa(erro):
            raise
        return False
    return True


def aplicar_evento(evento: dict[str, Any], agora: datetime | None = None) -> str:
    """Aplica um evento do webhook da Asaas (FR-016 a FR-018, research.md R9).

    `evento`: `event`, `payment` (`id`, `externalReference` e as datas) e `id` opcional, como o
    serializer entrega. Busca a cobrança pelo `payment.id` (`asaas_id`) e, só sem ele, pela
    `externalReference`: o evento de uma órfã removida (mesma referência, outro id) não pode
    mexer na cobrança atual. Trava só a linha da cobrança e aplica a transição de
    `TRANSICOES_WEBHOOK`; a `data_pagamento` só é gravada na transição para `paga`.

    Devolve `"aplicado"`, `"ignorado"` (tipo não tratado, transição não permitida ou repetida),
    `"desconhecida"` (nenhuma cobrança com o id ou a referência) ou `"conflito"` (`vencida` paga
    quando a consulta já tem outra cobrança ativa: a cobrança não muda e o log sai como aviso,
    E-030).
    """
    tipo = evento.get("event")
    pagamento = evento.get("payment") or {}
    asaas_id = pagamento.get("id")
    referencia = pagamento.get("externalReference")

    resultado = RESULTADO_IGNORADO
    # Para o log: "-" quando o tipo não é tratado e a cobrança nem é procurada.
    rotulo_cobranca = "-"
    if tipo in TRANSICOES_WEBHOOK:
        origens, destino = TRANSICOES_WEBHOOK[tipo]
        if asaas_id:
            filtro = {"asaas_id": asaas_id}
        elif referencia:
            filtro = {"referencia": referencia}
        else:
            filtro = None
        with transaction.atomic():
            cobranca = (
                Cobranca.objects.select_for_update().filter(**filtro).first() if filtro else None
            )
            if cobranca is None:
                resultado = rotulo_cobranca = RESULTADO_DESCONHECIDA
            else:
                rotulo_cobranca = str(cobranca.pk)
                if cobranca.situacao in origens:
                    agora = agora or timezone.now()
                    campos = ["situacao", "atualizado_em"]
                    cobranca.situacao = destino
                    if destino == SituacaoCobranca.PAGA:
                        cobranca.data_pagamento = _data_pagamento(pagamento, agora)
                        campos.append("data_pagamento")
                    if _gravar_transicao(cobranca, campos):
                        resultado = RESULTADO_APLICADO
                    else:
                        resultado = RESULTADO_CONFLITO

    # Conflito: dinheiro recebido que a API não registrou; alguém precisa estornar (E-030).
    nivel = logging.WARNING if resultado == RESULTADO_CONFLITO else logging.INFO
    logger.log(
        nivel,
        "evento_webhook evento=%s tipo=%s cobranca=%s resultado=%s",
        evento.get("id") or "-",
        tipo,
        rotulo_cobranca,
        resultado,
    )
    return resultado


def _id(valor: Any) -> Any:
    """Aceita a instância (do serializer) ou o próprio identificador."""
    return getattr(valor, "pk", valor)


def _tem_conta(profissional_id: uuid.UUID) -> bool:
    return ContaRecebimento.objects.filter(profissional_id=profissional_id).exists()


def cadastrar_conta(dados: dict[str, Any]) -> ContaRecebimento:
    """Cadastra a conta de recebimento de uma pessoa profissional ativa (FR-033, FR-034; R11).

    `dados`: `profissional` (instância ou UUID) e `carteira`. Inexistente ou inativa → 400 (a
    mesma mensagem da 004); já tem conta → 409. Dois pedidos simultâneos podem passar juntos pela
    verificação; o banco recusa o segundo e a violação vira o mesmo 409.
    """
    profissional_id = _id(dados["profissional"])
    if not Profissional.objects.filter(pk=profissional_id, ativo=True).exists():
        raise ValidationError({"profissional": [MENSAGEM_PROFISSIONAL_INVALIDO]})
    if _tem_conta(profissional_id):
        raise ConflictError({"profissional": [MENSAGEM_CONTA_REPETIDA]})
    conta: ContaRecebimento | None = None
    try:
        with transaction.atomic():
            conta = ContaRecebimento.objects.create(
                profissional_id=profissional_id, carteira=dados["carteira"]
            )
    except IntegrityError as erro:
        # A única restrição única além da chave primária é a do `profissional` (OneToOne).
        if not isinstance(erro.__cause__, erros_do_banco.UniqueViolation):
            raise
    if conta is None:
        # Fora do `except`: a exceção do banco não fica presa ao 409.
        raise ConflictError({"profissional": [MENSAGEM_CONTA_REPETIDA]})
    return conta


def alterar_conta(conta: ContaRecebimento, dados: dict[str, Any]) -> ContaRecebimento:
    """Altera a carteira de uma conta (PUT ou PATCH; FR-034, R11).

    Só `carteira` muda. `profissional` enviado igual ao atual é aceito; diferente → 400. A conta
    de uma pessoa profissional que ficou inativa continua alterável. Cobranças já criadas guardam
    a carteira usada (FR-006): a troca vale só para as novas.
    """
    if "profissional" in dados and _id(dados["profissional"]) != conta.profissional_id:
        raise ValidationError({"profissional": [MENSAGEM_PROFISSIONAL_IMUTAVEL]})
    if "carteira" in dados:
        conta.carteira = dados["carteira"]
        conta.save(update_fields=["carteira", "atualizado_em"])
    return conta
