"""Doubles de test, utilises UNIQUEMENT par les tests marques `unit`.

FakeBatchRunner remplace l'executeur de `matlab.exe -batch` : il lit les fichiers que le
gestionnaire a prepares (job.json, input.json) et ecrit output.json comme le ferait le script
MATLAB, SANS lancer MATLAB. Les donnees renvoyees sont arbitraires (ce ne sont pas des resultats
de simulation) : elles servent a verifier le protocole de fichiers, la mise en forme, la
reconstruction des evenements et la gestion des erreurs.

Rien de ce module n'est importe par l'application.
"""

import json
from collections.abc import Callable
from typing import Any

from app.core.config import Settings
from app.core.matlab_manager import BatchJob, BatchProcessResult


class FakeBatchRunner:
    """Executeur injectable : imite le contrat fichier de matlab -batch."""

    def __init__(
        self,
        settings: Settings,
        handlers: dict[str, Callable[[dict[str, Any]], str]] | None = None,
        missing_functions: tuple[str, ...] = (),
    ):
        self._settings = settings
        self.handlers = handlers or {}
        self.missing_functions = set(missing_functions)
        self.calls: list[tuple[str, dict[str, Any]]] = []  # appels api_* uniquement (pas la verification)
        self.jobs: list[dict[str, Any]] = []  # un instantane par lancement (verification incluse)

    @property
    def probe_count(self) -> int:
        return sum(1 for job in self.jobs if job["job"]["operation"] == "probe")

    def __call__(self, job: BatchJob, timeout: float) -> BatchProcessResult:
        meta = json.loads(job.job_path.read_text(encoding="ascii"))
        self.jobs.append(
            {
                "job": meta,
                "argv": list(job.argv),
                "timeout": timeout,
                "workdir": str(job.workdir),
                "script": job.script_path.read_text(encoding="ascii"),
                "input": job.input_path.read_text(encoding="ascii"),
            }
        )
        if meta["operation"] == "probe":
            envelope = ok_envelope(
                {
                    "version": "99.9.0.0 (RFAKE)",
                    "release": "RFAKE",
                    "functions": [
                        {
                            "name": name,
                            "path": ""
                            if name in self.missing_functions
                            else str(self._settings.expected_dir(name) / f"{name}.m"),
                        }
                        for name in meta["required"]
                    ],
                }
            )
        else:
            payload = json.loads(job.input_path.read_text(encoding="ascii"))
            self.calls.append((meta["operation"], payload))
            envelope = self.handlers[meta["operation"]](payload)  # peut lever (simule un echec)
        job.output_path.write_text(envelope, encoding="utf-8")
        return BatchProcessResult(0)


def ok_envelope(result: dict[str, Any]) -> str:
    return json.dumps({"ok": True, "result": result})


def error_envelope(identifier: str, message: str) -> str:
    return json.dumps({"ok": False, "error": {"identifier": identifier, "message": message}})


def serving_with_changes(n: int, change_indices: list[int]) -> list[int]:
    """Vecteur de cellules commencant a 1 et changeant de cellule aux indices donnes."""
    serving, current = [], 1
    changes = set(change_indices)
    for k in range(n):
        if k in changes:
            current = 2 if current == 1 else 1
        serving.append(current)
    return serving


def make_raw_run(
    change_indices: list[int],
    *,
    n: int = 501,
    step: float = 2.0,
    hysteresis: float = 0.0,
    sigma: float = 0.0,
    bs1: float = 0.0,
    bs2: float = 1000.0,
) -> dict[str, Any]:
    """Sortie brute au format de api_simulate.m (valeurs arbitraires, structure fidele).

    Comme jsonencode, un vecteur d'un seul element est emis comme scalaire.
    """
    serving = serving_with_changes(n, change_indices)
    position = [k * step for k in range(n)]
    handover_positions: Any = [position[k] for k in change_indices]
    if len(handover_positions) == 1:
        handover_positions = handover_positions[0]
    return {
        "algorithm": "handover_rss" if hysteresis == 0 else "handover_hysteresis",
        "time": [k * 0.1 for k in range(n)],
        "position": position,
        "rss1": [-40.0 - 0.1 * k for k in range(n)],
        "rss2": [-90.0 + 0.1 * k for k in range(n)],
        "distance1": [abs(p - bs1) for p in position],
        "distance2": [abs(p - bs2) for p in position],
        "servingCell": [float(s) for s in serving],
        "handoverPositions": handover_positions,
        "handoverCount": len(change_indices),
        "noise": {"sigma": sigma, "seed": 42, "applied": sigma > 0},
        "paramsUsed": {
            "bs1Position": bs1,
            "bs2Position": bs2,
            "startPosition": 0.0,
            "endPosition": 1000.0,
            "ueSpeed": 20.0,
            "timeStep": 0.1,
            "duration": 50.0,
            "frequencyGHz": 2.0,
            "txPower": 43.0,
            "pathLossExponent": 3.5,
            "referenceDistance": 1.0,
            "referencePathLoss": 38.4624,
            "hysteresis": hysteresis,
            "rssFluctuation": sigma,
            "noiseSeed": 42.0,
        },
    }


def make_raw_analysis(
    clean_changes: dict[int, list[int]],
    noisy_changes: dict[int, list[int]],
    *,
    n: int = 501,
    step: float = 2.0,
    sigma: float = 1.5,
) -> dict[str, Any]:
    """Sortie brute au format de api_analysis.m (valeurs arbitraires, structure fidele)."""
    configs = []
    for h in (0, 3, 5):
        configs.append(
            {
                "hysteresis": h,
                "clean": make_raw_run(clean_changes[h], n=n, step=step, hysteresis=h),
                "noisy": make_raw_run(noisy_changes[h], n=n, step=step, hysteresis=h, sigma=sigma),
            }
        )
    return {
        "hysteresisValues": [0, 3, 5],
        "pingPongSigma": sigma,
        "noiseSeed": 42,
        "configs": configs,
    }
