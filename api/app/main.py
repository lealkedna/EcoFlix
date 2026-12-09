"""Ponto de entrada da API EcoFlix."""
import os
from contextlib import asynccontextmanager
from http import HTTPStatus
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from .database import init_db
from .routers import recursos

WEB_DIR = Path(__file__).resolve().parents[2] / "web"
DEFAULT_DB = Path(__file__).resolve().parents[1] / "ecoflix.db"


def problem(status: int, detail: str | None) -> JSONResponse:
    """Resposta de erro no formato Problem Details (RFC 9457)."""
    return JSONResponse(
        status_code=status,
        media_type="application/problem+json",
        content={"type": "about:blank", "title": HTTPStatus(status).phrase,
                 "status": status, "detail": detail},
    )


def create_app(db_path: str | None = None) -> FastAPI:
    db_path = db_path or os.getenv("ECOFLIX_DB", str(DEFAULT_DB))

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        init_db(db_path)  # recria o banco com o seed a cada inicialização
        yield

    app = FastAPI(
        title="EcoFlix API",
        version="1.0.0",
        description="Catálogo de recursos educacionais abertos sobre sustentabilidade, "
                    "organizados pelos Objetivos de Desenvolvimento Sustentável (ODS).",
        lifespan=lifespan,
    )
    app.state.db_path = db_path

    app.add_middleware(
        CORSMiddleware,
        allow_origins=os.getenv("ECOFLIX_CORS", "http://localhost:8000,http://127.0.0.1:8000").split(","),
        allow_methods=["GET"],
    )

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException):
        return problem(exc.status_code, exc.detail)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        partes = [f"{'.'.join(str(p) for p in e['loc'][1:])}: {e['msg']}" for e in exc.errors()]
        return problem(422, "; ".join(partes))

    @app.exception_handler(Exception)
    async def unexpected_error(_: Request, exc: Exception):
        return problem(500, "Erro interno. Tente novamente mais tarde.")

    @app.get("/api/v1/health", tags=["Infra"], summary="Verificar se a API está no ar")
    def health():
        return {"status": "ok"}

    app.include_router(recursos.router)
    if WEB_DIR.exists():
        app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
    return app


app = create_app()
