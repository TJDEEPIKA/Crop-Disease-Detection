from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class KBEntry:
    crop: str
    disease: str
    symptoms: list[str]
    causes: list[str]
    treatment: list[str]
    prevention: list[str]


_KB: list[KBEntry] = [
    KBEntry(
        crop="Tomato",
        disease="Early blight",
        symptoms=[
            "Dark brown spots with concentric rings (target-like) on older leaves.",
            "Yellowing around lesions; leaves may drop in severe cases.",
        ],
        causes=[
            "Fungal pathogen (commonly Alternaria spp.) favored by warm, humid conditions.",
            "Spread via splashing water and infected plant debris.",
        ],
        treatment=[
            "Remove heavily infected leaves; disinfect tools after pruning.",
            "Apply a labeled fungicide (often copper-based options exist) per local guidance and label directions.",
            "Improve airflow by spacing and staking plants; avoid wet foliage.",
        ],
        prevention=[
            "Avoid overhead irrigation, especially late day; water at soil level.",
            "Rotate crops and remove infected debris at season end.",
            "Use disease-free seeds/seedlings and resistant varieties when available.",
        ],
    ),
    KBEntry(
        crop="Tomato",
        disease="Late blight",
        symptoms=[
            "Water-soaked, rapidly enlarging lesions on leaves; may turn brown/black.",
            "White fuzzy growth can appear on leaf undersides in humid conditions.",
        ],
        causes=[
            "Oomycete pathogen (Phytophthora infestans) favored by cool, wet weather.",
            "Can spread quickly across fields via wind and rain.",
        ],
        treatment=[
            "Remove and destroy heavily infected plants to reduce spread (follow local guidance).",
            "Use disease-specific fungicides per local agricultural recommendations and label directions.",
            "Avoid working in fields when plants are wet to reduce spread.",
        ],
        prevention=[
            "Scout frequently during cool/wet periods and act early.",
            "Provide good airflow; avoid prolonged leaf wetness.",
            "Dispose of cull piles and volunteer plants that can harbor the pathogen.",
        ],
    ),
    KBEntry(
        crop="Potato",
        disease="Early blight",
        symptoms=[
            "Brown lesions with concentric rings on older leaves.",
            "Defoliation can occur under severe pressure, reducing yield.",
        ],
        causes=[
            "Fungal pathogen favored by warm temperatures and leaf wetness.",
            "Survives in crop debris and can spread via splashing rain/irrigation.",
        ],
        treatment=[
            "Remove infected debris and manage irrigation to reduce leaf wetness.",
            "Apply labeled fungicide per local extension guidance.",
        ],
        prevention=[
            "Rotate crops and avoid planting in the same area year after year.",
            "Ensure adequate plant nutrition and avoid stress.",
        ],
    ),
    KBEntry(
        crop="Grape",
        disease="Black rot",
        symptoms=[
            "Circular tan lesions with dark margins on leaves; black fruiting bodies may appear.",
            "Berries can shrivel into hard, black mummies.",
        ],
        causes=[
            "Fungal pathogen survives in mummified berries and infected canes.",
            "Warm, humid weather increases infection risk.",
        ],
        treatment=[
            "Remove mummified berries and prune infected tissue.",
            "Use labeled fungicide programs based on local viticulture guidance.",
        ],
        prevention=[
            "Sanitation: remove mummies and debris; improve canopy airflow.",
            "Time sprays preventively during high-risk weather windows (per local guidance).",
        ],
    ),
    KBEntry(
        crop="Apple",
        disease="Apple scab",
        symptoms=[
            "Olive-green to dark spots on leaves and fruit; lesions can become scabby.",
        ],
        causes=[
            "Fungal pathogen overwinters in fallen leaves; spores released in spring rains.",
        ],
        treatment=[
            "Follow local orchard spray recommendations; use labeled fungicides as needed.",
            "Remove heavily infected leaves/fruit where practical.",
        ],
        prevention=[
            "Rake and destroy fallen leaves; prune for airflow.",
            "Use resistant cultivars when available.",
        ],
    ),
]


def _norm(s: str) -> str:
    return " ".join((s or "").strip().lower().split())


def lookup_kb(crop: str, disease: str) -> KBEntry | None:
    c = _norm(crop)
    d = _norm(disease)
    for e in _KB:
        if _norm(e.crop) == c and _norm(e.disease) == d:
            return e
    return None

