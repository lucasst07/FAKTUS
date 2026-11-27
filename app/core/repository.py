"""Armazenamento local de análises da FAKTUS em SQLite."""
import csv
import json
import sqlite3
from collections.abc import Iterable
from contextlib import closing
from itertools import chain
from pathlib import Path
from typing import TextIO
from uuid import uuid4

from app.models.analise import TriplaAvaliada


BANCO_PADRAO = Path(__file__).resolve().parents[2] / "data" / "faktus.sqlite3"


class RepositorioAnalises:
    def __init__(self, caminho: str | Path = BANCO_PADRAO):
        self.caminho = Path(caminho)

    def _conectar(self) -> sqlite3.Connection:
        """Cada operação usa sua própria conexão, inclusive em requisições simultâneas."""
        conn = sqlite3.connect(self.caminho, timeout=30)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        return conn

    def inicializar(self) -> None:
        """Cria o diretório e o esquema. Pode ser chamado a cada inicialização."""
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._conectar()) as conn, conn:
            conn.executescript("""
                BEGIN;
                CREATE TABLE IF NOT EXISTS textos_analisados (
                    id_texto TEXT NOT NULL PRIMARY KEY,
                    texto TEXT NOT NULL,
                    valor_de_verdade_medio REAL CHECK (valor_de_verdade_medio BETWEEN 0 AND 1),
                    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS detalhes_triplas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_texto TEXT NOT NULL REFERENCES textos_analisados(id_texto) ON DELETE CASCADE,
                    sentenca TEXT NOT NULL,
                    tripla TEXT NOT NULL,
                    valor_de_verdade REAL NOT NULL CHECK (valor_de_verdade BETWEEN 0 AND 1)
                );
                CREATE INDEX IF NOT EXISTS idx_detalhes_id_texto ON detalhes_triplas(id_texto);
            """)

    def salvar_analise(self, texto: str, detalhes: Iterable[TriplaAvaliada]) -> str:
        """Confirma texto, detalhes e média juntos. Uma exceção desfaz as inserções."""
        id_texto = str(uuid4())
        with closing(self._conectar()) as conn, conn:
            conn.execute("INSERT INTO textos_analisados (id_texto, texto) VALUES (?, ?)",
                         (id_texto, texto))
            conn.executemany("""
                INSERT INTO detalhes_triplas (id_texto, sentenca, tripla, valor_de_verdade)
                VALUES (?, ?, ?, ?)
            """, ((id_texto, d.sentenca, json.dumps(d.tripla, ensure_ascii=False),
                   float(d.valor_de_verdade)) for d in detalhes))
            # AVG considera cada registro (inclusive τ=0) e devolve NULL para zero linhas.
            conn.execute("""
                UPDATE textos_analisados SET valor_de_verdade_medio = (
                    SELECT AVG(valor_de_verdade) FROM detalhes_triplas WHERE id_texto = ?
                ) WHERE id_texto = ?
            """, (id_texto, id_texto))
        return id_texto

    def consultar_analise(self, id_texto: str) -> dict | None:
        """Recupera o texto e suas triplas na ordem de inserção, numa única leitura."""
        with closing(self._conectar()) as conn:
            linhas = conn.execute("""
                SELECT t.*, d.id, d.sentenca, d.tripla, d.valor_de_verdade
                FROM textos_analisados AS t
                LEFT JOIN detalhes_triplas AS d ON d.id_texto = t.id_texto
                WHERE t.id_texto = ? ORDER BY d.id
            """, (id_texto,))
            primeira = linhas.fetchone()
            if primeira is None:
                return None
            resultado = {nome: primeira[nome] for nome in
                         ("id_texto", "texto", "valor_de_verdade_medio", "criado_em")}
            detalhes = []
            if primeira["id"] is not None:
                for linha in chain((primeira,), linhas):
                    detalhes.append({"id": linha["id"], "sentenca": linha["sentenca"],
                                     "tripla": json.loads(linha["tripla"]),
                                     "valor_de_verdade": linha["valor_de_verdade"]})
            resultado["detalhes_triplas"] = detalhes
            return resultado

    def exportar_csv(self, destino: TextIO) -> None:
        """Exporta uma linha por tripla e inclui textos sem triplas com campos vazios."""
        with closing(self._conectar()) as conn:
            linhas = conn.execute("""
                SELECT t.id_texto, t.texto, t.valor_de_verdade_medio, t.criado_em,
                       d.id AS id_tripla, d.sentenca, d.tripla, d.valor_de_verdade
                FROM textos_analisados AS t
                LEFT JOIN detalhes_triplas AS d ON d.id_texto = t.id_texto
                ORDER BY t.criado_em, t.id_texto, d.id
            """)
            writer = csv.writer(destino)
            writer.writerow([coluna[0] for coluna in linhas.description])
            writer.writerows(linhas)
