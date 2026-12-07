"""Lecture des resultats de reference (results/*.csv, produits par MATLAB) et validation.

Les CSV sont lus en lecture seule : ils ne sont jamais modifies, et aucune
valeur de reference n'est ecrite en dur dans ce module.
"""

import csv
import re
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.core.errors import ReferenceFileError, ReferenceNotFoundError
from app.core.matlab_manager import MatlabManager
from app.services import analysis_service

HANDOVER_CSV = "handover_comparison.csv"
PINGPONG_CSV = "pingpong_comparison.csv"
PARAMETERS_CSV = "simulation_parameters.csv"
POSITION_TOLERANCE_M = 1e-6

_H_PATTERN = re.compile(r"H\s*=\s*([0-9]+(?:[.,][0-9]+)?)", re.IGNORECASE)


def hysteresis_from_scenario(scenario: str) -> float:
    """'Sans hysteresis' -> 0 ; 'H = 3 dB' -> 3."""
    match = _H_PATTERN.search(scenario)
    if match:
        return float(match.group(1).replace(",", "."))
    if "sans" in scenario.lower():
        return 0.0
    raise ReferenceFileError(f"Scenario de reference non reconnu : {scenario!r}")


def _read_rows(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise ReferenceNotFoundError(
            f"Fichier de reference introuvable : {path}",
            hint="Generez-le avec main.m / tests/test_pingpong.m dans MATLAB, "
            "ou verifiez MATLAB_PROJECT_DIR.",
        )
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            with path.open("r", encoding=encoding, newline="") as handle:
                return [dict(row) for row in csv.DictReader(handle)]
        except UnicodeDecodeError:
            continue
        except OSError as exc:
            raise ReferenceFileError(f"Lecture impossible de {path} : {exc}") from exc
    raise ReferenceFileError(f"Encodage non reconnu pour {path}")


def _number(row: dict[str, str], column: str, path: Path) -> float:
    try:
        return float(str(row[column]).strip().replace(",", "."))
    except (KeyError, ValueError, TypeError) as exc:
        raise ReferenceFileError(f"Colonne '{column}' invalide dans {path.name} : {row}") from exc


def read_handover_reference(results_dir: Path) -> list[dict[str, float]]:
    path = results_dir / HANDOVER_CSV
    rows = _read_rows(path)
    if not rows:
        raise ReferenceFileError(f"{path.name} est vide.")
    return [
        {
            "hysteresis": hysteresis_from_scenario(str(row.get("Scenario", ""))),
            "handovers": int(_number(row, "Nombre_Handovers", path)),
            "position": _number(row, "Position_Handover_m", path),
        }
        for row in rows
    ]


def read_pingpong_reference(results_dir: Path) -> list[dict[str, float]]:
    path = results_dir / PINGPONG_CSV
    rows = _read_rows(path)
    if not rows:
        raise ReferenceFileError(f"{path.name} est vide.")
    return [
        {
            "hysteresis": hysteresis_from_scenario(str(row.get("Scenario", ""))),
            "handovers": int(_number(row, "Nombre_Handovers", path)),
        }
        for row in rows
    ]


def read_parameters_reference(results_dir: Path) -> list[dict[str, Any]]:
    path = results_dir / PARAMETERS_CSV
    rows = _read_rows(path)
    parameters: list[dict[str, Any]] = []
    for row in rows:
        raw_value = str(row.get("Value", "")).strip()
        try:
            value: Any = float(raw_value.replace(",", "."))
        except ValueError:
            value = raw_value
        parameters.append(
            {
                "parameter": str(row.get("Parameter", "")).strip(),
                "value": value,
                "unit": str(row.get("Unit", "")).strip(),
            }
        )
    return parameters


def read_reference(settings: Settings) -> dict[str, Any]:
    """Resultats historiques de MATLAB lus depuis results/*.csv (forme de MATLAB_REFERENCE du frontend)."""
    results_dir = settings.results_dir
    return {
        "label": "MATLAB results files (results/*.csv)",
        "source": "matlab-results-csv",
        "resultsDir": str(results_dir),
        "files": [HANDOVER_CSV, PINGPONG_CSV, PARAMETERS_CSV],
        "handover": read_handover_reference(results_dir),
        "pingPong": read_pingpong_reference(results_dir),
        "parameters": read_parameters_reference(results_dir),
    }


def validate_against_matlab(manager: MatlabManager, settings: Settings) -> dict[str, Any]:
    """Relance MATLAB avec ses parametres par defaut et compare aux CSV de reference.

    Les references ne sont jamais modifiees : en cas d'ecart, le rapport est negatif.
    """
    from app.schemas.simulation import SimulationParams  # import tardif (pydantic)

    reference = read_reference(settings)
    analysis = analysis_service.run_analysis(manager, SimulationParams())
    by_h = {float(c["hysteresis"]): c for c in analysis["configs"]}

    checks: list[dict[str, Any]] = []

    def add(name: str, h: float, kind: str, expected: float, actual: float | None, tol: float) -> None:
        passed = actual is not None and abs(float(actual) - float(expected)) <= tol
        checks.append(
            {
                "name": name,
                "hysteresis": h,
                "kind": kind,
                "expected": float(expected),
                "actual": None if actual is None else float(actual),
                "passed": bool(passed),
            }
        )

    for ref in reference["handover"]:
        h = float(ref["hysteresis"])
        config = by_h.get(h)
        label = f"H = {h:g} dB"
        add(f"{label} : nombre de handovers", h, "handover_count", ref["handovers"],
            config["clean"]["handoverCount"] if config else None, 0)
        add(f"{label} : position du handover (m)", h, "handover_position", ref["position"],
            config["clean"]["metrics"]["firstHandoverPosition"] if config else None, POSITION_TOLERANCE_M)

    for ref in reference["pingPong"]:
        h = float(ref["hysteresis"])
        config = by_h.get(h)
        add(f"H = {h:g} dB : handovers avec bruit (ping-pong)", h, "pingpong_count", ref["handovers"],
            config["noisy"]["handoverCount"] if config else None, 0)

    return {
        "passed": all(c["passed"] for c in checks),
        "source": "matlab",
        "referenceSource": reference["source"],
        "checks": checks,
        "engine": analysis["engine"],
        "details": {
            "pingPongSigma": analysis["pingPongSigma"],
            "noiseSeed": analysis["noiseSeed"],
            "resolutionMeters": analysis["resolutionMeters"],
        },
    }
