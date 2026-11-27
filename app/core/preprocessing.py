"""Normalização de entidades antes da consulta ao grafo."""

import re
import unicodedata


def pre_processamento(texto: str) -> str:
    """Normaliza sem descartar números ou símbolos potencialmente relevantes.

    IMPORTANTE: a mesma regra deve ser aplicada aos nós durante a construção
    do grafo. A política para moeda, percentuais e separadores numéricos será
    refinada em uma etapa posterior.
    """
    if texto is None:
        return ""

    texto = str(texto).casefold().strip()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(
        caractere
        for caractere in texto
        if not unicodedata.combining(caractere)
    )

    # Preserva letras, números, espaços e símbolos úteis em valores:
    # $, %, vírgula, ponto, barra e hífen (ex.: r$ 1.200,50; 25%; 2024-2025).
    texto = re.sub(r"[^a-z0-9\s$%.,/\-]", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


# TODO (etapa futura): validar esta normalização contra a normalização usada
# na criação dos nós do grafo e criar testes específicos para R$, números,
# datas, percentuais, siglas e entidades compostas.
