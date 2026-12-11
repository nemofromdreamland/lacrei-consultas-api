"""Utilitários dos testes de pagamentos.

Todos os documentos e identificadores são fictícios: os CPFs e CNPJs só passam na conta dos
dígitos verificadores e não pertencem a ninguém.
"""

import uuid

# CPF fictício com dígitos válidos, sem e com máscara.
CPFS_VALIDOS = ("52998224725", "529.982.247-25")

# CNPJ fictício com dígitos válidos, sem e com máscara.
CNPJS_VALIDOS = ("11222333000181", "11.222.333/0001-81")

# Carteira (walletId) fictícia da pessoa profissional.
CARTEIRA_TESTE = uuid.UUID("00000000-0000-4000-8000-000000000006")
