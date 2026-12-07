"""Schemas de la comparaison H = 0 / 3 / 5 dB et de la validation."""

from typing import Any, Literal

from pydantic import BaseModel

from .simulation import EngineInfo, HandoverEvent, Metrics, SimulationParams


class AnalysisRequest(SimulationParams):
    """Memes champs que SimulationParams. hysteresis et rssFluctuation sont ignores :
    l'analyse parcourt elle-meme H = 0, 3, 5 dB, avec et sans bruit."""


class CleanRun(BaseModel):
    handoverCount: int
    events: list[HandoverEvent]
    metrics: Metrics


class NoisyRun(BaseModel):
    handoverCount: int
    events: list[HandoverEvent]
    metrics: Metrics


class AnalysisConfig(BaseModel):
    hysteresis: float
    clean: CleanRun
    noisy: NoisyRun


class DiffPoint(BaseModel):
    position: float
    diff: float


class AnalysisResult(BaseModel):
    source: Literal["matlab"] = "matlab"
    resolutionMeters: float
    pingPongSigma: float
    noiseSeed: float
    midpoint: float
    diffCurve: list[DiffPoint]
    configs: list[AnalysisConfig]
    engine: EngineInfo


class ValidationCheck(BaseModel):
    name: str
    hysteresis: float
    kind: Literal["handover_count", "handover_position", "pingpong_count"]
    expected: float
    actual: float | None
    passed: bool


class ValidationReport(BaseModel):
    passed: bool
    source: Literal["matlab"] = "matlab"
    referenceSource: str
    checks: list[ValidationCheck]
    engine: EngineInfo
    details: dict[str, Any] | None = None
