from __future__ import annotations


def treatment_hint(label: str) -> str:
    """
    Demo-friendly guidance, not medical/agronomic advice.
    Keep it generic and safe for hackathons.
    """
    l = label.lower()
    if "healthy" in l:
        return "Looks healthy. Keep monitoring, avoid overhead irrigation late evening, and maintain balanced nutrition."
    if "blight" in l:
        return "Remove heavily infected leaves, improve airflow, avoid wet foliage, and consider disease-specific fungicide guidance from local agri experts."
    if "rust" in l:
        return "Reduce humidity around canopy, remove infected debris, rotate crops if possible, and consult for rust-specific control measures."
    if "mildew" in l:
        return "Improve ventilation, avoid overcrowding, water at soil level, and consult for mildew-targeted treatment options."
    if "spot" in l:
        return "Prune affected leaves, sanitize tools, avoid splashing water, and confirm disease type before treatment."
    return "Use clear photos and monitor progression. For treatment, consult a local agricultural officer for label-specific guidance."


def short_label(label: str) -> str:
    # PlantVillage labels often look like "Tomato___Late_blight"
    return label.replace("___", " - ").replace("_", " ").strip()

