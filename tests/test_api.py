
import json
import requests
import sys
from pathlib import Path

# URL do endpoint
URL = "http://127.0.0.1:8001/verify-news"

# Caminho do arquivo de notícia
CAMINHO_NOTICIA = (
    Path(__file__).resolve().parent / "noticia.txt"
)


def main():
    sys.stdout.reconfigure(encoding="utf-8")

    # 1. Carregar notícia
    texto = CAMINHO_NOTICIA.read_text(
        encoding="utf-8"
    ).strip()

    if not texto:
        raise ValueError("O arquivo de notícia está vazio.")

    print("========== NOTÍCIA CARREGADA ==========")
    print(f"Total de caracteres: {len(texto)}")

    # 2. Montar requisição
    payload = {
        "content": texto
    }

    # 3. Enviar para FastAPI
    print("\n========== ENVIANDO PARA API ==========")

    try:
        response = requests.post(
            URL,
            json=payload,
            timeout=180
        )

        print(f"HTTP Status: {response.status_code}")

        # 4. Exibir resposta
        print("\n========== RESPOSTA ==========")

        try:
            print(
                json.dumps(
                    response.json(),
                    ensure_ascii=False,
                    indent=4
                )
            )
        except ValueError:
            print(response.text)

        response.raise_for_status()

    except requests.exceptions.RequestException as erro:
        print(f"Erro na requisição: {erro}")


if __name__ == "__main__":
    main()
