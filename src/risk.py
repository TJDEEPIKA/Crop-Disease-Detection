from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MicroClimateInputs:
    temperature_c: float
    humidity_pct: float
    rainfall_mm: float
    leaf_wetness_hours: float


@dataclass(frozen=True)
class RiskResult:
    risk_pct: int
    rationale: str


def micro_climate_risk(inputs: MicroClimateInputs) -> RiskResult:
    """
    Simple, explainable risk heuristic for hackathon demos.
    Not agronomic advice.
    """
    risk = 0.0
    rationale_parts: list[str] = []

    if inputs.humidity_pct >= 85:
        risk += 35
        rationale_parts.append("High humidity favors fungal/bacterial growth.")
    elif inputs.humidity_pct >= 70:
        risk += 20
        rationale_parts.append("Moderate humidity increases risk.")

    if inputs.rainfall_mm >= 10:
        risk += 20
        rationale_parts.append("Recent rainfall increases leaf wetness and spore spread.")
    elif inputs.rainfall_mm >= 2:
        risk += 10
        rationale_parts.append("Light rainfall slightly increases leaf wetness.")

    if inputs.leaf_wetness_hours >= 8:
        risk += 25
        rationale_parts.append("Long leaf-wetness windows support infection cycles.")
    elif inputs.leaf_wetness_hours >= 3:
        risk += 12
        rationale_parts.append("Some leaf wetness increases infection chance.")

    # Temperature: many foliar pathogens thrive in warm range; keep broad.
    if 18 <= inputs.temperature_c <= 30:
        risk += 15
        rationale_parts.append("Temperature is in a common pathogen-friendly range.")
    else:
        risk += 5
        rationale_parts.append("Temperature is less optimal for many pathogens.")

    risk = max(0.0, min(100.0, risk))
    if not rationale_parts:
        rationale_parts.append("Insufficient signal; default baseline.")
    return RiskResult(risk_pct=int(round(risk)), rationale=" ".join(rationale_parts))

