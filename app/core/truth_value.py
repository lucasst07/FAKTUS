"""Cálculo do valor de verdade a partir dos caminhos no grafo."""

import logging
import math

import networkx as nx

logger = logging.getLogger(__name__)


def calcular_valor_verdade(grafo: nx.Graph, sujeito: str, objeto: str) -> float:
    """Calcula tau pela soma dos logaritmos dos graus dos nós intermediários.

    Mantém a fórmula utilizada na implementação da IC:
        tau = 1 / (1 + menor_custo)
    O caminho direto não possui nós intermediários e retorna 1.0.
    """
    if grafo is None or not sujeito or not objeto:
        return 0.0

    if sujeito not in grafo or objeto not in grafo:
        return 0.0

    try:
        caminhos = nx.all_shortest_paths(grafo, sujeito, objeto)
        menor_custo = float("inf")

        for caminho in caminhos:
            if len(caminho) <= 2:
                return 1.0

            custo = sum(
                math.log(max(grafo.degree(no), 1))
                for no in caminho[1:-1]
            )
            menor_custo = min(menor_custo, custo)

        if menor_custo == float("inf"):
            return 0.0

        return float(1 / (1 + menor_custo))

    except nx.NetworkXNoPath:
        return 0.0
    except Exception:
        logger.exception("Erro ao calcular valor de verdade")
        return 0.0
