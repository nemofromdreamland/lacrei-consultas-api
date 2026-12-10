"""Validação do corpo do cadastro sem HTTP (FR-004 a FR-007, SC-004)."""

from django.test import TestCase

from apps.profissionais.serializers import (
    MENSAGEM_CEP,
    MENSAGEM_TELEFONE,
    MENSAGEM_UF,
    ProfissionalSerializer,
)
from apps.profissionais.tests.utils import dados_validos

OBRIGATORIOS = (
    "nome_social",
    "profissao",
    "registro_profissional",
    "logradouro",
    "numero",
    "bairro",
    "cidade",
    "uf",
    "cep",
    "email",
)
OPCIONAIS = ("pronomes", "complemento", "telefone")
LIMITES = {
    "nome_social": 120,
    "pronomes": 30,
    "registro_profissional": 30,
    "logradouro": 200,
    "numero": 20,
    "complemento": 100,
    "bairro": 100,
    "cidade": 100,
}


def validar(dados: dict) -> ProfissionalSerializer:
    serializer = ProfissionalSerializer(data=dados)
    serializer.is_valid()
    return serializer


def codigos(serializer: ProfissionalSerializer, campo: str) -> list[str]:
    return [erro.code for erro in serializer.errors.get(campo, [])]


class ProfissionalSerializerTests(TestCase):
    def test_dados_validos_passam(self):
        serializer = validar(dados_validos())
        self.assertEqual(serializer.errors, {})

    def test_obrigatorios_ausentes_dao_required(self):
        for campo in OBRIGATORIOS:
            with self.subTest(campo=campo):
                dados = dados_validos()
                del dados[campo]
                self.assertEqual(codigos(validar(dados), campo), ["required"])

    def test_opcionais_podem_faltar_ou_vir_vazios(self):
        ausentes = dados_validos()
        for campo in OPCIONAIS:
            del ausentes[campo]
        vazios = dados_validos(**dict.fromkeys(OPCIONAIS, ""))
        for nome, dados in (("ausentes", ausentes), ("vazios", vazios)):
            with self.subTest(caso=nome):
                self.assertEqual(validar(dados).errors, {})

    def test_texto_so_com_espacos_em_obrigatorio_da_blank(self):
        self.assertEqual(
            codigos(validar(dados_validos(nome_social="   ")), "nome_social"), ["blank"]
        )

    def test_espacos_nas_pontas_sao_removidos(self):
        serializer = validar(dados_validos(nome_social="  Ana Souza  ", cidade=" Recife "))
        self.assertEqual(serializer.validated_data["nome_social"], "Ana Souza")
        self.assertEqual(serializer.validated_data["cidade"], "Recife")

    def test_html_e_controle_sao_recusados(self):
        casos = {"<b>x</b>": "html", "&lt;script&gt;": "html", "a\x07b": "controle"}
        for campo in ("nome_social", "cidade"):
            for valor, codigo in casos.items():
                with self.subTest(campo=campo, valor=valor):
                    self.assertEqual(
                        codigos(validar(dados_validos(**{campo: valor})), campo), [codigo]
                    )

    def test_tamanho_maximo_por_campo(self):
        for campo, limite in LIMITES.items():
            with self.subTest(campo=campo):
                self.assertEqual(validar(dados_validos(**{campo: "a" * limite})).errors, {})
                acima = validar(dados_validos(**{campo: "a" * (limite + 1)}))
                self.assertEqual(codigos(acima, campo), ["max_length"])

    def test_email_acima_de_254_caracteres_e_recusado(self):
        email = "a" * 64 + "@" + "b" * 186 + ".org"  # 255 caracteres
        self.assertIn("max_length", codigos(validar(dados_validos(email=email)), "email"))

    def test_profissao_fora_da_lista_da_invalid_choice(self):
        serializer = validar(dados_validos(profissao="astrologia"))
        self.assertEqual(codigos(serializer, "profissao"), ["invalid_choice"])

    def test_profissao_com_rotulo_em_vez_do_codigo_e_recusada(self):
        serializer = validar(dados_validos(profissao="Nutrição"))
        self.assertEqual(codigos(serializer, "profissao"), ["invalid_choice"])

    def test_uf_minuscula_vira_maiuscula(self):
        self.assertEqual(validar(dados_validos(uf="rj")).validated_data["uf"], "RJ")

    def test_uf_inexistente_e_recusada(self):
        for valor in ("XX", "S", "SPP"):
            with self.subTest(uf=valor):
                serializer = validar(dados_validos(uf=valor))
                self.assertIn(serializer.errors["uf"][0].code, {"invalida", "max_length"})
        self.assertEqual(validar(dados_validos(uf="XX")).errors["uf"], [MENSAGEM_UF])

    def test_cep_fora_do_formato_e_recusado(self):
        for valor in ("01310-100", "1234567", "abcdefgh", "٠١٢٣٤٥٦٧"):
            with self.subTest(cep=valor):
                serializer = validar(dados_validos(cep=valor))
                self.assertIn("cep", serializer.errors)
        self.assertEqual(validar(dados_validos(cep="1234567")).errors["cep"], [MENSAGEM_CEP])

    def test_telefone_fora_do_formato_e_recusado(self):
        for valor in ("123", "119999900001", "(11)99999-0000"):
            with self.subTest(telefone=valor):
                self.assertIn("telefone", validar(dados_validos(telefone=valor)).errors)
        self.assertEqual(
            validar(dados_validos(telefone="123")).errors["telefone"], [MENSAGEM_TELEFONE]
        )

    def test_telefone_com_10_ou_11_digitos_e_aceito(self):
        for valor in ("1133334444", "11999990000"):
            with self.subTest(telefone=valor):
                self.assertEqual(validar(dados_validos(telefone=valor)).errors, {})

    def test_email_invalido_e_recusado(self):
        for valor in ("sem-arroba", "a@", "@exemplo.org"):
            with self.subTest(email=valor):
                self.assertEqual(codigos(validar(dados_validos(email=valor)), "email"), ["invalid"])

    def test_campos_desconhecidos_e_nome_civil_sao_ignorados(self):
        dados = dados_validos(
            nome_civil="Nome civil",
            ativo=False,
            id="00000000-0000-0000-0000-000000000000",
            criado_em="2020-01-01T00:00:00Z",
        )
        serializer = validar(dados)
        self.assertEqual(serializer.errors, {})
        for campo in ("nome_civil", "ativo", "id", "criado_em", "atualizado_em"):
            self.assertNotIn(campo, serializer.validated_data)
