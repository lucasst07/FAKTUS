
"""Validação defensiva das triplas sem normalizar entidades para o grafo.

Não remove stopwords internas: 'direito de recurso' e 'acesso à informação'
precisam preservá-las. A extração spaCy já evita determinantes no começo.
"""

from collections.abc import Iterable

VAGUE = {
    "que", "se", "algo", "alguém", "ninguém", "nada", "tudo",
    "isso", "isto", "aquilo", "ele", "ela", "eles", "elas",
    "quem", "qual", "o", "a", "os", "as", "um", "uma",
    "uns", "umas", "para", "de", "do", "da", "em", "com",
}

ARTICLES = {"o", "a", "os", "as", "um", "uma", "uns", "umas"}


def _remove_leading_article(texto: str) -> str:
    words = texto.split()
    if len(words) > 1 and words[0].casefold() in ARTICLES:
        return " ".join(words[1:])
    return texto


def pos_processar_triplas(triplas: Iterable) -> list[tuple[str, str, str]]:
    resultado = []

    for tripla in triplas:
        if isinstance(tripla, dict):
            itens = (
                tripla.get("subject"),
                tripla.get("predicate"),
                tripla.get("object"),
            )
        elif isinstance(tripla, (tuple, list)) and len(tripla) == 3:
            itens = tripla
        else:
            continue

        if not all(isinstance(x, str) for x in itens):
            continue

        s, p, o = (" ".join(x.split()) for x in itens)
        s = _remove_leading_article(s)
        o = _remove_leading_article(o)

        if not any(c.isalnum() for c in s) or not any(c.isalnum() for c in o):
            continue
        if not any(c.isalpha() for c in p):
            continue
        if s.casefold() in VAGUE or o.casefold() in VAGUE:
            continue
        if s.casefold() == o.casefold():
            continue
        if p.casefold() in VAGUE:
            continue

        resultado.append((s, p, o))

    return resultado
