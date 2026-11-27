"""Extrator de triplas [sujeito, relação, objeto] sobre a notícia completa.

Baseado no extrator conservador original. O spaCy processa o texto UMA vez;
não usamos doc.sents nem fragmentamos o texto antes da extração.

Importante: uma tripla é uma afirmação extraída, não um fato verificado.
Não há resolução de correferência ou validação de verdade nesta etapa.
"""

from typing import Any

SUBJECT_DEPS = {"nsubj", "csubj"}
PASSIVE_SUBJECT_DEPS = {"nsubj:pass", "nsubjpass"}
DIRECT_OBJECT_DEPS = {"obj", "dobj", "attr", "oprd", "acomp"}
NOMINAL_MODIFIERS = {
    "amod", "appos", "compound", "flat", "fixed", "nmod", "nmod:poss",
    "nummod", "case", "poss", "quantmod", "number", "compound:prt",
}
VAGUE = {
    "que", "se", "algo", "alguém", "ninguém", "nada", "tudo", "coisa",
    "isso", "isto", "aquilo", "quem", "qual", "ele", "ela", "eles", "elas",
}
NEGATIONS = {"não", "nunca", "jamais"}
HEDGES = {"talvez", "possivelmente", "supostamente", "alegadamente"}
# Verbos que podem estabelecer relações factuais com complemento oblíquo.
OBLIQUE_VERBS = {
    "morar", "residir", "nascer", "viver", "morrer", "falecer", "ocorrer",
    "acontecer", "ficar", "localizar", "pertencer", "participar", "comparecer",
    "trabalhar", "atuar", "viajar", "ir", "chegar", "retornar", "entrar",
    "sair", "consistir", "depender", "resultar", "contribuir", "servir",
}
PREP_LEMMA = {
    "no": "em", "na": "em", "nos": "em", "nas": "em",
    "do": "de", "da": "de", "dos": "de", "das": "de",
    "ao": "a", "aos": "a", "à": "a", "às": "a",
    "pelo": "por", "pela": "por", "pelos": "por", "pelas": "por",
}


def _dep(token: Any) -> str:
    return token.dep_.lower()


def _nominal(token: Any, permitir_adjetivo: bool = False) -> bool:
    if not any(c.isalnum() for c in token.text):
        return False

    classes = {"NOUN", "PROPN", "NUM"}
    if permitir_adjetivo:
        classes.add("ADJ")

    return token.pos_ in classes and token.text.casefold() not in VAGUE


def _frase_nominal(raiz: Any) -> str:
    """Retém modificadores relevantes: 'maioria no Senado', 'R$ 5 milhões'.

    Não coleta orações subordinadas nem determinantes iniciais. Preserva
    preposições internas; remove só a preposição que rege o argumento oblíquo.
    """
    escolhidos = {raiz}
    pendentes = [raiz]
    while pendentes:
        atual = pendentes.pop()
        for filho in atual.children:
            if filho in escolhidos or _dep(filho) not in NOMINAL_MODIFIERS:
                continue
            if filho.pos_ == "DET" or _dep(filho) == "det":
                continue
            # A preposição inicial pertence ao verbo: 'morar em Salvador'.
            if atual == raiz and _dep(filho) == "case":
                continue
            escolhidos.add(filho)
            pendentes.append(filho)
    return " ".join(t.text for t in sorted(escolhidos, key=lambda t: t.i)).strip()


def _coordenados(token: Any) -> list[Any]:
    """Inclui núcleos ligados por 'e/ou' sem multiplicar palavras funcionais."""
    fila = [token]
    resultado = []
    vistos = set()
    while fila:
        atual = fila.pop(0)
        if atual.i in vistos:
            continue
        vistos.add(atual.i)
        resultado.append(atual)
        fila.extend(
            f for f in atual.children
            if _dep(f) == "conj" and _nominal(f, permitir_adjetivo=True)
        )
    return resultado


def _sujeitos(verbo: Any, visitados: set[int] | None = None) -> list[Any]:
    """Sujeitos diretos, com herança para verbos coordenados."""
    visitados = set() if visitados is None else visitados
    if verbo.i in visitados:
        return []
    visitados.add(verbo.i)
    sujeitos = [f for f in verbo.children if _dep(f) in SUBJECT_DEPS]
    if not sujeitos and _dep(verbo) == "conj" and verbo.head.pos_ in {"VERB", "AUX"}:
        sujeitos = _sujeitos(verbo.head, visitados)
    return [c for s in sujeitos for c in _coordenados(s) if _nominal(c)]


def _preposicao(argumento: Any) -> str:
    """Localiza preposição de oblíquos em esquemas UD e antigos do spaCy."""
    preps = [
        c.text.casefold() for c in argumento.children
        if _dep(c) in {"case", "prep"} and c.pos_ == "ADP"
    ]
    if not preps and _dep(argumento) == "pobj" and argumento.head.pos_ == "ADP":
        preps = [argumento.head.text.casefold()]
    if not preps:
        return ""
    return PREP_LEMMA.get(preps[0], preps[0])


