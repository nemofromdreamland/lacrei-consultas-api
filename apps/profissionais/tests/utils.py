"""Ajudas compartilhadas pelos testes da app profissionais."""

import itertools

_contador = itertools.count(1)


def dados_validos(**sobrescritos) -> dict:
    """Corpo válido como o exemplo do contrato; registro e e-mail únicos a cada chamada."""
    numero = next(_contador)
    dados = {
        "nome_social": "Ana Souza",
        "pronomes": "ela/dela",
        "profissao": "psicologia",
        "registro_profissional": f"CRP 06/{numero:05d}",
        "logradouro": "Rua Augusta",
        "numero": "1500",
        "complemento": "sala 12",
        "bairro": "Consolação",
        "cidade": "São Paulo",
        "uf": "SP",
        "cep": "01310100",
        "email": f"pessoa{numero}@exemplo.org",
        "telefone": "11999990000",
    }
    dados.update(sobrescritos)
    return dados
