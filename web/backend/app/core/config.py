"""Configuration du backend (variables d'environnement et fichier .env).

Aucun parametre de simulation n'est defini ici : les valeurs par defaut viennent
de MATLAB (config/parameters.m).
"""

import os
import shutil
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

# web/backend/app/core/config.py -> parents[2] = web/backend
BACKEND_DIR = Path(__file__).resolve().parents[2]
# web/backend -> web -> racine du projet MATLAB (Intelligent-Handover-Simulator)
DEFAULT_PROJECT_DIR = BACKEND_DIR.parents[1]

# Seuls ces dossiers du projet sont ajoutes au MATLAB Path (jamais genpath(racine) :
# cela inclurait web/frontend/node_modules et .git).
MATLAB_SOURCE_SUBDIRS = ("config", "propagation", "mobility", "handover")

# Fonctions MATLAB necessaires -> dossier ou elles doivent se trouver.
# "matlab_api" designe web/backend/matlab_api.
REQUIRED_FUNCTIONS: dict[str, str] = {
    "parameters": "config",
    "propagation_model": "propagation",
    "calculate_rss": "propagation",
    "calculate_both_rss": "propagation",
    "user_mobility": "mobility",
    "handover_rss": "handover",
    "handover_hysteresis": "handover",
    "api_decode_params": "matlab_api",
    "api_get_number": "matlab_api",
    "api_simulate": "matlab_api",
    "api_run_simulation": "matlab_api",
    "api_analysis": "matlab_api",
}

# Utilise uniquement si MATLAB_ROOT n'est pas defini et si matlab n'est pas dans le PATH.
DEFAULT_MATLAB_ROOT = Path(r"C:\Program Files\MATLAB\R2026b")

DEFAULT_CORS_ORIGINS = ("http://localhost:5173", "http://127.0.0.1:5173")
DEFAULT_CORS_REGEX = r"^http://(localhost|127\.0\.0\.1)(:\d+)?$"


@dataclass(frozen=True)
class Settings:
    backend_dir: Path
    project_dir: Path
    matlab_root: str | None
    matlab_executable: Path | None  # <MATLAB_ROOT>/bin/matlab.exe, lance avec -batch
    matlab_auto_start: bool
    matlab_batch_timeout: float  # duree maximale d'un lancement de MATLAB (s)
    matlab_lock_timeout: float
    cors_origins: tuple[str, ...]
    cors_origin_regex: str

    @property
    def matlab_api_dir(self) -> Path:
        return self.backend_dir / "matlab_api"

    @property
    def results_dir(self) -> Path:
        return self.project_dir / "results"

    @property
    def matlab_path_dirs(self) -> list[Path]:
        """Dossiers ajoutes au MATLAB Path, dans cet ordre."""
        return [self.project_dir / name for name in MATLAB_SOURCE_SUBDIRS] + [self.matlab_api_dir]

    def expected_dir(self, function_name: str) -> Path:
        location = REQUIRED_FUNCTIONS[function_name]
        if location == "matlab_api":
            return self.matlab_api_dir
        return self.project_dir / location


def matlab_executable_name() -> str:
    return "matlab.exe" if os.name == "nt" else "matlab"


def resolve_matlab(root: str | None) -> tuple[str | None, Path | None]:
    """Retourne (MATLAB_ROOT, chemin de l'executable).

    Ordre : MATLAB_ROOT explicite, puis `matlab` dans le PATH, puis le dossier R2026b par defaut.
    L'existence du fichier est verifiee au demarrage du gestionnaire (et dans /api/health),
    pas ici : une configuration incorrecte doit etre signalee, pas masquee.
    """
    name = matlab_executable_name()
    if root:
        return root, Path(root).expanduser() / "bin" / name
    found = shutil.which("matlab")
    if found:
        executable = Path(found)
        return str(executable.parent.parent), executable
    if os.name == "nt" and DEFAULT_MATLAB_ROOT.is_dir():
        return str(DEFAULT_MATLAB_ROOT), DEFAULT_MATLAB_ROOT / "bin" / name
    return None, None


def _env_bool(env: Mapping[str, str], name: str, default: bool) -> bool:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on", "oui"}


def _env_float(env: Mapping[str, str], name: str, default: float) -> float:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"Variable d'environnement {name} invalide : {raw!r}") from exc


def _env_list(env: Mapping[str, str], name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    return tuple(item.strip() for item in raw.split(",") if item.strip())


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Construit les reglages. Sans argument, lit backend/.env puis os.environ."""
    if env is None:
        try:
            from dotenv import load_dotenv

            load_dotenv(BACKEND_DIR / ".env", override=False)
        except ImportError:  # python-dotenv est optionnel a l'execution
            pass
        env = os.environ

    project = Path(env.get("MATLAB_PROJECT_DIR") or DEFAULT_PROJECT_DIR).expanduser()
    try:
        project = project.resolve()
    except OSError:
        pass

    matlab_root, matlab_executable = resolve_matlab((env.get("MATLAB_ROOT") or "").strip() or None)

    return Settings(
        backend_dir=BACKEND_DIR,
        project_dir=project,
        matlab_root=matlab_root,
        matlab_executable=matlab_executable,
        matlab_auto_start=_env_bool(env, "MATLAB_AUTO_START", True),
        matlab_batch_timeout=_env_float(env, "MATLAB_BATCH_TIMEOUT", 180.0),
        matlab_lock_timeout=_env_float(env, "MATLAB_LOCK_TIMEOUT", 120.0),
        cors_origins=_env_list(env, "CORS_ORIGINS", DEFAULT_CORS_ORIGINS),
        cors_origin_regex=(env.get("CORS_ORIGIN_REGEX") or DEFAULT_CORS_REGEX).strip(),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return load_settings()
