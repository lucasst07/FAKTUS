"""Carregamento único do grafo a partir de data/grafo.json."""

import json
import logging
from pathlib import Path

import networkx as nx
from networkx.readwrite import json_graph

logger = logging.getLogger(__name__)

# .../app/core/graph_loader.py -> .../data/grafo.json
CAMINHO_GRAFO = Path(__file__).resolve().parents[2] / "data" / "grafo.json"


def carregar_grafo(caminho: str | Path | None = None) -> nx.Graph:
    arquivo = Path(caminho) if caminho is not None else CAMINHO_GRAFO

    if not arquivo.is_file():
        raise FileNotFoundError(
            f"Grafo não encontrado em {arquivo}. "
            "Copie seu grafo NetworkX (node-link JSON) para data/grafo.json."
        )

    with arquivo.open("r", encoding="utf-8") as f:
        conteudo = json.load(f)

    if not isinstance(conteudo, dict) or "nodes" not in conteudo:
        raise ValueError("Formato inválido: esperado JSON node-link do NetworkX.")

    # Compatível com node_link_data de versões anteriores (links)
    # e recentes (edges) do NetworkX.
    campo_arestas = "links" if "links" in conteudo else "edges"
    if campo_arestas not in conteudo:
        raise ValueError("Formato inválido: faltou 'links' ou 'edges' no grafo.")

    grafo = json_graph.node_link_graph(conteudo, edges=campo_arestas)
    if grafo.number_of_nodes() == 0:
        raise ValueError(f"O grafo {arquivo} não possui nós.")

    logger.info(
        "Grafo carregado: %s | nós=%d | arestas=%d",
        arquivo,
        grafo.number_of_nodes(),
        grafo.number_of_edges(),
    )
    return grafo
