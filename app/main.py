"""API FAKTUS: resultado com somente sentença e valor de verdade."""

import logging
from contextlib import asynccontextmanager

import spacy
from fastapi import FastAPI, HTTPException, Request, Response

from app.core.graph_loader import carregar_grafo
from app.core.orchestrator import verificar_por_sentenca
from app.models.schemas import NewsRequest, VerificationResponse
from app.core.repository import RepositorioAnalises
from app.models.analise import TriplaAvaliada

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
SPACY_MODEL = "pt_core_news_lg"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Carrega grafo e modelo spaCy uma vez, na inicialização da API."""
    app.state.grafo = carregar_grafo()  # data/grafo.json
    app.state.nlp = spacy.load(SPACY_MODEL)
    logger.info("Modelo spaCy carregado: %s", SPACY_MODEL)
    app.state.analises = RepositorioAnalises()
    app.state.analises.inicializar()
    yield


app = FastAPI(
    title="FAKTUS API - IC",
    description="Verificação baseada em grafo de conhecimento, com extração spaCy.",
    version="3.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health_check(request: Request):
    return {
        "status": "healthy",
        "graph_loaded": hasattr(request.app.state, "grafo"),
        "nlp_loaded": hasattr(request.app.state, "nlp"),
    }


@app.post("/verify-news", response_model=VerificationResponse)
def verify_news(payload: NewsRequest, request: Request, response: Response):
    texto = payload.content  # sem strip, para preservar texto_enviado no retorno
    if not texto.strip():
        raise HTTPException(status_code=400, detail="O texto da notícia está vazio.")

    if not hasattr(request.app.state, "grafo") or not hasattr(request.app.state, "nlp"):
        raise HTTPException(status_code=503, detail="Recursos não carregados.")

    try:
        detalhes: list[TriplaAvaliada] = []

        resultado = verificar_por_sentenca(
            grafo=request.app.state.grafo,
            texto=texto,
            nlp=request.app.state.nlp,
            detalhes=detalhes,
        )

        resposta = VerificationResponse(**resultado)
        id_texto = request.app.state.analises.salvar_analise(texto, detalhes)

        logger.info(
            "Análise salva | id_texto=%s | triplas=%d | banco=%s",
            id_texto,
            len(detalhes),
            request.app.state.analises.caminho.resolve(),
        )

        response.headers["X-Id-Texto"] = id_texto
        return resposta

    except Exception as exc:
        logger.exception("Erro ao verificar ou salvar a análise")
        raise HTTPException(
            status_code=500,
            detail="Erro interno de verificação.",
        ) from exc