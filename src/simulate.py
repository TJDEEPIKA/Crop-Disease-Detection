from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RecoveryScenario:
    name: str
    expected_recovery_pct: int
    notes: str


def recovery_scenarios(label: str, confidence: float) -> list[RecoveryScenario]:
    """
    Demo recovery simulator based on severity proxy (model confidence) and healthy/disease label.
    Not a medical/agronomic model.
    """
    l = label.lower()
    severity = min(1.0, max(0.0, float(confidence)))

    if "healthy" in l:
        base = 95
    else:
        # If model is very confident about disease, treat as higher severity.
        base = int(round(75 - 35 * severity))

    def clamp(x: int) -> int:
        return max(0, min(100, x))

    return [
        RecoveryScenario(
            name="No action (monitor only)",
            expected_recovery_pct=clamp(base - 20),
            notes="Risk of progression if conditions remain favorable for disease.",
        ),
        RecoveryScenario(
            name="Cultural control (prune + spacing + irrigation timing)",
            expected_recovery_pct=clamp(base + 5),
            notes="Often improves airflow and reduces leaf wetness; low-cost option.",
        ),
        RecoveryScenario(
            name="Integrated (cultural + targeted treatment)",
            expected_recovery_pct=clamp(base + 18),
            notes="Best expected outcome when disease-specific treatment is applied correctly.",
        ),
    ]

