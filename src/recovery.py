from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Treatment:
    name: str
    kind: str
    base_effectiveness: float  # 0..1
    typical_days: int


_TREATMENTS: list[Treatment] = [
    Treatment(name="Mancozeb Spray", kind="fungicide", base_effectiveness=0.82, typical_days=6),
    Treatment(name="Chlorothalonil", kind="fungicide", base_effectiveness=0.68, typical_days=9),
    Treatment(name="Copper Fungicide", kind="fungicide", base_effectiveness=0.72, typical_days=7),
    Treatment(name="Cultural Control Only", kind="cultural", base_effectiveness=0.55, typical_days=10),
]


def recovery_simulate(
    crop_type: str,
    disease_name: str,
    severity_level: str,
    weather_risk_pct: int | None = None,
) -> dict[str, Any]:
    """
    Hackathon-grade recovery simulator:
    - Returns treatment options with recovery probability and time.
    - Probabilities are adjusted by severity + optional weather risk.
    """
    sev = (severity_level or "").upper()
    sev_pen = 0.0
    if sev == "LOW":
        sev_pen = 0.05
    elif sev == "MEDIUM":
        sev_pen = 0.15
    elif sev == "HIGH":
        sev_pen = 0.28

    risk_pen = 0.0
    if weather_risk_pct is not None:
        r = max(0, min(100, int(weather_risk_pct)))
        risk_pen = (r / 100.0) * 0.12

    options = []
    for t in _TREATMENTS:
        p = t.base_effectiveness - sev_pen - risk_pen
        p = max(0.05, min(0.95, p))
        days = int(round(t.typical_days + (sev_pen * 10) + (risk_pen * 6)))
        options.append(
            {
                "treatment": t.name,
                "recovery_probability": float(round(p, 3)),
                "recovery_time_days": int(max(1, days)),
                "notes": "Demo simulator. Validate treatments with local agricultural guidance and label directions.",
            }
        )

    # Sort by probability desc
    options.sort(key=lambda x: x["recovery_probability"], reverse=True)
    return {
        "crop_type": crop_type,
        "disease_name": disease_name,
        "severity_level": severity_level,
        "weather_risk_pct": weather_risk_pct,
        "options": options,
    }

