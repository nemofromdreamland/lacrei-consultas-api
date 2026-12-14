"""Obter, renovar e usar tokens JWT (FR-001 a FR-006, FR-017, FR-023)."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import URLPattern, URLResolver, get_resolver
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from apps.core.tests.utils import EnvelopeAssertionsMixin, capturar_logs

URL_OBTER = "/api/v1/auth/token/"
URL_RENOVAR = "/api/v1/auth/token/refresh/"
URL_PROTEGIDA = "/api/v1/protegida/"
WWW_AUTHENTICATE = 'Bearer realm="api"'
# Exceções da P3: health, token, documentação da API (schema e Swagger UI, spec 005) e o webhook
# da Asaas, que tem token próprio no cabeçalho asaas-access-token (spec 006).
ROTAS_PUBLICAS = {"health", "token_obter", "token_renovar", "schema", "docs", "webhook_asaas"}
SENHA = "senha-de-teste-1234"

User = get_user_model()


def adulterar(token: str) -> str:
    """Troca a assinatura do JWT por outra do mesmo tamanho."""
    cabecalho, conteudo, assinatura = token.split(".")
    trocada = "".join("A" if c != "A" else "B" for c in assinatura)
    return f"{cabecalho}.{conteudo}.{trocada}"


class AutenticacaoMixin(EnvelopeAssertionsMixin):
    def setUp(self):
        super().setUp()
        self.conta = User.objects.create_user(
            username="equipe-lacrei", email="equipe@exemplo.org", password=SENHA
        )

    def obter_tokens(self, username: str = "equipe-lacrei", senha: str = SENHA):
        return self.client.post(URL_OBTER, {"username": username, "password": senha}, format="json")


class ObterTokenTests(AutenticacaoMixin, APITestCase):
    def test_obter_token_com_credenciais_corretas_retorna_access_e_refresh(self):
        response = self.obter_tokens()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()), {"access", "refresh"})
        self.assertEqual(AccessToken(response.json()["access"])["user_id"], str(self.conta.pk))

    def test_obter_token_sem_estar_autenticado_funciona(self):
        for cabecalhos in ({}, {"HTTP_AUTHORIZATION": "Bearer token-invalido"}):
            with self.subTest(cabecalhos=cabecalhos):
                response = self.client.post(
                    URL_OBTER,
                    {"username": "equipe-lacrei", "password": SENHA},
                    format="json",
                    **cabecalhos,
                )
                self.assertEqual(response.status_code, 200)

    def test_credenciais_invalidas_retornam_401_com_mesmo_codigo_e_mensagem(self):
        User.objects.create_user(username="conta-inativa", password=SENHA, is_active=False)
        casos = {
            "usuário inexistente": ("nao-existe", SENHA),
            "senha errada": ("equipe-lacrei", "senha-errada"),
            "conta inativa": ("conta-inativa", SENHA),
        }
        mensagens = set()
        for caso, (username, password) in casos.items():
            with self.subTest(caso=caso):
                response = self.obter_tokens(username, password)
                erro = self.assertEnvelope(response, 401, "authentication_failed")
                self.assertIsNone(erro["details"])
                self.assertEqual(response["WWW-Authenticate"], 'Bearer realm="api"')
                mensagens.add(erro["message"])
        self.assertEqual(len(mensagens), 1)

    def test_obter_token_sem_campos_retorna_400_validation_error(self):
        response = self.client.post(URL_OBTER, {}, format="json")
        erro = self.assertEnvelope(response, 400, "validation_error")
        self.assertEqual(set(erro["details"]), {"username", "password"})

    def test_obter_token_corpo_nao_json_retorna_400_parse_error(self):
        response = self.client.post(URL_OBTER, "{nao e json", content_type="application/json")
        self.assertEnvelope(response, 400, "parse_error")

    def test_obter_token_username_com_html_retorna_400(self):
        response = self.obter_tokens("<b>equipe</b>")
        erro = self.assertEnvelope(response, 400, "validation_error")
        self.assertEqual(erro["details"]["username"], ["Este campo não pode conter HTML."])

    def test_obter_token_username_acima_de_150_retorna_400(self):
        response = self.obter_tokens("a" * 151)
        erro = self.assertEnvelope(response, 400, "validation_error")
        self.assertIn("150", erro["details"]["username"][0])

    def test_obter_token_senha_acima_de_128_retorna_400(self):
        response = self.obter_tokens(senha="a" * 129)
        erro = self.assertEnvelope(response, 400, "validation_error")
        self.assertIn("128", erro["details"]["password"][0])

    def test_senha_com_espacos_e_sinais_nao_e_alterada(self):
        senha = "  <b>a&lt; "
        User.objects.create_user(username="conta-com-sinais", password=senha)
        self.assertEqual(self.obter_tokens("conta-com-sinais", senha).status_code, 200)
        response = self.obter_tokens("conta-com-sinais", senha.strip())
        self.assertEnvelope(response, 401, "authentication_failed")

    def test_senha_com_caractere_nulo_retorna_400(self):
        # Recusa padrão do CharField do DRF a "\x00" em todo campo, não a regra de texto.
        response = self.obter_tokens("equipe-lacrei", "senha\x00nula")
        erro = self.assertEnvelope(response, 400, "validation_error")
        self.assertIn("password", erro["details"])

    def test_rotas_de_token_com_get_retornam_405(self):
        for url in (URL_OBTER, URL_RENOVAR):
            with self.subTest(url=url):
                self.assertEnvelope(self.client.get(url), 405, "method_not_allowed")

    def test_rota_vizinha_inexistente_retorna_404(self):
        self.assertEnvelope(self.client.post("/api/v1/auth/nao-existe/"), 404, "not_found")

    def test_validade_dos_tokens_e_15_min_e_24_h(self):
        corpo = self.obter_tokens().json()
        access = AccessToken(corpo["access"])
        refresh = RefreshToken(corpo["refresh"])
        self.assertEqual(access["exp"] - access["iat"], 15 * 60)
        self.assertEqual(refresh["exp"] - refresh["iat"], 24 * 60 * 60)

    def test_token_nao_contem_nome_nem_email(self):
        corpo = self.obter_tokens().json()
        for nome in ("access", "refresh"):
            with self.subTest(token=nome):
                token = AccessToken if nome == "access" else RefreshToken
                payload = token(corpo[nome]).payload
                self.assertEqual(set(payload), {"token_type", "exp", "iat", "jti", "user_id"})
                self.assertNotIn("equipe", str(payload))


class RenovarTokenTests(AutenticacaoMixin, APITestCase):
    def renovar(self, refresh: str):
        return self.client.post(URL_RENOVAR, {"refresh": refresh}, format="json")

    def test_renovar_com_refresh_valido_retorna_so_novo_access(self):
        refresh = self.obter_tokens().json()["refresh"]
        response = self.renovar(refresh)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.json()), {"access"})
        self.assertEqual(AccessToken(response.json()["access"])["user_id"], str(self.conta.pk))

    def test_renovar_sem_refresh_retorna_400(self):
        for corpo in ({}, {"refresh": ""}):
            with self.subTest(corpo=corpo):
                response = self.client.post(URL_RENOVAR, corpo, format="json")
                erro = self.assertEnvelope(response, 400, "validation_error")
                self.assertIn("refresh", erro["details"])

    def test_renovar_com_token_expirado_adulterado_ou_de_acesso_retorna_401_token_not_valid(self):
        expirado = RefreshToken.for_user(self.conta)
        expirado.set_exp(from_time=timezone.now() - timedelta(days=2))
        tokens = self.obter_tokens().json()
        casos = {
            "expirado": str(expirado),
            "adulterado": adulterar(tokens["refresh"]),
            "malformado": "nao-e-um-jwt",
            "de acesso": tokens["access"],
        }
        for caso, token in casos.items():
            with self.subTest(caso=caso):
                erro = self.assertEnvelope(self.renovar(token), 401, "token_not_valid")
                self.assertEqual(erro["message"], "Token inválido ou expirado.")
                self.assertIsNone(erro["details"])

    def test_renovar_de_conta_inativa_retorna_401_authentication_failed(self):
        refresh = self.obter_tokens().json()["refresh"]
        self.conta.is_active = False
        self.conta.save()
        self.assertEnvelope(self.renovar(refresh), 401, "authentication_failed")

    def test_renovar_de_conta_apagada_retorna_401_e_nao_500(self):
        refresh = self.obter_tokens().json()["refresh"]
        self.conta.delete()
        self.assertEnvelope(self.renovar(refresh), 401, "authentication_failed")


class AvisoDeAutenticacaoTests(AutenticacaoMixin, APITestCase):
    def test_falha_de_autenticacao_gera_aviso_em_api_auth_com_codigo(self):
        casos = {
            "authentication_failed": lambda: self.obter_tokens(senha="senha-errada"),
            "token_not_valid": lambda: self.client.post(
                URL_RENOVAR, {"refresh": "nao-e-um-jwt"}, format="json"
            ),
        }
        for codigo, requisitar in casos.items():
            with self.subTest(codigo=codigo):
                captura = capturar_logs(self, "api.auth")
                response = requisitar()
                avisos = captura.do_logger("api.auth")
                self.assertEqual(len(avisos), 1)
                self.assertEqual(avisos[0]["level"], "WARNING")
                self.assertEqual(avisos[0]["message"], f"Falha de autenticação. código={codigo}")
                self.assertEqual(avisos[0]["request_id"], response["X-Request-ID"])

    def test_aviso_de_autenticacao_nao_contem_usuario_senha_nem_token(self):
        captura = capturar_logs(self, "api", "django", "django.request")
        token = adulterar(self.obter_tokens().json()["refresh"])
        self.obter_tokens(senha="senha-errada-secreta")
        self.client.post(URL_RENOVAR, {"refresh": token}, format="json")
        self.assertEqual(len(captura.do_logger("api.auth")), 2)
        for proibido in ("equipe-lacrei", "senha-errada-secreta", SENHA, token):
            self.assertNotIn(proibido, captura.texto)
        for parte in token.split("."):
            self.assertNotIn(parte, captura.texto)

    def test_login_bem_sucedido_nao_gera_aviso(self):
        captura = capturar_logs(self, "api.auth")
        self.assertEqual(self.obter_tokens().status_code, 200)
        self.assertEqual(captura.linhas, [])


def _rotas(padroes, prefixo: str = ""):
    """Percorre a URLconf inteira: (caminho, padrão) de cada rota final."""
    for padrao in padroes:
        caminho = prefixo + str(padrao.pattern)
        if isinstance(padrao, URLResolver):
            yield from _rotas(padrao.url_patterns, caminho)
        elif isinstance(padrao, URLPattern):
            yield caminho, padrao


@override_settings(ROOT_URLCONF="apps.core.tests.urls_protegidas")
class RotaProtegidaTests(AutenticacaoMixin, APITestCase):
    def access(self) -> str:
        return self.obter_tokens().json()["access"]

    def chamar(self, autorizacao: str | None = None, metodo: str = "get"):
        cabecalhos = {} if autorizacao is None else {"HTTP_AUTHORIZATION": autorizacao}
        return getattr(self.client, metodo)(URL_PROTEGIDA, **cabecalhos)

    def assertNaoAutorizado(self, response, code: str) -> dict:
        erro = self.assertEnvelope(response, 401, code)
        self.assertEqual(response["WWW-Authenticate"], WWW_AUTHENTICATE)
        self.assertIsNone(erro["details"])
        return erro

    def test_rota_protegida_com_access_valido_responde_200(self):
        for metodo in ("get", "post"):
            with self.subTest(metodo=metodo):
                response = self.chamar(f"Bearer {self.access()}", metodo)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {"ok": True})

    def test_fluxo_completo_obter_usar_renovar_e_usar_novo_access(self):
        tokens = self.obter_tokens().json()
        self.assertEqual(self.chamar(f"Bearer {tokens['access']}").status_code, 200)
        renovado = self.client.post(URL_RENOVAR, {"refresh": tokens["refresh"]}, format="json")
        self.assertEqual(renovado.status_code, 200)
        novo_access = renovado.json()["access"]
        self.assertNotEqual(novo_access, tokens["access"])
        self.assertEqual(self.chamar(f"Bearer {novo_access}").status_code, 200)

    def test_rota_protegida_sem_credencial_retorna_401_not_authenticated(self):
        for metodo in ("get", "post"):
            with self.subTest(metodo=metodo):
                self.assertNaoAutorizado(self.chamar(None, metodo), "not_authenticated")

    def test_esquema_basic_retorna_401_not_authenticated(self):
        response = self.chamar("Basic ZXF1aXBlLWxhY3JlaTpzZW5oYQ==")
        self.assertNaoAutorizado(response, "not_authenticated")

    def test_bearer_sem_token_ou_com_dois_valores_retorna_401_authentication_failed(self):
        for autorizacao in ("Bearer", f"Bearer {self.access()} extra"):
            with self.subTest(autorizacao=autorizacao[:12]):
                self.assertNaoAutorizado(self.chamar(autorizacao), "authentication_failed")

    def test_access_expirado_adulterado_malformado_ou_refresh_retorna_401_token_not_valid(self):
        expirado = AccessToken.for_user(self.conta)
        expirado.set_exp(from_time=timezone.now() - timedelta(hours=1))
        tokens = self.obter_tokens().json()
        casos = {
            "expirado": str(expirado),
            "adulterado": adulterar(tokens["access"]),
            "malformado": "nao-e-um-jwt",
            "de renovação": tokens["refresh"],
        }
        for caso, token in casos.items():
            with self.subTest(caso=caso):
                self.assertNaoAutorizado(self.chamar(f"Bearer {token}"), "token_not_valid")

    def test_conta_desativada_ou_apagada_apos_emissao_retorna_401(self):
        for caso in ("desativada", "apagada"):
            with self.subTest(caso=caso):
                conta = User.objects.create_user(username=f"conta-{caso}", password=SENHA)
                access = self.obter_tokens(f"conta-{caso}").json()["access"]
                if caso == "desativada":
                    conta.is_active = False
                    conta.save()
                else:
                    conta.delete()
                self.assertNaoAutorizado(self.chamar(f"Bearer {access}"), "authentication_failed")

    def test_health_com_token_invalido_continua_200(self):
        response = self.client.get("/api/v1/health/", HTTP_AUTHORIZATION="Bearer nao-e-um-jwt")
        self.assertEqual(response.status_code, 200)

    def test_rota_inexistente_com_ou_sem_credencial_retorna_404(self):
        for autorizacao in (None, f"Bearer {self.access()}", "Bearer nao-e-um-jwt"):
            with self.subTest(com_credencial=autorizacao is not None):
                cabecalhos = {} if autorizacao is None else {"HTTP_AUTHORIZATION": autorizacao}
                response = self.client.get("/api/v1/nao-existe/", **cabecalhos)
                self.assertEnvelope(response, 404, "not_found")

    @override_settings(ROOT_URLCONF="config.urls")
    def test_so_as_rotas_previstas_na_p3_sao_publicas(self):
        publicas = set()
        for caminho, padrao in _rotas(get_resolver("config.urls").url_patterns):
            with self.subTest(rota=caminho):
                view = getattr(padrao.callback, "cls", None)
                self.assertIsNotNone(view, f"Rota {caminho} não é view do DRF.")
                if IsAuthenticated not in view.permission_classes:
                    publicas.add(padrao.name)
        self.assertEqual(publicas, ROTAS_PUBLICAS)
