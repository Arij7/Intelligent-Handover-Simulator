"""Application FastAPI : React -> FastAPI -> MatlabManager -> matlab.exe -batch -> MATLAB."""

import logging
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api import api_router
from app.core.config import Settings, get_settings
from app.core.errors import IHSError
from app.core.matlab_manager import MatlabManager

log = logging.getLogger("ihs.app")

DESCRIPTION = (
    "API intermediaire entre l'interface React et le simulateur MATLAB existant. "
    "Aucun calcul de simulation n'est fait en Python : tous les resultats des endpoints de "
    "simulation viennent de MATLAB, execute par `matlab.exe -batch`. Si MATLAB est indisponible, l'API repond HTTP 503 ; "
    "elle ne bascule jamais sur un autre moteur."
)


def create_app(settings: Settings | None = None, manager: MatlabManager | None = None) -> FastAPI:
    """Fabrique de l'application (parametrable pour les tests)."""
    settings = settings or get_settings()
    manager = manager or MatlabManager(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if settings.matlab_auto_start and manager.state == "not_started":
            # Verification de MATLAB en arriere-plan : l'API repond tout de suite (/api/health indique "starting").
            threading.Thread(target=manager.start_safely, name="matlab-startup", daemon=True).start()
        yield
        manager.shutdown()

    app = FastAPI(
        title="Intelligent Handover Simulator API",
        version=__version__,
        description=DESCRIPTION,
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.matlab_manager = manager

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_origin_regex=settings.cors_origin_regex,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    @app.exception_handler(IHSError)
    async def handle_ihs_error(_request: Request, exc: IHSError) -> JSONResponse:
        body = {"detail": exc.message, "code": exc.code, "hint": exc.hint}
        identifier = getattr(exc, "identifier", "")
        if identifier:
            body["matlabIdentifier"] = identifier
        return JSONResponse(status_code=exc.http_status, content=body)

    app.include_router(api_router)

    @app.get("/", include_in_schema=False)
    def root() -> dict[str, str]:
        return {"name": "Intelligent Handover Simulator API", "docs": "/docs", "health": "/api/health"}

    return app


app = create_app()
