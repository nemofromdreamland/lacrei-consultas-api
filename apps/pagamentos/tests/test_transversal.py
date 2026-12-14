"""Garantias transversais dos pagamentos (FR-022, FR-027, FR-028; SC-002, SC-007, SC-009, SC-010).

Sem rede (R14), sem CPF/CNPJ guardado, devolvido ou registrado, sem chave, token ou link nos
logs, logs em JSON com `request_id`, e as rotas das specs 001 a 004 iguais. Chaves e tokens são
fictícios; o banco é lido só pelo ORM.
"""

import io
import json
import os
import re
import shutil
import socket
import subprocess
import urllib.error
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase, override_settings
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.test import APITestCase

from apps.consultas.tests.utils import URL_LISTA, amanha_as, consulta_no_banco, dados_validos
from apps.core.tests.utils import capturar_logs
from apps.pagamentos.constants import ASAAS_URL_SANDBOX
from apps.pagamentos.gateway import obter_gateway
from apps.pagamentos.gateway.mock import GatewayMock
from apps.pagamentos.gateway.porta import GatewayIndisponivel, GatewayTempoEsgotado
from apps.pagamentos.models import Cobranca, ContaRecebimento
from apps.pagamentos.tests.utils import (
    CARTEIRA_TESTE,
    CNPJS_VALIDOS,
    CPFS_VALIDOS,
    TOKEN_WEBHOOK_TESTE,
    URL_COBRANCAS,
    URL_CONTAS,
    URL_WEBHOOK,
    ClienteAutenticadoMixin,
    conta_no_banco,
    dados_cobranca,
    evento,
    url_cobranca,
)
from apps.profissionais.tests.utils import criar_no_banco

URLOPEN = "apps.pagamentos.gateway.asaas.urllib.request.urlopen"
METODOS_HTTP = ("get", "post", "put", "patch", "delete")

# Os quatro documentos dos testes, sem e com pontuação: nenhum pode sair em nenhuma das saídas.
DOCUMENTOS = (*CPFS_VALIDOS, *CNPJS_VALIDOS)

TOKEN_FICTICIO = "token-ficticio-do-webhook-" + "z" * 24
CHAVE_FICTICIA = "chave-ficticia-do-sandbox-" + "w" * 24

# Rotas das specs 001 a 004 (nome → métodos), escritas à mão: a 006 não pode mudar nenhuma.
ROTAS_ANTERIORES = {
    "schema": ["GET"],
    "docs": ["GET"],
    "health": ["GET"],
    "token_obter": ["POST"],
    "token_renovar": ["POST"],
    "profissional-list": ["GET", "POST"],
    "profissional-detail": ["DELETE", "GET", "PATCH", "PUT"],
    "consulta-list": ["GET", "POST"],
    "consulta-detail": ["DELETE", "GET", "PATCH", "PUT"],
}

# Padrões de segredo real no repositório (SC-007), montados em partes para este arquivo não
# casar com a própria busca. Chave da Asaas: o prefixo seguido de 8 ou mais caracteres de chave;
# só vale se for fictícia (tem "ficticia" no texto). `...` e `<...>` não casam.
PREFIXO_CHAVE = "$" + "aact_"
CHAVE_NO_TEXTO = re.compile(re.escape(PREFIXO_CHAVE) + r"[A-Za-z0-9_+/=\-]{8,}")
# Cabeçalho do webhook seguido de um valor (8 ou mais caracteres de token, sem `$` nem `<`).
TOKEN_NO_TEXTO = re.compile("asaas-access-token" + r":\s*[A-Za-z0-9_.~+/=\-]{8,}", re.IGNORECASE)
# Variável da chave com valor, fora dos testes; aspas tiradas, só vazio, `...`, `<...>` ou valor
# fictício (com "ficticia", como nas tarefas que descrevem os testes) são aceitos.
VARIAVEL_DA_CHAVE = re.compile("ASAAS_API_KEY" + r"""=('[^'\n]*'|"[^"\n]*"|[^\s`'"]*)""")


def _desligar_rede(*_args, **_kwargs):
    raise OSError("Rede desligada nos testes (FR-022).")


