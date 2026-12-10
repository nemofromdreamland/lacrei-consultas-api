"""GET /api/v1/profissionais/: paginação, ordem e filtros (US2, FR-009 a FR-011)."""

from datetime import timedelta

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.core.parametros import MENSAGEM_PARAMETRO_REPETIDO
from apps.core.tests.utils import EnvelopeAssertionsMixin
from apps.profissionais.models import Profissional
from apps.profissionais.tests.utils import ClienteAutenticadoMixin, criar_no_banco, dados_validos

URL_LISTA = "/api/v1/profissionais/"


def criar_varios(quantidade: int, **sobrescritos) -> list[Profissional]:
    return Profissional.objects.bulk_create(
        [Profissional(**dados_validos(**sobrescritos)) for _ in range(quantidade)]
    )


class ListarProfissionaisTests(ClienteAutenticadoMixin, EnvelopeAssertionsMixin, APITestCase):
    def listar(self, **parametros):
        return self.client.get(URL_LISTA, parametros)

    def nomes(self, response) -> list[str]:
        self.assertEqual(response.status_code, 200, response.content)
        return [item["nome_social"] for item in response.json()["results"]]

    # Paginação

    def test_lista_vazia_retorna_count_zero_e_results_vazio(self):
        response = self.listar()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"count": 0, "next": None, "previous": None, "results": []}
        )

    def test_lista_25_cadastros_traz_20_e_link_da_pagina_2(self):
        criar_varios(25)
        corpo = self.listar().json()
        self.assertEqual(corpo["count"], 25)
        self.assertEqual(len(corpo["results"]), 20)
        self.assertTrue(corpo["next"].endswith("/api/v1/profissionais/?page=2"))
        self.assertIsNone(corpo["previous"])

    def test_segunda_pagina_traz_os_5_restantes(self):
        criar_varios(25)
        corpo = self.listar(page=2).json()
        self.assertEqual(len(corpo["results"]), 5)
        self.assertIsNone(corpo["next"])
        self.assertIsNotNone(corpo["previous"])

    def test_page_size_escolhido_e_respeitado(self):
        criar_varios(25)
        self.assertEqual(len(self.listar(page_size=7).json()["results"]), 7)

    def test_page_size_acima_de_100_vira_100(self):
        criar_varios(101)
        self.assertEqual(len(self.listar(page_size=500).json()["results"]), 100)

    def test_page_size_invalido_usa_o_padrao(self):
        criar_varios(25)
        for valor in ("0", "-3", "abc"):
            with self.subTest(page_size=valor):
                self.assertEqual(len(self.listar(page_size=valor).json()["results"]), 20)

    def test_pagina_inexistente_retorna_404_not_found(self):
        criar_varios(3)
        for valor in ("99", "abc", "0"):
            with self.subTest(page=valor):
                self.assertEnvelope(self.listar(page=valor), 404, "not_found")

    # Ordem

    def test_ordem_padrao_e_alfabetica_com_acento_e_caixa(self):
        for nome in ("carla", "Zé", "Bruno", "Álvaro", "Ana", "ana"):
            criar_no_banco(nome_social=nome)
        self.assertEqual(
            self.nomes(self.listar()), ["Álvaro", "ana", "Ana", "Bruno", "carla", "Zé"]
        )

    def test_ordering_decrescente_por_criado_em(self):
        agora = timezone.now()
        for indice, nome in enumerate(("Primeira", "Segunda", "Terceira")):
            profissional = criar_no_banco(nome_social=nome)
            Profissional.objects.filter(pk=profissional.pk).update(
                criado_em=agora + timedelta(minutes=indice)
            )
        self.assertEqual(
            self.nomes(self.listar(ordering="-criado_em")), ["Terceira", "Segunda", "Primeira"]
        )

    def test_ordering_com_varios_campos(self):
        agora = timezone.now()
        for nome, minutos in (("Bia", 0), ("Ana", 1), ("Bia", 2)):
            profissional = criar_no_banco(nome_social=nome)
            Profissional.objects.filter(pk=profissional.pk).update(
                criado_em=agora + timedelta(minutes=minutos)
            )
        response = self.listar(ordering="nome_social, -criado_em")
        corpo = response.json()["results"]
        self.assertEqual([item["nome_social"] for item in corpo], ["Ana", "Bia", "Bia"])
        self.assertGreater(corpo[1]["criado_em"], corpo[2]["criado_em"])

    def test_ordering_invalido_retorna_400_com_details_ordering(self):
        for valor in ("email", "cpf", "--nome_social", "nome_social,"):
            with self.subTest(ordering=valor):
                erro = self.assertEnvelope(self.listar(ordering=valor), 400, "validation_error")
                self.assertEqual(list(erro["details"]), ["ordering"])

    def test_nomes_iguais_nao_se_repetem_entre_paginas(self):
        criados = criar_varios(25, nome_social="Mesmo Nome")
        vistos = []
        for pagina in (1, 2, 3):
            resultados = self.listar(page_size=10, page=pagina).json()["results"]
            vistos.extend(item["id"] for item in resultados)
        self.assertEqual(sorted(vistos), sorted(str(p.pk) for p in criados))

    # Filtros

    def test_filtra_por_profissao(self):
        criar_no_banco(nome_social="Psi", profissao="psicologia")
        criar_no_banco(nome_social="Nutri", profissao="nutricao")
        self.assertEqual(self.nomes(self.listar(profissao="nutricao")), ["Nutri"])

    def test_filtra_por_uf_em_minusculas(self):
        criar_no_banco(nome_social="Paulista", uf="SP")
        criar_no_banco(nome_social="Carioca", uf="RJ")
        self.assertEqual(self.nomes(self.listar(uf="rj")), ["Carioca"])

    def test_filtra_por_cidade_sem_diferenca_de_caixa(self):
        criar_no_banco(nome_social="Paulista", cidade="São Paulo")
        criar_no_banco(nome_social="Recifense", cidade="Recife")
        self.assertEqual(self.nomes(self.listar(cidade="SÃO PAULO")), ["Paulista"])

    def test_cidade_com_acento_diferente_nao_casa(self):
        criar_no_banco(cidade="São Paulo")
        self.assertEqual(self.nomes(self.listar(cidade="Sao Paulo")), [])

    def test_cidade_e_trecho_nao_casam_por_parte(self):
        criar_no_banco(cidade="São Paulo")
        self.assertEqual(self.nomes(self.listar(cidade="São")), [])

    def test_busca_q_por_trecho_do_nome_sem_diferenca_de_caixa(self):
        criar_no_banco(nome_social="Mariana Lopes")
        criar_no_banco(nome_social="Bruno Reis")
        self.assertEqual(self.nomes(self.listar(q="ANA")), ["Mariana Lopes"])

    def test_q_com_porcento_e_sublinhado_e_tratado_como_texto(self):
        criar_no_banco(nome_social="Ana Souza")
        for valor in ("%", "_"):
            with self.subTest(q=valor):
                self.assertEqual(self.nomes(self.listar(q=valor)), [])

    def test_filtros_combinados_exigem_todos(self):
        criar_no_banco(nome_social="Ana Psi SP", profissao="psicologia", uf="SP")
        criar_no_banco(nome_social="Ana Nutri SP", profissao="nutricao", uf="SP")
        criar_no_banco(nome_social="Ana Psi RJ", profissao="psicologia", uf="RJ")
        criar_no_banco(nome_social="Bruno Psi SP", profissao="psicologia", uf="SP")
        response = self.listar(profissao="psicologia", uf="sp", q="ana")
        self.assertEqual(self.nomes(response), ["Ana Psi SP"])
        self.assertEqual(response.json()["count"], 1)

    def test_profissao_fora_da_lista_retorna_400(self):
        erro = self.assertEnvelope(self.listar(profissao="astrologia"), 400, "validation_error")
        self.assertEqual(list(erro["details"]), ["profissao"])

    def test_uf_inexistente_retorna_400(self):
        erro = self.assertEnvelope(self.listar(uf="XX"), 400, "validation_error")
        self.assertEqual(list(erro["details"]), ["uf"])

    def test_q_com_html_retorna_400(self):
        erro = self.assertEnvelope(self.listar(q="<script>"), 400, "validation_error")
        self.assertEqual(list(erro["details"]), ["q"])

    def test_cidade_e_q_acima_do_tamanho_retornam_400(self):
        for parametro, limite in (("cidade", 100), ("q", 120)):
            with self.subTest(parametro=parametro):
                response = self.listar(**{parametro: "a" * (limite + 1)})
                erro = self.assertEnvelope(response, 400, "validation_error")
                self.assertEqual(list(erro["details"]), [parametro])

    def test_parametro_so_com_espacos_e_ignorado(self):
        # M-020: espaços contam como vazio, como em `?uf=`.
        criar_varios(2)
        for parametro in ("profissao", "uf", "cidade", "q", "ordering"):
            with self.subTest(parametro=parametro):
                response = self.listar(**{parametro: "  "})
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["count"], 2)

    def test_parametro_repetido_retorna_400_com_o_parametro_em_details(self):
        # M-019: antes valia o último valor, em silêncio.
        casos = {
            "profissao": ["psicologia", "medicina"],
            "uf": ["SP", "RJ"],
            "cidade": ["Santos", "Recife"],
            "q": ["Ana", "Bruno"],
            "ordering": ["nome_social", "-nome_social"],
        }
        for parametro, valores in casos.items():
            with self.subTest(parametro=parametro):
                erro = self.assertEnvelope(
                    self.listar(**{parametro: valores}), 400, "validation_error"
                )
                self.assertEqual(erro["details"], {parametro: [MENSAGEM_PARAMETRO_REPETIDO]})

    def test_parametro_vazio_e_ignorado(self):
        criar_varios(2)
        response = self.listar(profissao="", uf="", cidade="", q="", ordering="")
        self.assertEqual(response.json()["count"], 2)

    def test_parametro_desconhecido_e_ignorado(self):
        criar_varios(2)
        self.assertEqual(self.listar(email="x@exemplo.org").json()["count"], 2)

    def test_filtro_invalido_tem_precedencia_sobre_pagina_invalida(self):
        self.assertEnvelope(self.listar(uf="XX", page=99), 400, "validation_error")

    def test_parametros_da_lista_sao_ignorados_no_detalhe(self):
        profissional = criar_no_banco()
        response = self.client.get(f"{URL_LISTA}{profissional.pk}/", {"uf": "XX"})
        self.assertEqual(response.status_code, 200)

    def test_lista_nao_traz_inativos(self):
        criar_no_banco(nome_social="Ativa")
        criar_no_banco(nome_social="Inativa", ativo=False)
        response = self.listar()
        self.assertEqual(self.nomes(response), ["Ativa"])
        self.assertEqual(response.json()["count"], 1)

    def test_lista_sem_credencial_retorna_401(self):
        self.sem_credencial()
        self.assertEnvelope(self.listar(), 401, "not_authenticated")
