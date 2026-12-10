"""Funções puras da regra de texto de entrada (ADR 0011, contrato texto.md)."""

import html
import re
import unicodedata

# Início de tag como o navegador reconhece: "<" seguido de letra, "!", "/" ou "?". Sem "\s*"
# depois do "<", para aceitar comparações como "a < b".
_INICIO_DE_TAG = re.compile(r"<[A-Za-z!/?]")

QUEBRAS_PERMITIDAS_EM_MULTILINHA = frozenset("\n\r\t")
MAXIMO_DE_DECODIFICACOES = 3


def contem_controle(texto: str, multilinha: bool) -> bool:
    """True se há caractere de controle (Cc); em multilinha, \\n, \\r e \\t são aceitos."""
    for caractere in texto:
        if unicodedata.category(caractere) != "Cc":
            continue
        if multilinha and caractere in QUEBRAS_PERMITIDAS_EM_MULTILINHA:
            continue
        return True
    return False


def contem_html(texto: str) -> bool:
    """True se há início de tag no texto ou em alguma versão decodificada de entidades HTML."""
    versao = texto
    for _ in range(MAXIMO_DE_DECODIFICACOES + 1):
        if _INICIO_DE_TAG.search(versao):
            return True
        decodificado = html.unescape(versao)
        if decodificado == versao:
            return False
        versao = decodificado
    return False
