"""Testes sem modelo spaCy completo ou acesso externo."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import networkx as nx

from app.core.graph_loader import carregar_grafo
from app.core.orchestrator import verificar_sentenca
from app.models.schemas import NewsRequest, VerificationResponse


class TestFaktus(unittest.TestCase):
    def setUp(self):
        self.grafo = nx.Graph()
        self.grafo.add_edge("maria", "nota")
        self.grafo.add_edge("pedro", "relatorio")

    def test_media_aritmetica_de_todas_as_triplas(self):
        triplas = [
            ("Maria", "publicar", "nota"),          # tau 1
            ("Pedro", "escrever", "relatorio"),     # tau 1
            ("José", "publicar", "nota"),          # tau 0
        ]
        terminal = io.StringIO()
        with redirect_stdout(terminal):
            tau, texto = verificar_sentenca(
                self.grafo, "Texto com mais de uma tripla.", triplas_brutas=triplas
            )

        self.assertAlmostEqual(tau, 2.0 / 3.0)
        self.assertEqual(texto, "Texto com mais de uma tripla.")
        logs = terminal.getvalue()
        for titulo in (
            "TEXTO SEGMENTADO", "TRIPLAS", "TRIPLAS PÓS-PROCESSADAS",
            "VERIFICAÇÃO NO GRAFO", "RESULTADO FINAL",
        ):
            self.assertIn(titulo, logs)
        self.assertIn("Total de triplas verificadas: 3", logs)
        self.assertIn("τ = 0.000000", logs)

    def test_triplas_vazias_preservam_texto_e_0(self):
        with redirect_stdout(io.StringIO()):
            tau, texto = verificar_sentenca(
                self.grafo, " Texto exato com espaços. ", triplas_brutas=[]
            )
        self.assertEqual(tau, 0.0)
        self.assertEqual(texto, " Texto exato com espaços. ")

    def test_triplas_incompletas_ignoradas(self):
        with redirect_stdout(io.StringIO()):
            tau, _ = verificar_sentenca(
                self.grafo, "Exemplo.",
                triplas_brutas=[("Maria", "", "nota"), ("Maria", "publicar", "nota")],
            )
        self.assertEqual(tau, 1.0)

    def test_extracao_mock_com_sentencas(self):
        extracoes = [
            {"sentence": "Maria publicou uma nota.", "triples": [
                {"subject": "Maria", "predicate": "publicar", "object": "nota"}
            ]},
            {"sentence": "Pedro publicou um relatório.", "triples": [
                {"subject": "Pedro", "predicate": "publicar", "object": "relatorio"}
            ]},
        ]
        buffer = io.StringIO()
        with patch("app.core.orchestrator.extrair_triplas_por_sentenca", return_value=extracoes):
            with redirect_stdout(buffer):
                tau, _ = verificar_sentenca(self.grafo, "Exemplo completo.", nlp=object())
        self.assertEqual(tau, 1.0)
        self.assertIn("Sentença 2: Pedro publicou um relatório.", buffer.getvalue())

    def test_contract_schema_exatamente_dois_campos(self):
        dado = VerificationResponse(sentenca="Texto.", valor_verdade=0.25).model_dump()
        self.assertEqual(dado, {"sentenca": "Texto.", "valor_verdade": 0.25})

    def test_endpoint_exatamente_dois_campos(self):
        from app.main import verify_news
        req = SimpleNamespace(app=SimpleNamespace(
            state=SimpleNamespace(grafo=self.grafo, nlp=object())
        ))
        with patch("app.main.verificar_sentenca", return_value=(0.5, "  Meu texto.  ")):
            resultado = verify_news(NewsRequest(content="  Meu texto.  "), req)
        self.assertEqual(resultado, {"sentenca": "  Meu texto.  ", "valor_verdade": 0.5})

    def test_graph_loader_old_and_new_networkx_formats(self):
        graph = nx.Graph()
        graph.add_edge("maria", "nota")
        with tempfile.TemporaryDirectory() as tmp:
            for key in ("links", "edges"):
                from networkx.readwrite.json_graph import node_link_data
                content = node_link_data(graph, edges=key)
                arq = Path(tmp) / f"{key}.json"
                arq.write_text(json.dumps(content), encoding="utf-8")
                carregado = carregar_grafo(arq)
                self.assertEqual(carregado.number_of_edges(), 1)


if __name__ == "__main__":
    unittest.main()
