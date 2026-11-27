
from pathlib import Path
import json
import spacy

from app.core.graph_loader import carregar_grafo
from app.core.orchestrator import verificar_sentenca

# Caminho do arquivo de notícia
CAMINHO_NOTICIA = Path(__file__).resolve().parent / "noticia.txt"


def main():

    # 1. Ler a notícia
    texto = CAMINHO_NOTICIA.read_text(
        encoding="utf-8"
    ).strip()

    if not texto:
        raise ValueError("O arquivo noticia.txt está vazio.")

    print("\n========== NOTÍCIA CARREGADA ==========")
    print(texto)

    # 2. Carregar os recursos
    print("\n========== CARREGANDO RECURSOS ==========")

    grafo = carregar_grafo()
    nlp = spacy.load("pt_core_news_lg")

    print(f"Grafo carregado: {grafo.number_of_nodes()} nós")
    print("Modelo spaCy carregado com sucesso!")

    # 3. Verificar a notícia
    resultado = verificar_sentenca(
        grafo=grafo,
        sentenca=texto,
        nlp=nlp
    )

    # 4. Exibir o resultado
    print("\n========== RESULTADO FINAL ==========")

    print(
        json.dumps(
            resultado,
            ensure_ascii=False,
            indent=4
        )
    )


if __name__ == "__main__":
    main()
