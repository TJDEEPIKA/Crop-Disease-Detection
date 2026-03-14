from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HelpEntry:
    title: str
    keywords: list[str]
    answer: str


_HELP: list[HelpEntry] = [
    HelpEntry(
        title="Upload Images",
        keywords=["upload", "image", "photo", "diagnose", "scan"],
        answer=(
            "To diagnose a crop issue:\n"
            "1) Open Diagnose\n"
            "2) Tap Pick Images and select 1-4 photos (leaf, stem, fruit, whole plant)\n"
            "3) Tap Run Diagnosis to get crop, disease, severity, symptoms, treatment, and prevention."
        ),
    ),
    HelpEntry(
        title="Crop Health Score",
        keywords=["health score", "score", "confidence"],
        answer=(
            "Crop Health Score is an overall indicator based on model confidence and detected condition.\n"
            "Higher scores generally indicate healthier-looking plants, but always verify in the field."
        ),
    ),
    HelpEntry(
        title="Disease Spread Map",
        keywords=["map", "spread", "hotspot", "heatmap", "community"],
        answer=(
            "The Community Map shows outbreak reports submitted by users.\n"
            "Hotspots are clusters of nearby reports and include a risk level, predicted spread radius, and expected spread time."
        ),
    ),
    HelpEntry(
        title="Reports",
        keywords=["report", "submit", "location", "gps"],
        answer=(
            "After diagnosis, tap Report To Community to store the disease type, GPS location, and timestamp.\n"
            "This helps build the hotspot map for nearby farmers."
        ),
    ),
    HelpEntry(
        title="Recovery Simulator",
        keywords=["recovery", "treatment options", "probability", "days"],
        answer=(
            "Recovery Simulator compares treatment options and estimates recovery probability and time.\n"
            "It is a decision-support feature; always follow local agricultural guidance and product labels."
        ),
    ),
]


def app_help_reply(question: str) -> str | None:
    q = " ".join((question or "").lower().split())
    if not q:
        return None

    # Simple keyword match; returns the most relevant entry.
    best: HelpEntry | None = None
    best_score = 0
    for e in _HELP:
        score = sum(1 for k in e.keywords if k in q)
        if score > best_score:
            best_score = score
            best = e

    if best and best_score >= 1:
        return f"{best.title}\n{best.answer}"
    return None

