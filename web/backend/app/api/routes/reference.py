from typing import Any

from fastapi import APIRouter, Depends

from app.api.deps import get_app_settings, get_manager
from app.core.config import Settings
from app.core.matlab_manager import MatlabManager
from app.schemas.analysis import ValidationReport
from app.services import reference_service

router = APIRouter(tags=["reference"])


@router.get(
    "/reference",
    summary="Resultats de reference lus dans results/*.csv",
    description="Lecture seule des CSV produits par MATLAB. Ne necessite pas que MATLAB soit demarre.",
    responses={404: {"description": "Fichier CSV introuvable."}},
)
def reference(settings: Settings = Depends(get_app_settings)) -> dict[str, Any]:
    return reference_service.read_reference(settings)


@router.get(
    "/validate",
    response_model=ValidationReport,
    summary="Compare un calcul MATLAB actuel aux CSV de reference",
    description=(
        "Relance MATLAB avec ses parametres par defaut et verifie : nombre et position des handovers "
        "(H = 0, 3, 5 dB) et nombre de handovers de l'experience ping-pong. "
        "Les references ne sont jamais modifiees ; en cas d'ecart, `passed` vaut false."
    ),
    responses={503: {"description": "MATLAB indisponible (executable, dossiers ou licence)."}},
)
def validate(
    manager: MatlabManager = Depends(get_manager),
    settings: Settings = Depends(get_app_settings),
):
    return reference_service.validate_against_matlab(manager, settings)
