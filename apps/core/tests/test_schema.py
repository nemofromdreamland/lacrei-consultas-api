"""Schema OpenAPI gerado do código (spec 005, FR-021 a FR-028, SC-001, contracts/openapi.md).

O schema é gerado em memória uma vez por classe, como faz a rota /api/v1/schema/. Uma rota nova
sem documentação, uma operação protegida sem 401 ou um erro fora do envelope reprovam aqui.
"""

import json
import re
from collections.abc import Iterator
from typing import Any

from django.urls import URLPattern, URLResolver, get_resolver
from drf_spectacular.generators import SchemaGenerator
from rest_framework.test import APITestCase

from apps.consultas.filtros import FiltrosConsultasSerializer
from apps.consultas.services import (
    MENSAGEM_CONSULTA_CANCELADA,
    MENSAGEM_CONSULTA_INICIADA,
    MENSAGEM_EXCLUSAO_COM_CONSULTA,
    MENSAGEM_HORARIO_OCUPADO,
)
from apps.core.exceptions import MENSAGENS
from apps.core.parametros import MENSAGEM_PARAMETRO_REPETIDO
from apps.pagamentos.filtros import FiltrosCobrancasSerializer
from apps.pagamentos.services import (
    MENSAGEM_CANCELAR_PAGA,
    MENSAGEM_COBRANCA_ATIVA,
    MENSAGEM_CONSULTA_CANCELADA_COBRANCA,
    MENSAGEM_CONSULTA_INICIADA_COBRANCA,
    MENSAGEM_CONTA_REPETIDA,
    MENSAGEM_JA_CANCELADA,
    MENSAGEM_SEM_CONTA,
)
from apps.profissionais.filtros import FiltrosProfissionaisSerializer
from apps.profissionais.services import MENSAGEM_EMAIL_EM_USO, MENSAGEM_REGISTRO_EM_USO

