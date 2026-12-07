"""Exceptions metier du backend, converties en reponses HTTP dans app/main.py."""


class IHSError(Exception):
    """Erreur de base : porte un code HTTP, un code applicatif et un conseil."""

    http_status = 500
    code = "error"

    def __init__(self, message: str, *, hint: str | None = None):
        super().__init__(message)
        self.message = message
        self.hint = hint


class MatlabUnavailableError(IHSError):
    """MATLAB (executable, dossiers, licence) indisponible ou en cours de verification -> HTTP 503."""

    http_status = 503
    code = "matlab_unavailable"


class MatlabBusyError(MatlabUnavailableError):
    """Le moteur est occupe par un autre calcul (verrou non obtenu a temps) -> HTTP 503."""

    code = "matlab_busy"


class MatlabCallError(IHSError):
    """MATLAB a signale une erreur pendant le calcul -> HTTP 500."""

    http_status = 500
    code = "matlab_error"

    def __init__(self, message: str, *, identifier: str = "", hint: str | None = None):
        super().__init__(message, hint=hint)
        self.identifier = identifier


class MatlabTimeoutError(MatlabCallError):
    """Le processus MATLAB a depasse MATLAB_BATCH_TIMEOUT et a ete arrete -> HTTP 504."""

    http_status = 504
    code = "matlab_timeout"


class MatlabFunctionNotAllowedError(MatlabCallError):
    """Fonction MATLAB hors liste autorisee (erreur de programmation, jamais atteinte par l'API)."""

    http_status = 500
    code = "matlab_function_not_allowed"


class MatlabInvalidParamsError(MatlabCallError):
    """MATLAB a refuse les parametres (identifiant IHS:invalidParams) -> HTTP 422."""

    http_status = 422
    code = "invalid_parameters"


class InconsistentResultError(IHSError):
    """Les sorties MATLAB sont incoherentes entre elles -> HTTP 500."""

    http_status = 500
    code = "inconsistent_matlab_result"


class ReferenceFileError(IHSError):
    """Fichier CSV de reference illisible ou mal forme -> HTTP 500."""

    http_status = 500
    code = "reference_invalid"


class ReferenceNotFoundError(ReferenceFileError):
    """Fichier CSV de reference introuvable -> HTTP 404."""

    http_status = 404
    code = "reference_not_found"
