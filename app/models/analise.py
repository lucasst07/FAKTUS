"""Dados internos produzidos pela verificação e usados na persistência."""
from dataclasses import dataclass


@dataclass(frozen=True)
class TriplaAvaliada:
    sentenca: str
    tripla: tuple[str, str, str]
    valor_de_verdade: float
