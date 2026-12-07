from fastapi import APIRouter, Body, Depends

from app.api.deps import get_manager
from app.core.matlab_manager import MatlabManager
from app.schemas.simulation import SimulationParams, SimulationResult
from app.services import simulation_service

router = APIRouter(tags=["simulation"])

_ERRORS = {
    422: {"description": "Parametres invalides (validation FastAPI ou refus de MATLAB)."},
    503: {"description": "MATLAB indisponible, en cours de verification ou occupe."},
    504: {"description": "Le processus MATLAB a depasse MATLAB_BATCH_TIMEOUT et a ete arrete."},
}


@router.post(
    "/simulations/run",
    response_model=SimulationResult,
    summary="Execute une simulation dans MATLAB",
    description=(
        "Appelle matlab_api/api_run_simulation.m, qui utilise parameters, user_mobility, "
        "calculate_both_rss et handover_rss / handover_hysteresis. Retourne la trace complete "
        "calculee par MATLAB ; le frontend la rejoue en animation. "
        "Les champs omis prennent les valeurs de config/parameters.m."
    ),
    responses=_ERRORS,
)
def run_simulation(
    params: SimulationParams | None = Body(default=None),
    manager: MatlabManager = Depends(get_manager),
):
    return simulation_service.run_simulation(manager, params if params is not None else SimulationParams())
