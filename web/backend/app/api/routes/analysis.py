from fastapi import APIRouter, Body, Depends

from app.api.deps import get_manager
from app.core.matlab_manager import MatlabManager
from app.schemas.analysis import AnalysisRequest, AnalysisResult
from app.services import analysis_service

router = APIRouter(tags=["analysis"])


@router.post(
    "/analysis",
    response_model=AnalysisResult,
    summary="Compare H = 0, 3 et 5 dB dans MATLAB",
    description=(
        "Appelle matlab_api/api_analysis.m : pour chaque seuil, une simulation sans bruit et une "
        "simulation avec bruit (experience ping-pong : rng(seed), pingPongSigma). "
        "Valeurs par defaut de l'experience, reprises de tests/test_pingpong.m : seed 42, sigma 1.5 dB."
    ),
    responses={
        422: {"description": "Parametres invalides."},
        503: {"description": "MATLAB indisponible, en cours de verification ou occupe."},
    },
)
def analysis(
    params: AnalysisRequest | None = Body(default=None),
    manager: MatlabManager = Depends(get_manager),
):
    return analysis_service.run_analysis(manager, params if params is not None else AnalysisRequest())