def _textos_das_tabelas() -> str:
    """Todas as colunas de todas as linhas das tabelas de pagamentos, lidas pelo ORM."""
    partes = []
    for modelo in (ContaRecebimento, Cobranca):
        colunas = [campo.attname for campo in modelo._meta.fields]
        for linha in modelo.objects.values_list(*colunas):
            partes.extend(str(valor) for valor in linha)
    return "\n".join(partes)


def _e_teste(caminho: str) -> bool:
    return "/tests/" in f"/{caminho}" or Path(caminho).name.startswith("test_")


def _arquivos_versionados() -> list[str]:
    git = shutil.which("git")
    if git is None:
        raise AssertionError("O git é necessário para conferir os arquivos versionados.")
    # S603: argumentos fixos, sem texto vindo de fora; o caminho do git vem do shutil.which.
    saida = subprocess.run(  # noqa: S603
        [git, "ls-files", "-z"],
        cwd=settings.BASE_DIR,
        capture_output=True,
        check=True,
    )
    return [nome for nome in saida.stdout.decode("utf-8").split("\0") if nome]


class SemRedeTests(ClienteAutenticadoMixin, APITestCase):
    """O ciclo inteiro com o socket desligado: qualquer tentativa de rede falharia (SC-002)."""

    def setUp(self):
        super().setUp()
        self.guardas = []
        for alvo, nome in (
            (socket, "create_connection"),
            (socket, "getaddrinfo"),
            (socket.socket, "connect"),
        ):
            guarda = mock.patch.object(alvo, nome, side_effect=_desligar_rede)
            self.guardas.append(guarda.start())
            self.addCleanup(guarda.stop)

    def test_ciclo_completo_sem_rede(self):
        profissional = criar_no_banco()
        resposta = self.client.post(
            URL_CONTAS,
            {"profissional": str(profissional.pk), "carteira": str(CARTEIRA_TESTE)},
            format="json",
        )
        self.assertEqual(resposta.status_code, 201)
        consulta = consulta_no_banco(profissional)

        criada = self.client.post(URL_COBRANCAS, dados_cobranca(consulta), format="json")
        self.assertEqual(criada.status_code, 201)
        paga = evento("PAYMENT_RECEIVED", criada.json()["asaas_id"])
        resposta = self.client.post(
            URL_WEBHOOK, paga, format="json", HTTP_ASAAS_ACCESS_TOKEN=TOKEN_WEBHOOK_TESTE
        )
        self.assertEqual(resposta.status_code, 200)
        lista = self.client.get(URL_COBRANCAS)
        self.assertEqual([item["situacao"] for item in lista.json()["results"]], ["paga"])

        nova_consulta = self.client.post(
            URL_LISTA,
            dados_validos(profissional, inicio=amanha_as(15, dias=2).isoformat()),
            format="json",
        )
        self.assertEqual(nova_consulta.status_code, 201)
        consulta_id = nova_consulta.json()["id"]
        segunda = self.client.post(
            URL_COBRANCAS, {**dados_cobranca(consulta), "consulta": consulta_id}, format="json"
        )
        self.assertEqual(segunda.status_code, 201)
        cancelada = self.client.delete(url_cobranca(segunda.json()["id"]))
        self.assertEqual(cancelada.status_code, 204)

        situacoes = Cobranca.objects.order_by("criado_em").values_list("situacao", flat=True)
        self.assertEqual(list(situacoes), ["paga", "cancelada"])
        for guarda in self.guardas:
            guarda.assert_not_called()

    def test_obter_gateway_e_o_mock_mesmo_com_sandbox_no_ambiente(self):
        with mock.patch.dict(os.environ, {"ASAAS_AMBIENTE": "sandbox"}):
            self.assertIsInstance(obter_gateway(), GatewayMock)