def _relacao(verbo: Any, prep: str = "") -> str:
    verbo_base = (verbo.lemma_ or verbo.text).strip().casefold()
    negado = any(
        f.text.casefold() in NEGATIONS and _dep(f) in {"advmod", "neg"}
        for f in verbo.children
    )
    return " ".join(p for p in ["não" if negado else "", verbo_base, prep] if p)


def _afirmativo(token: Any) -> bool:
    """Filtro conservador de hipóteses explícitas; não detecta toda incerteza."""
    if set(token.morph.get("Mood")) & {"Cnd", "Sub"}:
        return False
    return not any(f.text.casefold() in HEDGES for f in token.children)


def _agente_passivo(verbo: Any) -> list[Any]:
    agentes = []
    for f in verbo.children:
        if _dep(f) in {"obl:agent", "agent"}:
            agentes.append(f)
        elif _dep(f) in {"obl", "pobj"} and _preposicao(f) == "por":
            agentes.append(f)
    return agentes


def extrair_triplas(texto: str, nlp: Any) -> list[tuple[str, str, str]]:
    """Analisa a notícia completa e devolve uma lista única de triplas.

    Inclui múltiplos verbos, coordenação, relações copulativas,
    voz passiva com agente explícito e certos complementos preposicionados.
    Não inventa sujeitos ausentes e evita pronomes vagos.
    """
    if not texto or not texto.strip() or nlp is None:
        return []

    return extrair_triplas_do_trecho(nlp(texto))


def extrair_triplas_do_trecho(doc: Any) -> list[tuple[str, str, str]]:
    """Extrai triplas de um documento ou sentença já analisado pelo spaCy."""
    triplas = []
    vistas = set()

    def adicionar(sujeito: Any, verbo: Any, objeto: Any, prep: str = "") -> None:
        if not _nominal(sujeito) or not _nominal(objeto, permitir_adjetivo=True):
            return
        s = _frase_nominal(sujeito)
        p = _relacao(verbo, prep)
        o = _frase_nominal(objeto)
        if not s or not p or not o or s.casefold() == o.casefold():
            return
        chave = (s.casefold(), p.casefold(), o.casefold())
        if chave not in vistas:
            vistas.add(chave)
            triplas.append((s, p, o))

    for token in doc:
        if token.pos_ == "VERB" and _afirmativo(token):
            pacientes = [c for c in token.children if _dep(c) in PASSIVE_SUBJECT_DEPS]
            if pacientes:
                # 'O contrato foi assinado pela empresa' -> [empresa, assinar, contrato].
                # Se o agente não foi declarado, não se inventa quem agiu.
                for agente in _agente_passivo(token):
                    for s in _coordenados(agente):
                        for paciente in pacientes:
                            for o in _coordenados(paciente):
                                adicionar(s, token, o)
                continue

            sujeitos = _sujeitos(token)
            objetos = [c for c in token.children if _dep(c) in DIRECT_OBJECT_DEPS]

            for sujeito in sujeitos:
                for objeto in objetos:
                    for o in _coordenados(objeto):
                        adicionar(sujeito, token, o)

            # Verbos cuja relação factual exige um complemento preposicionado.
            if not objetos and (token.lemma_ or token.text).casefold() in OBLIQUE_VERBS:
                for argumento in token.children:
                    if _dep(argumento) not in {"obl", "pobj", "prep"}:
                        continue
                    alvo = argumento
                    if _dep(argumento) == "prep":
                        candidatos = [c for c in argumento.children if _dep(c) in {"pobj", "obj"}]
                        if not candidatos:
                            continue
                        alvo = candidatos[0]
                    prep = _preposicao(alvo)
                    if not prep:
                        continue
                    for sujeito in sujeitos:
                        for o in _coordenados(alvo):
                            adicionar(sujeito, token, o, prep)

        # 'Brasília é a capital do Brasil': em UD, o núcleo é 'capital'.
        if token.pos_ in {"NOUN", "PROPN", "ADJ"}:
            copulas = [c for c in token.children if _dep(c) == "cop"]
            sujeitos = [c for c in token.children if _dep(c) in SUBJECT_DEPS]
            for copula in copulas:
                if not _afirmativo(copula):
                    continue
                for sujeito in sujeitos:
                    for s in _coordenados(sujeito):
                        adicionar(s, copula, token)

        # Alguns parsers registram 'ser' como núcleo e 'capital' como 'attr'.
        if token.pos_ in {"VERB", "AUX"} and (token.lemma_ or "").casefold() in {"ser", "estar"}:
            if not _afirmativo(token):
                continue
            sujeitos = _sujeitos(token)
            atributos = [c for c in token.children if _dep(c) in {"attr", "acomp", "oprd"}]
            for sujeito in sujeitos:
                for atributo in atributos:
                    adicionar(sujeito, token, atributo)

    return triplas