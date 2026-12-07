"""Schemas de la simulation.

Entree : les noms de champs sont ceux du frontend React (DEFAULT_PARAMS de
simulationConfig.js). Tous les champs sont optionnels : un champ absent prend la
valeur par defaut definie dans MATLAB (config/parameters.m), jamais dans Python.
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SimulationParams(BaseModel):
    """Parametres envoyes par l'interface. Les champs inconnus sont ignores."""

    model_config = ConfigDict(extra="ignore", allow_inf_nan=False)

    # Scenario
    bs1Position: float | None = Field(default=None, ge=-1e6, le=1e6, description="Position de BS1 (m)")
    bs2Position: float | None = Field(default=None, ge=-1e6, le=1e6, description="Position de BS2 (m)")
    startPosition: float | None = Field(default=None, ge=-1e6, le=1e6, description="Position initiale de l'UE (m)")
    endPosition: float | None = Field(default=None, ge=-1e6, le=1e6, description="Position finale de l'UE (m)")
    ueSpeed: float | None = Field(default=None, gt=0, le=1000, description="Vitesse de l'UE (m/s)")
    timeStep: float | None = Field(default=None, gt=0, le=10, description="Pas de simulation (s)")
    duration: float | None = Field(
        default=None, gt=0, le=1e6, description="Duree (s). Par defaut : distance / vitesse"
    )

    # Radio
    txPower: float | None = Field(default=None, ge=-100, le=100, description="Puissance d'emission (dBm)")
    frequencyGHz: float | None = Field(default=None, gt=0, le=300, description="Frequence (GHz)")
    pathLossExponent: float | None = Field(default=None, gt=0, le=10, description="Exposant de perte n")
    referenceDistance: float | None = Field(default=None, gt=0, le=1e4, description="Distance de reference d0 (m)")

    # Handover et bruit
    hysteresis: float | None = Field(default=None, ge=0, le=50, description="Seuil d'hysteresis H (dB)")
    rssFluctuation: float | None = Field(
        default=None, ge=0, le=50, description="Ecart-type de la fluctuation du RSS (dB), 0 = aucune"
    )
    pingPongSigma: float | None = Field(
        default=None, gt=0, le=50, description="Ecart-type du bruit de l'experience ping-pong (dB). Defaut MATLAB : 1.5"
    )
    noiseSeed: int | None = Field(
        default=None, ge=0, le=4294967295, description="Graine rng(seed) du bruit. Defaut MATLAB : 42"
    )

    @model_validator(mode="after")
    def _check_consistency(self) -> "SimulationParams":
        if (
            self.startPosition is not None
            and self.endPosition is not None
            and self.endPosition <= self.startPosition
        ):
            raise ValueError("endPosition doit etre strictement superieure a startPosition.")
        if (
            self.bs1Position is not None
            and self.bs2Position is not None
            and self.bs1Position == self.bs2Position
        ):
            raise ValueError("bs1Position et bs2Position doivent etre differentes.")
        return self

    def to_matlab_payload(self) -> dict[str, Any]:
        """Seuls les champs fournis sont envoyes a MATLAB ; les autres restent ceux de parameters.m."""
        return self.model_dump(exclude_none=True)


# ------------------------------------------------------------------ sortie


class Sample(BaseModel):
    time: float
    position: float
    rss1: float
    rss2: float
    distance1: float
    distance2: float
    serving: int


class HandoverEvent(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str
    index: int
    time: float
    position: float
    from_: int = Field(alias="from", description="Cellule source (1 ou 2)")
    to: int = Field(description="Cellule cible (1 ou 2)")
    rss1: float
    rss2: float
    hysteresis: float


class Metrics(BaseModel):
    handoverCount: int
    positions: list[float]
    firstHandoverPosition: float | None
    handoverDelay: float | None
    pingPongCount: int
    meanServingRss: float
    minServingRss: float


class EngineInfo(BaseModel):
    matlabVersion: str | None = None
    matlabRelease: str | None = None
    elapsedMs: float


class NoiseInfo(BaseModel):
    sigma: float
    seed: float
    applied: bool


class SimulationResult(BaseModel):
    source: Literal["matlab"] = "matlab"
    algorithm: str
    samples: list[Sample]
    events: list[HandoverEvent]
    handoverCount: int
    metrics: Metrics
    noise: NoiseInfo
    paramsUsed: dict[str, float]
    engine: EngineInfo
