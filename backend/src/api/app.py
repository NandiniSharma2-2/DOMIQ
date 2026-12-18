from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Request, status

from backend.src.api.predictor import (
    MODEL_NAME,
    ModelLoadError,
    TransformerPredictor,
)
from backend.src.api.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    HealthResponse,
)
from backend.src.embeddings.char_tokenizer import DomainTokenizerError


def create_app(predictor: TransformerPredictor | None = None) -> FastAPI:
    service = predictor or TransformerPredictor()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.predictor = service
        app.state.model_load_error = None
        try:
            service.load()
        except ModelLoadError as exc:
            app.state.model_load_error = str(exc)
        yield

    app = FastAPI(
        title="DOMIQ DGA Investigation API",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.predictor = service
    app.state.model_load_error = None

    @app.get("/health", response_model=HealthResponse)
    async def health(request: Request) -> HealthResponse:
        predictor = request.app.state.predictor
        if predictor.loaded:
            load_status = "loaded"
            identifier = predictor.model_identifier
        elif getattr(request.app.state, "model_load_error", None):
            load_status = "load_failed"
            identifier = "not_available"
        else:
            load_status = "not_loaded"
            identifier = "not_available"

        return HealthResponse(
            api_status="ok",
            model_loading_status=load_status,
            model_name=MODEL_NAME,
            model_identifier=identifier,
        )

    @app.post("/analyze", response_model=AnalyzeResponse)
    async def analyze(
        request: Request,
        payload: AnalyzeRequest,
    ) -> AnalyzeResponse:
        predictor = request.app.state.predictor
        if not predictor.loaded:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The Transformer model is unavailable.",
            )
        try:
            result = predictor.analyze(payload.domain)
        except DomainTokenizerError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=str(exc),
            ) from exc
        except ModelLoadError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="The Transformer model is unavailable.",
            ) from exc
        return AnalyzeResponse.model_validate(result)

    return app


app = create_app()
