"""Service de simulation.

Le calcul est fait par MATLAB (matlab_api/api_run_simulation.m). Ce module :
  1. envoie les parametres a MATLAB,
  2. met en forme les vecteurs renvoyes (echantillons),
  3. reconstruit la liste des evenements de handover a partir du vecteur
     serving_cell et verifie qu'elle est coherente avec handover_positions
     et handover_count produits par les fonctions MATLAB.

Il n'implemente aucun modele physique ni aucune decision de handover.
"""

import math
from typing import TYPE_CHECKING, Any

from app.core.errors import InconsistentResultError
from app.core.matlab_manager import MatlabManager

if TYPE_CHECKING:  # pragma: no cover
    from app.schemas.simulation import SimulationParams

POSITION_TOLERANCE_M = 1e-6


def as_list(value: Any) -> list[Any]:
    """MATLAB jsonencode renvoie un scalaire pour un vecteur d'un seul element."""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _floats(raw: dict[str, Any], key: str) -> list[float]:
    try:
        return [float(v) for v in as_list(raw.get(key))]
    except (TypeError, ValueError) as exc:
        raise InconsistentResultError(f"Champ MATLAB '{key}' non numerique : {exc}") from exc


def reconstruct_events(
    time: list[float],
    position: list[float],
    rss1: list[float],
    rss2: list[float],
    serving: list[int],
    hysteresis: float,
) -> list[dict[str, Any]]:
    """Un evenement par changement de cellule dans le vecteur serving_cell."""
    events: list[dict[str, Any]] = []
    for k in range(1, len(serving)):
        if serving[k] != serving[k - 1]:
            index = len(events) + 1
            events.append(
                {
                    "id": f"ho-{index}",
                    "index": index,
                    "time": time[k],
                    "position": position[k],
                    "from": serving[k - 1],
                    "to": serving[k],
                    "rss1": rss1[k],
                    "rss2": rss2[k],
                    "hysteresis": hysteresis,
                }
            )
    return events


def compute_metrics(
    events: list[dict[str, Any]],
    rss1: list[float],
    rss2: list[float],
    serving: list[int],
    midpoint: float,
) -> dict[str, Any]:
    """Statistiques sur les sorties MATLAB (memes definitions que le mode Demo JS)."""
    serving_rss = [rss1[k] if serving[k] == 1 else rss2[k] for k in range(len(serving))]
    first = events[0]["position"] if events else None
    return {
        "handoverCount": len(events),
        "positions": [e["position"] for e in events],
        "firstHandoverPosition": first,
        "handoverDelay": (first - midpoint) if first is not None else None,
        "pingPongCount": sum(
            1 for i in range(1, len(events)) if events[i]["to"] == events[i - 1]["from"]
        ),
        "meanServingRss": math.fsum(serving_rss) / len(serving_rss),
        "minServingRss": min(serving_rss),
    }


def build_run(raw: dict[str, Any]) -> dict[str, Any]:
    """Transforme la sortie brute de api_simulate.m en reponse structuree (sans calcul physique)."""
    time = _floats(raw, "time")
    position = _floats(raw, "position")
    rss1 = _floats(raw, "rss1")
    rss2 = _floats(raw, "rss2")
    distance1 = _floats(raw, "distance1")
    distance2 = _floats(raw, "distance2")
    serving_raw = _floats(raw, "servingCell")

    n = len(position)
    lengths = {len(time), len(rss1), len(rss2), len(distance1), len(distance2), len(serving_raw)}
    if n < 2 or lengths != {n}:
        raise InconsistentResultError(
            "Vecteurs MATLAB de longueurs incoherentes ou trop courts "
            f"(position={n}, autres={sorted(lengths)})."
        )
    serving = [int(round(v)) for v in serving_raw]
    if any(s not in (1, 2) for s in serving):
        raise InconsistentResultError("serving_cell contient une valeur differente de 1 ou 2.")

    used = raw.get("paramsUsed")
    if not isinstance(used, dict):
        raise InconsistentResultError("La reponse MATLAB ne contient pas 'paramsUsed'.")
    try:
        hysteresis = float(used["hysteresis"])
        midpoint = (float(used["bs1Position"]) + float(used["bs2Position"])) / 2.0
    except (KeyError, TypeError, ValueError) as exc:
        raise InconsistentResultError(f"'paramsUsed' incomplet : {exc}") from exc

    events = reconstruct_events(time, position, rss1, rss2, serving, hysteresis)

    # Controle croise avec les sorties de handover_rss / handover_hysteresis.
    matlab_positions = _floats(raw, "handoverPositions")
    matlab_count = int(round(float(raw.get("handoverCount", -1))))
    if matlab_count != len(events) or len(matlab_positions) != len(events):
        raise InconsistentResultError(
            f"Evenements reconstruits ({len(events)}) differents de handover_count MATLAB "
            f"({matlab_count}, {len(matlab_positions)} positions)."
        )
    for event, matlab_position in zip(events, matlab_positions):
        if abs(event["position"] - matlab_position) > POSITION_TOLERANCE_M:
            raise InconsistentResultError(
                f"Position du handover #{event['index']} reconstruite ({event['position']}) "
                f"differente de handover_positions MATLAB ({matlab_position})."
            )

    samples = [
        {
            "time": time[k],
            "position": position[k],
            "rss1": rss1[k],
            "rss2": rss2[k],
            "distance1": distance1[k],
            "distance2": distance2[k],
            "serving": serving[k],
        }
        for k in range(n)
    ]
    return {
        "algorithm": str(raw.get("algorithm", "")),
        "samples": samples,
        "events": events,
        "handoverCount": len(events),
        "metrics": compute_metrics(events, rss1, rss2, serving, midpoint),
        "noise": raw.get("noise") or {"sigma": 0.0, "seed": 0, "applied": False},
        "paramsUsed": {k: float(v) for k, v in used.items()},
    }


def engine_info(manager: MatlabManager, elapsed_ms: float) -> dict[str, Any]:
    status = manager.status()
    return {
        "matlabVersion": status.get("version"),
        "matlabRelease": status.get("release"),
        "elapsedMs": round(elapsed_ms, 1),
    }


def run_simulation(manager: MatlabManager, params: "SimulationParams") -> dict[str, Any]:
    """Execute une simulation reelle dans MATLAB et retourne la trace complete."""
    raw, elapsed_ms = manager.call_json("api_run_simulation", params.to_matlab_payload())
    result = build_run(raw)
    result["source"] = "matlab"
    result["engine"] = engine_info(manager, elapsed_ms)
    return result
