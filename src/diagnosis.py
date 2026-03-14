from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .kb import KBEntry, lookup_kb


@dataclass(frozen=True)
class ParsedLabel:
    crop: str
    disease: str
    is_healthy: bool


def parse_plantvillage_label(label: str) -> ParsedLabel:
    """
    PlantVillage labels commonly look like:
      "Tomato___Early_blight"
      "Grape___healthy"
    """
    raw = (label or "").strip()
    if "___" in raw:
        crop_raw, disease_raw = raw.split("___", 1)
    else:
        # Fallback if a different dataset uses a different scheme.
        crop_raw, disease_raw = "Unknown", raw

    crop = crop_raw.replace("_", " ").strip() or "Unknown"
    disease = disease_raw.replace("_", " ").strip() or "Unknown"
    is_healthy = "healthy" in disease.lower()
    return ParsedLabel(crop=crop, disease=disease, is_healthy=is_healthy)


def severity_from_confidence(is_healthy: bool, confidence: float) -> dict[str, Any]:
    """
    Demo severity heuristic:
    - Healthy: score=0, level=None
    - Diseased: score scales with confidence, level from thresholds
    """
    c = float(confidence)
    c = 0.0 if c != c else c  # NaN guard
    c = max(0.0, min(1.0, c))

    if is_healthy:
        return {"score": 0, "level": "None"}

    score = int(round(100 * c))
    if score >= 85:
        level = "High"
    elif score >= 60:
        level = "Medium"
    else:
        level = "Low"
    return {"score": score, "level": level}


def build_rich_diagnosis(label: str, confidence: float) -> dict[str, Any]:
    parsed = parse_plantvillage_label(label)
    severity = severity_from_confidence(parsed.is_healthy, confidence)

    kb: KBEntry | None = lookup_kb(parsed.crop, parsed.disease)
    if kb is None:
        # Safe generic fallback for any unknown label.
        symptoms = ["Visual symptoms vary. Capture clear close-ups of both sides of leaves and the whole plant."]
        causes = ["Could be pathogen, pest damage, or nutrient imbalance. Confirm with additional context."]
        treatment = [
            "Isolate affected plants where possible and remove heavily infected leaves.",
            "Improve airflow, avoid wet foliage, and consult a local agricultural expert for disease-specific treatment.",
        ]
        prevention = [
            "Use clean tools, remove plant debris, and rotate crops when possible.",
            "Avoid overhead irrigation late in the day; water at soil level.",
        ]
    else:
        symptoms = kb.symptoms
        causes = kb.causes
        treatment = kb.treatment
        prevention = kb.prevention

    return {
        "crop_type": parsed.crop,
        "disease_name": parsed.disease,
        "confidence": float(confidence),
        "severity": severity,
        "symptoms": symptoms,
        "causes": causes,
        "treatment_recommendations": treatment,
        "prevention_methods": prevention,
    }