PREFIXO = "api/v1/"
ROTAS_FORA_DO_SCHEMA = {"schema", "docs"}
METODOS_HTTP = ("get", "post", "put", "patch", "delete")
REF_ENVELOPE = "#/components/schemas/ErroEnvelope"
REF_SAUDE = "#/components/schemas/Saude"
JWT = re.compile(r"[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def _rotas(padroes, prefixo: str = "") -> Iterator[tuple[str, URLPattern]]:
    for padrao in padroes:
        caminho = prefixo + str(padrao.pattern)
        if isinstance(padrao, URLResolver):
            yield from _rotas(padrao.url_patterns, caminho)
        elif isinstance(padrao, URLPattern):
            yield caminho, padrao


def _caminho_do_schema(rota: str) -> str:
    """`api/v1/^profissionais/(?P<pk>[^/.]+)/$` → `/api/v1/profissionais/{id}/`."""
    caminho = rota.replace("^", "").replace("$", "")
    caminho = re.sub(r"\(\?P<(\w+)>[^)]*\)", r"{\1}", caminho)
    caminho = re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", caminho)
    return "/" + caminho.replace("{pk}", "{id}")


def _metodos_da_view(padrao: URLPattern) -> set[str]:
    """Métodos que a rota atende, sem HEAD e OPTIONS (o DRF aceita em toda rota)."""
    acoes = getattr(padrao.callback, "actions", None)
    if acoes:
        # O DRF acrescenta "head" a este mapa na primeira requisição à rota.
        return {m for m in acoes if m in METODOS_HTTP}
    view = padrao.callback.cls
    return {m for m in METODOS_HTTP if m in view.http_method_names and hasattr(view, m)}


def _operacoes(schema: dict) -> Iterator[tuple[str, str, dict]]:
    for caminho, operacoes in schema["paths"].items():
        for metodo, operacao in operacoes.items():
            if metodo in METODOS_HTTP:
                yield caminho, metodo, operacao


def _ref(resposta: dict) -> str | None:
    return resposta.get("content", {}).get("application/json", {}).get("schema", {}).get("$ref")


def _exemplos(no: Any) -> Iterator[Any]:
    if isinstance(no, dict):
        for chave, valor in no.items():
            if chave == "examples" and isinstance(valor, dict):
                yield from (exemplo.get("value") for exemplo in valor.values())
            else:
                yield from _exemplos(valor)
    elif isinstance(no, list):
        for item in no:
            yield from _exemplos(item)


class SchemaMixin:
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.schema = SchemaGenerator().get_schema(request=None, public=True)

    def operacao(self, caminho: str, metodo: str) -> dict:
        return self.schema["paths"][caminho][metodo]

    def codes_dos_exemplos(self, resposta: dict) -> set[str]:
        return {exemplo["error"]["code"] for exemplo in _exemplos(resposta)}

    def details_dos_exemplos(self, resposta: dict) -> list[dict]:
        return [exemplo["error"]["details"] for exemplo in _exemplos(resposta)]

    def assertListaDescreveFiltrosOrdemEPaginacao(self, caminho, filtros, componente):
        operacao = self.operacao(caminho, "get")
        nomes = {parametro["name"] for parametro in operacao["parameters"]}
        self.assertEqual(nomes, set(filtros().fields) | {"page", "page_size"})
        self.assertEqual(_ref(operacao["responses"]["200"]), f"#/components/schemas/{componente}")
        pagina = self.schema["components"]["schemas"][componente]["properties"]
        self.assertTrue({"count", "next", "previous", "results"} <= set(pagina))

    def assertDescreve400DeParametroRepetido(self, caminho):
        resposta = self.operacao(caminho, "get")["responses"]["400"]
        self.assertEqual(_ref(resposta), REF_ENVELOPE)
        repetidos = [
            details
            for details in self.details_dos_exemplos(resposta)
            if list(details.values()) == [[MENSAGEM_PARAMETRO_REPETIDO]]
        ]
        self.assertEqual(len(repetidos), 1)

    def assertDescreveOs409(self, esperados: dict[tuple[str, str], list[dict]]):
        for (caminho, metodo), details in esperados.items():
            with self.subTest(operacao=f"{metodo.upper()} {caminho}"):
                resposta = self.operacao(caminho, metodo)["responses"]["409"]
                self.assertEqual(_ref(resposta), REF_ENVELOPE)
                self.assertEqual(self.codes_dos_exemplos(resposta), {"conflict"})
                self.assertCountEqual(self.details_dos_exemplos(resposta), details)


class SchemaTests(SchemaMixin, APITestCase):
    def test_toda_rota_da_api_aparece_no_schema_com_os_mesmos_metodos(self):
        rotas = [
            (rota, padrao)
            for rota, padrao in _rotas(get_resolver().url_patterns)
            if rota.startswith(PREFIXO) and padrao.name not in ROTAS_FORA_DO_SCHEMA
        ]
        self.assertGreaterEqual(len(rotas), 7)
        for rota, padrao in rotas:
            caminho = _caminho_do_schema(rota)
            with self.subTest(rota=caminho):
                self.assertIn(caminho, self.schema["paths"])
                documentados = {m for m in self.schema["paths"][caminho] if m in METODOS_HTTP}
                self.assertEqual(documentados, _metodos_da_view(padrao))

    def test_toda_operacao_protegida_declara_401_no_envelope(self):
        protegidas = [(c, m, o) for c, m, o in _operacoes(self.schema) if o.get("security")]
        self.assertEqual(len(protegidas), 21)
        for caminho, metodo, operacao in protegidas:
            with self.subTest(operacao=f"{metodo.upper()} {caminho}"):
                self.assertEqual(_ref(operacao["responses"]["401"]), REF_ENVELOPE)

    def test_toda_operacao_declara_500_no_envelope(self):
        for caminho, metodo, operacao in _operacoes(self.schema):
            with self.subTest(operacao=f"{metodo.upper()} {caminho}"):
                self.assertEqual(_ref(operacao["responses"]["500"]), REF_ENVELOPE)

    def test_toda_resposta_de_erro_usa_o_envelope_exceto_o_503_do_health(self):
        for caminho, metodo, operacao in _operacoes(self.schema):
            for status, resposta in operacao["responses"].items():
                if int(status) < 400 or (caminho, status) == ("/api/v1/health/", "503"):
                    continue
                with self.subTest(operacao=f"{metodo.upper()} {caminho}", status=status):
                    self.assertEqual(_ref(resposta), REF_ENVELOPE)

    def test_codes_do_envelope_sao_exatamente_os_de_mensagens(self):
        code = self.schema["components"]["schemas"]["Erro"]["properties"]["code"]
        # Com descrição, o gerador põe a referência dentro de allOf.
        ref = code.get("$ref") or code["allOf"][0]["$ref"]
        enum = self.schema["components"]["schemas"][ref.rsplit("/", 1)[1]]["enum"]
        self.assertEqual(set(enum), set(MENSAGENS))

    def test_health_tem_200_e_503_com_o_corpo_de_saude_e_sem_seguranca(self):
        operacao = self.operacao("/api/v1/health/", "get")
        self.assertFalse(operacao.get("security"))
        self.assertEqual(_ref(operacao["responses"]["200"]), REF_SAUDE)
        self.assertEqual(_ref(operacao["responses"]["503"]), REF_SAUDE)
        exemplo = next(_exemplos(operacao["responses"]["503"]))
        self.assertEqual(exemplo["database"], "unavailable")

    def test_rotas_de_token_sem_seguranca_com_400_401_e_429(self):
        esperados = {
            "/api/v1/auth/token/": {"authentication_failed"},
            "/api/v1/auth/token/refresh/": {"token_not_valid", "authentication_failed"},
        }
        for caminho, codes in esperados.items():
            with self.subTest(rota=caminho):
                operacao = self.operacao(caminho, "post")
                self.assertFalse(operacao.get("security"))
                for status in ("400", "401", "429"):
                    self.assertEqual(_ref(operacao["responses"][status]), REF_ENVELOPE)
                self.assertEqual(self.codes_dos_exemplos(operacao["responses"]["401"]), codes)

    def test_rotas_protegidas_usam_o_esquema_bearer_jwt(self):
        self.assertEqual(
            self.schema["components"]["securitySchemes"]["jwtAuth"],
            {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"},
        )
        for caminho, metodo, operacao in _operacoes(self.schema):
            if operacao.get("security"):
                with self.subTest(operacao=f"{metodo.upper()} {caminho}"):
                    self.assertEqual(operacao["security"], [{"jwtAuth": []}])

    def test_titulo_e_descricao_em_portugues_citam_o_405_no_envelope(self):
        info = self.schema["info"]
        self.assertEqual(info["title"], "API de Consultas · Lacrei Saúde")
        self.assertIn("pessoas profissionais", info["description"])
        self.assertIn("405 `method_not_allowed`", info["description"])
        self.assertIn("envelope", info["description"])

    def test_exemplos_nao_trazem_token_nem_email_real(self):
        exemplos = list(_exemplos(self.schema))
        self.assertTrue(exemplos)
        texto = json.dumps(exemplos, ensure_ascii=False)
        self.assertIsNone(JWT.search(texto))
        for email in EMAIL.findall(texto):
            with self.subTest(email=email):
                self.assertTrue(email.endswith("@exemplo.org"))


class SchemaDeProfissionaisTests(SchemaMixin, APITestCase):
    LISTA = "/api/v1/profissionais/"
    ITEM = "/api/v1/profissionais/{id}/"

    def test_lista_de_profissionais_descreve_filtros_ordem_e_paginacao(self):
        self.assertListaDescreveFiltrosOrdemEPaginacao(
            self.LISTA, FiltrosProfissionaisSerializer, "PaginatedProfissionalList"
        )

    def test_lista_de_profissionais_descreve_o_400_de_parametro_repetido(self):
        self.assertDescreve400DeParametroRepetido(self.LISTA)

    def test_rotas_de_profissionais_descrevem_os_motivos_do_409(self):
        unicidade = [
            {"email": [MENSAGEM_EMAIL_EM_USO]},
            {"registro_profissional": [MENSAGEM_REGISTRO_EM_USO]},
        ]
        self.assertDescreveOs409(
            {
                (self.LISTA, "post"): unicidade,
                (self.ITEM, "put"): unicidade,
                (self.ITEM, "patch"): unicidade,
                (self.ITEM, "delete"): [{"non_field_errors": [MENSAGEM_EXCLUSAO_COM_CONSULTA]}],
            }
        )


class SchemaDeConsultasTests(SchemaMixin, APITestCase):
    LISTA = "/api/v1/consultas/"
    ITEM = "/api/v1/consultas/{id}/"

    def test_lista_de_consultas_descreve_filtros_ordem_e_paginacao(self):
        self.assertListaDescreveFiltrosOrdemEPaginacao(
            self.LISTA, FiltrosConsultasSerializer, "PaginatedConsultaList"
        )

    def test_lista_de_consultas_descreve_o_400_de_parametro_repetido(self):
        self.assertDescreve400DeParametroRepetido(self.LISTA)

    def test_rotas_de_consultas_descrevem_os_motivos_do_409(self):
        horario = {"inicio": [MENSAGEM_HORARIO_OCUPADO]}
        iniciada = {"non_field_errors": [MENSAGEM_CONSULTA_INICIADA]}
        cancelada = {"non_field_errors": [MENSAGEM_CONSULTA_CANCELADA]}
        self.assertDescreveOs409(
            {
                (self.LISTA, "post"): [horario],
                (self.ITEM, "put"): [horario, iniciada, cancelada],
                (self.ITEM, "patch"): [horario, iniciada, cancelada],
                (self.ITEM, "delete"): [iniciada, cancelada],
            }
        )


class SchemaDePagamentosTests(SchemaMixin, APITestCase):
    COBRANCAS = "/api/v1/cobrancas/"
    COBRANCA = "/api/v1/cobrancas/{id}/"
    CONTAS = "/api/v1/contas-recebimento/"
    WEBHOOK = "/api/v1/webhooks/asaas/"

    def test_rotas_de_cobrancas_descrevem_os_motivos_do_409(self):
        self.assertDescreveOs409(
            {
                (self.COBRANCAS, "post"): [
                    {"consulta": [MENSAGEM_CONSULTA_CANCELADA_COBRANCA]},
                    {"consulta": [MENSAGEM_CONSULTA_INICIADA_COBRANCA]},
                    {"consulta": [MENSAGEM_SEM_CONTA]},
                    {"consulta": [MENSAGEM_COBRANCA_ATIVA]},
                ],
                (self.COBRANCA, "delete"): [
                    {"non_field_errors": [MENSAGEM_CANCELAR_PAGA]},
                    {"non_field_errors": [MENSAGEM_JA_CANCELADA]},
                ],
            }
        )

    def test_rotas_de_contas_descrevem_o_409(self):
        self.assertDescreveOs409(
            {(self.CONTAS, "post"): [{"profissional": [MENSAGEM_CONTA_REPETIDA]}]}
        )

    def test_criar_e_cancelar_cobranca_declaram_502_no_envelope(self):
        for caminho, metodo in ((self.COBRANCAS, "post"), (self.COBRANCA, "delete")):
            with self.subTest(operacao=f"{metodo.upper()} {caminho}"):
                resposta = self.operacao(caminho, metodo)["responses"]["502"]
                self.assertEqual(_ref(resposta), REF_ENVELOPE)
                self.assertEqual(self.codes_dos_exemplos(resposta), {"payment_gateway_error"})
                self.assertEqual(self.details_dos_exemplos(resposta), [None])

    def test_lista_de_cobrancas_descreve_filtros_ordem_e_paginacao(self):
        self.assertListaDescreveFiltrosOrdemEPaginacao(
            self.COBRANCAS, FiltrosCobrancasSerializer, "PaginatedCobrancaList"
        )
        self.assertDescreve400DeParametroRepetido(self.COBRANCAS)
        self.assertIn("mais recente", self.operacao(self.COBRANCAS, "get")["description"])

    def test_webhook_sem_seguranca_com_cabecalho_do_token_obrigatorio(self):
        operacao = self.operacao(self.WEBHOOK, "post")
        self.assertFalse(operacao.get("security"))
        cabecalhos = [p for p in operacao["parameters"] if p["in"] == "header"]
        self.assertEqual([p["name"] for p in cabecalhos], ["asaas-access-token"])
        self.assertTrue(cabecalhos[0]["required"])
        resposta = operacao["responses"]["401"]
        self.assertEqual(_ref(resposta), REF_ENVELOPE)
        self.assertEqual(self.codes_dos_exemplos(resposta), {"authentication_failed"})

    def test_pedido_de_cobranca_documenta_cpf_cnpj_so_de_escrita(self):
        componentes = self.schema["components"]["schemas"]
        corpo = self.operacao(self.COBRANCAS, "post")["requestBody"]["content"]["application/json"]
        pedido = componentes[corpo["schema"]["$ref"].rsplit("/", 1)[1]]
        self.assertTrue(pedido["properties"]["cpf_cnpj_pagador"]["writeOnly"])
        self.assertIn("cpf_cnpj_pagador", pedido["required"])
        self.assertNotIn("cpf_cnpj_pagador", componentes["Cobranca"]["properties"])
        # O exemplo do pedido traz o documento; nenhum exemplo de resposta o devolve.
        self.assertTrue(all("cpf_cnpj_pagador" in valor for valor in _exemplos(corpo)))
        for caminho, metodo in ((self.COBRANCAS, "post"), (self.COBRANCA, "get")):
            respostas = self.operacao(caminho, metodo)["responses"]
            sucesso = respostas.get("201") or respostas["200"]
            exemplos = list(_exemplos(sucesso))
            self.assertTrue(exemplos)
            for valor in exemplos:
                self.assertNotIn("cpf_cnpj_pagador", valor)

    def test_descricao_cita_o_webhook_entre_as_rotas_sem_token_de_acesso(self):
        descricao = self.schema["info"]["description"]
        frase = next(frase for frase in descricao.split(". ") if "dispensam" in frase)
        for rota in ("health", "rotas de token", "esta documentação", "webhook da Asaas"):
            self.assertIn(rota, frase)
        self.assertIn("`asaas-access-token`", descricao)
        self.assertIn("**Pagamentos**", descricao)
        self.assertIn("502 `payment_gateway_error`", descricao)
