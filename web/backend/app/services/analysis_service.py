"""Service d'analyse : comparaison H = 0 / 3 / 5 dB, sans puis avec bruit.

Tous les calculs sont faits par MATLAB (matlab_api/api_analysis.m, qui appelle les
fonctions du projet). Ce module ne fait que mettre en forme la reponse.
"""

from typing import TYPE_CHECKING, Any

from app.core.errors import InconsistentResultError
from app.core.matlab_manager import MatlabManager
from app.services.simulation_service import as_list, build_run, engine_info

if TYPE_CHECKING:  # pragma: no cover
    from app.schemas.simulation import SimulationParams


def build_analysis(raw: dict[str, Any]) -> dict[str, Any]:
    """Transforme la sortie brute de api_analysis.m en structure attendue par le frontend."""
    raw_configs = as_list(raw.get("configs"))
    if not raw_configs:
        raise InconsistentResultError("La reponse MATLAB ne contient aucune configuration.")

    configs: list[dict[str, Any]] = []
    for raw_config in raw_configs:
        clean = build_run(raw_config["clean"])
        noisy = build_run(raw_config["noisy"])
        configs.append(
            {
                "hysteresis": float(raw_config["hysteresis"]),
                "clean": {
                    "handoverCount": clean["handoverCount"],
                    "events": clean["events"],
                    "metrics": clean["metrics"],
                    "_samples": clean["samples"],
                    "_paramsUsed": clean["paramsUsed"],
                },
                "noisy": {
                    "handoverCount": noisy["handoverCount"],
                    "events": noisy["events"],
                    "metrics": noisy["metrics"],
                },
            }
        )

    # Courbe RSS2 - RSS1 issue de la simulation sans bruit du premier seuil (H = 0).
    baseline = configs[0]["clean"]
    diff_curve = [
        {"position": round(s["position"], 1), "diff": round(s["rss2"] - s["rss1"], 2)}
        for s in baseline["_samples"]
    ]
    used = baseline["_paramsUsed"]
    for config in configs:
        del config["clean"]["_samples"]
        del config["clean"]["_paramsUsed"]

    return {
        "source": "matlab",
        "resolutionMeters": used["ueSpeed"] * used["timeStep"],
        "pingPongSigma": float(raw["pingPongSigma"]),
        "noiseSeed": float(raw["noiseSeed"]),
        "midpoint": (used["bs1Position"] + used["bs2Position"]) / 2.0,
        "diffCurve": diff_curve,
        "configs": configs,
    }


def run_analysis(manager: MatlabManager, params: "SimulationParams") -> dict[str, Any]:
    """Compare H = 0, 3 et 5 dB (sans bruit, puis avec bruit) dans MATLAB."""
    raw, elapsed_ms = manager.call_json("api_analysis", params.to_matlab_payload())
    try:
        result = build_analysis(raw)
    except (KeyError, TypeError) as exc:
        raise InconsistentResultError(f"Reponse d'analyse MATLAB incomplete : {exc!r}") from exc
    result["engine"] = engine_info(manager, elapsed_ms)
    return result