class DocumentoNuncaSaiTests(ClienteAutenticadoMixin, APITestCase):
    def test_documento_nao_fica_no_banco_na_resposta_nem_no_log(self):
        profissional = criar_no_banco()
        conta_no_banco(profissional)
        respostas = []
        captura = capturar_logs(self, "django", "django.request")
        with self.assertLogs("api", "DEBUG") as logs:
            cobrancas = []
            for hora, documento in enumerate(DOCUMENTOS, start=8):
                consulta = consulta_no_banco(profissional, inicio=amanha_as(hora))
                corpo = dados_cobranca(consulta, cpf_cnpj_pagador=documento)
                criada = self.client.post(URL_COBRANCAS, corpo, format="json")
                self.assertEqual(criada.status_code, 201)
                respostas.append(criada)
                cobrancas.append((consulta, criada.json()["id"]))
                respostas.append(self.client.get(url_cobranca(criada.json()["id"])))
            respostas.append(self.client.get(URL_COBRANCAS))

            consulta, _ = cobrancas[0]
            # Erro de validação de outro campo, com o documento válido no corpo.
            invalida = dados_cobranca(consulta, valor="abc", cpf_cnpj_pagador=DOCUMENTOS[1])
            respostas.append(self.client.post(URL_COBRANCAS, invalida, format="json"))
            # 409: a consulta já tem cobrança pendente.
            repetida = dados_cobranca(consulta, cpf_cnpj_pagador=DOCUMENTOS[3])
            respostas.append(self.client.post(URL_COBRANCAS, repetida, format="json"))
            # 502: a Asaas falha depois de receber o documento.
            sem_cobranca = consulta_no_banco(profissional, inicio=amanha_as(16))
            with mock.patch.object(
                GatewayMock, "criar_cobranca", side_effect=GatewayIndisponivel()
            ):
                respostas.append(
                    self.client.post(
                        URL_COBRANCAS,
                        dados_cobranca(sem_cobranca, cpf_cnpj_pagador=DOCUMENTOS[2]),
                        format="json",
                    )
                )

        self.assertEqual([resposta.status_code for resposta in respostas[-3:]], [400, 409, 502])
        saidas = {
            "banco": _textos_das_tabelas(),
            "respostas": "\n".join(resposta.content.decode("utf-8") for resposta in respostas),
            "logs": "\n".join(logs.output) + "\n" + captura.texto,
        }
        self.assertIn("cobranca_criada", saidas["logs"])
        for saida, texto in saidas.items():
            for documento in DOCUMENTOS:
                with self.subTest(saida=saida, documento=documento):
                    self.assertNotIn(documento, texto)


