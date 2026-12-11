"""Constantes da app de pagamentos (spec 006).

Sem import de Django: `config/settings/base.py` importa este módulo antes de o Django carregar.
"""

from decimal import Decimal

# Faixa de valor da cobrança, igual para PIX e boleto (research.md R8).
VALOR_MINIMO = Decimal("10.00")
VALOR_MAXIMO = Decimal("5000.00")

# Dias corridos entre a criação da cobrança e o vencimento (research.md R12).
DIAS_ATE_VENCIMENTO = 3

# Prazo total, em segundos, de todas as chamadas à Asaas num pedido da API (research.md R3).
PRAZO_ASAAS_SEGUNDOS = 10

# Único endereço da Asaas no código: o do sandbox, sem variável (research.md R3, FR-024).
ASAAS_URL_SANDBOX = "https://api-sandbox.asaas.com/v3"

# Valores aceitos em ASAAS_AMBIENTE; o primeiro é o padrão (research.md R4).
AMBIENTES_ASAAS = ("mock", "sandbox")

# Percentual da pessoa profissional na divisão: padrão e faixa aceita (research.md R4).
PERCENTUAL_PADRAO = 80
PERCENTUAL_MINIMO = 1
PERCENTUAL_MAXIMO = 99

# Tamanho aceito do token do webhook, a mesma regra do painel da Asaas (research.md R4, R1.5).
TOKEN_WEBHOOK_MINIMO = 32
TOKEN_WEBHOOK_MAXIMO = 255
