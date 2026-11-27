"""Modelos de entrada/saída da FAKTUS."""

from pydantic import BaseModel, Field


class NewsRequest(BaseModel):
    content: str = Field(..., min_length=1, description="Notícia/texto completo")


class ResultadoSentenca(BaseModel):
    sentence: str
    tau_medio: float | None = Field(..., ge=0.0, le=1.0)
    discarded: list[str]


class VerificationResponse(BaseModel):
    sentencas: list[ResultadoSentenca]