@override_settings(ASAAS_WEBHOOK_TOKEN=TOKEN_FICTICIO, ASAAS_API_KEY=CHAVE_FICTICIA)
class SegredosNosLogsTests(ClienteAutenticadoMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.profissional = criar_no_banco()
        conta_no_banco(self.profissional)
        self.horas = iter(range(8, 20))

    def cobrar(self):
        consulta = consulta_no_banco(self.profissional, inicio=amanha_as(next(self.horas)))
        return self.client.post(URL_COBRANCAS, dados_cobranca(consulta), format="json")

    def webhook(self, corpo, token):
        return self.client.post(URL_WEBHOOK, corpo, format="json", HTTP_ASAAS_ACCESS_TOKEN=token)

    def test_logs_nao_tem_chave_token_link_nem_url_da_asaas(self):
        captura = capturar_logs(self, "django", "django.request")
        # Erro do sandbox com o endereço, a chave e um corpo no texto, como a Asaas devolveria.
        erro_do_sandbox = urllib.error.HTTPError(
            f"{ASAAS_URL_SANDBOX}/customers",
            401,
            f"Unauthorized {CHAVE_FICTICIA}",
            None,
            io.BytesIO(json.dumps({"access_token": CHAVE_FICTICIA}).encode("utf-8")),
        )
        with self.assertLogs("api", "DEBUG") as logs:
            criada = self.cobrar()
            self.assertEqual(criada.status_code, 201)
            link = criada.json()["link_pagamento"]
            self.assertEqual(self.client.get(url_cobranca(criada.json()["id"])).status_code, 200)
            paga = evento("PAYMENT_RECEIVED", criada.json()["asaas_id"])
            self.assertEqual(self.webhook(paga, TOKEN_FICTICIO).status_code, 200)
            self.assertEqual(self.webhook(paga, TOKEN_WEBHOOK_TESTE).status_code, 401)

            for metodo, falha in (
                ("criar_cobranca", GatewayIndisponivel()),
                ("criar_cliente", GatewayTempoEsgotado()),
            ):
                with mock.patch.object(GatewayMock, metodo, side_effect=falha):
                    self.assertEqual(self.cobrar().status_code, 502)
            with (
                override_settings(ASAAS_AMBIENTE="sandbox"),
                mock.patch(URLOPEN, side_effect=erro_do_sandbox),
            ):
                self.assertEqual(self.cobrar().status_code, 502)

            pendente = self.cobrar()
            self.assertEqual(pendente.status_code, 201)
            cancelada = self.client.delete(url_cobranca(pendente.json()["id"]))
            self.assertEqual(cancelada.status_code, 204)

        texto = "\n".join(logs.output) + "\n" + captura.texto
        for esperado in ("cobranca_criada", "evento_webhook", "cobranca_cancelada", "operacao="):
            self.assertIn(esperado, texto)
        proibidos = (
            TOKEN_FICTICIO,
            TOKEN_WEBHOOK_TESTE,
            CHAVE_FICTICIA,
            link,
            "pagamento.mock.invalid",
            "asaas.com",
            "cus_",
        )
        for proibido in proibidos:
            with self.subTest(proibido=proibido[:12]):
                self.assertNotIn(proibido, texto)

    def test_logs_de_pagamento_saem_em_json_com_request_id(self):
        captura = capturar_logs(self, "api.pagamentos")
        criada = self.cobrar()
        paga = evento("PAYMENT_RECEIVED", criada.json()["asaas_id"])
        recebido = self.webhook(paga, TOKEN_FICTICIO)

        registros = captura.do_logger("api.pagamentos")
        self.assertEqual(len(registros), len(captura.linhas))
        por_mensagem = {registro["message"].split(" ", 1)[0]: registro for registro in registros}
        self.assertEqual(por_mensagem["cobranca_criada"]["request_id"], criada["X-Request-ID"])
        self.assertEqual(por_mensagem["evento_webhook"]["request_id"], recebido["X-Request-ID"])
        for registro in registros:
            self.assertEqual(
                set(registro), {"timestamp", "level", "logger", "message", "request_id"}
            )


class RepositorioTests(SimpleTestCase):
    def test_repositorio_nao_versiona_chave_nem_token_reais(self):
        raiz = Path(settings.BASE_DIR)
        achados = []
        for nome in _arquivos_versionados():
            try:
                texto = (raiz / nome).read_text(encoding="utf-8")
            except (UnicodeDecodeError, FileNotFoundError):
                continue  # binário, ou apagado na árvore e ainda não no índice
            for chave in CHAVE_NO_TEXTO.findall(texto):
                if "ficticia" not in chave:
                    achados.append(f"{nome}: chave da Asaas")
            if TOKEN_NO_TEXTO.search(texto):
                achados.append(f"{nome}: token do webhook")
            if not _e_teste(nome):
                for valor in VARIAVEL_DA_CHAVE.findall(texto):
                    sem_aspas = valor.strip("'\"")
                    placeholder = sem_aspas.startswith("<") and sem_aspas.endswith(">")
                    ficticio = "ficticia" in sem_aspas
                    if sem_aspas not in ("", "...") and not placeholder and not ficticio:
                        achados.append(f"{nome}: valor de ASAAS_API_KEY")
        self.assertEqual(achados, [])


class RotasAnterioresTests(SimpleTestCase):
    def test_nenhuma_rota_das_specs_001_a_004_mudou(self):
        def percorrer(padroes):
            for padrao in padroes:
                if isinstance(padrao, URLResolver):
                    yield from percorrer(padrao.url_patterns)
                elif isinstance(padrao, URLPattern):
                    yield padrao

        rotas = {}
        for padrao in percorrer(get_resolver().url_patterns):
            visao = padrao.callback
            if visao.__module__.startswith("apps.pagamentos"):
                continue
            # O DRF acrescenta "head" ao mapa de ações na primeira requisição à rota; HEAD e
            # OPTIONS ficam de fora, como em apps/core/tests/test_schema.py.
            acoes = getattr(visao, "actions", None)
            if acoes:
                metodos = [metodo for metodo in acoes if metodo in METODOS_HTTP]
            else:
                metodos = [m for m in METODOS_HTTP if hasattr(visao.cls, m)]
                metodos = [m for m in metodos if m in visao.cls.http_method_names]
            rotas[padrao.name] = sorted(metodo.upper() for metodo in metodos)

        self.assertEqual(rotas, ROTAS_ANTERIORES)
