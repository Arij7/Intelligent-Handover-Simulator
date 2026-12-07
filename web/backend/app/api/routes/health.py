import os
import platform
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app import __version__
from app.api.deps import get_app_settings, get_manager
from app.core.config import Settings
from app.core.matlab_manager import MatlabManager

router = APIRouter(tags=["health"])


def build_health(manager: MatlabManager, settings: Settings) -> tuple[int, dict[str, Any]]:
    matlab = manager.status()
    ready = matlab["available"]
    path_dirs = [{"path": str(d), "exists": d.is_dir()} for d in settings.matlab_path_dirs]
    body = {
        "status": "ok" if ready else "degraded",
        "backend": {
            "status": "ok",
            "version": __version__,
            "python": platform.python_version(),
        },
        "matlab": matlab,
        "configuration": {
            "projectDir": str(settings.project_dir),
            "projectDirExists": settings.project_dir.is_dir(),
            "matlabApiDir": str(settings.matlab_api_dir),
            "resultsDir": str(settings.results_dir),
            "matlabPathDirs": path_dirs,
            "executionMode": matlab["mode"],
            "matlabRoot": settings.matlab_root,
            "matlabRootExists": os.path.isdir(settings.matlab_root) if settings.matlab_root else None,
            "matlabExecutable": str(settings.matlab_executable) if settings.matlab_executable else None,
            "matlabExecutableExists": bool(settings.matlab_executable and settings.matlab_executable.is_file()),
            "batchTimeoutSeconds": settings.matlab_batch_timeout,
            "autoStart": settings.matlab_auto_start,
        },
    }
    return (200 if ready else 503), body


@router.get(
    "/health",
    summary="Etat du backend et de MATLAB (execution par matlab.exe -batch)",
    responses={503: {"description": "MATLAB indisponible, en cours de verification ou en erreur (le corps detaille l'etat)."}},
)
def health(
    manager: MatlabManager = Depends(get_manager),
    settings: Settings = Depends(get_app_settings),
    start: bool = Query(
        default=False,
        description="Si true et MATLAB non verifie, lance la verification (bloquant, 10 a 30 s).",
    ),
):
    if start and manager.state in {"not_started", "unavailable"}:
        manager.start_safely()
    status_code, body = build_health(manager, settings)
    return JSONResponse(status_code=status_code, content=body)
