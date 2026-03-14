from __future__ import annotations

from io import BytesIO
import os
from statistics import mean
from typing import Any

import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image

from src.infer import Prediction, load_artifact, predict_pil
from src.infer import extract_embedding_pil, predict_from_embedding, Embedding
from src.diagnosis import build_rich_diagnosis
from src.knowledge import treatment_hint
from src.spread import cluster_reports_dbscan
from src.recovery import recovery_simulate
from src.assistant import crop_doctor_chat
from src.weather import fetch_openweather_now
from src.risk import MicroClimateInputs, micro_climate_risk
from src.auth import create_user, verify_user_password, create_session, get_user_for_token, delete_session, set_user_password
from src.storage import add_report, list_reports


app = FastAPI(title="Crop Disease Detection API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _health_score(final_label: str, avg_conf: float) -> int:
    score = int(round(100 * float(avg_conf)))
    if "healthy" not in final_label.lower():
        score = max(0, score - 40)
    return int(np.clip(score, 0, 100))


def _aggregate(preds: list[Prediction], class_names: list[str]) -> Prediction:
    probs = np.array([p.probs for p in preds], dtype=np.float32)
    avg = probs.mean(axis=0)
    idx = int(np.argmax(avg))
    label = class_names[idx]
    conf = float(avg[idx])
    return Prediction(label=label, confidence=conf, probs=avg.tolist())


_MODEL = None


def _get_model():
    global _MODEL
    if _MODEL is None:
        _MODEL = load_artifact()
    return _MODEL


@app.get("/health")
def health() -> dict[str, Any]:
    try:
        _, _, class_names, _ = _get_model()
        return {"ok": True, "num_classes": len(class_names)}
    except Exception:
        return {"ok": True, "num_classes": None}


@app.get("/meta")
def meta() -> dict[str, Any]:
    model, _, class_names, _ = _get_model()
    # Avoid returning huge payloads; enough for debugging.
    crops = sorted({c.split("___", 1)[0].replace("_", " ").strip() for c in class_names if "___" in c})
    return {
        "num_classes": len(class_names),
        "unique_crops": len(crops),
        "sample_classes": class_names[:10],
        "sample_crops": crops[:10],
    }


@app.post("/reload")
def reload_model() -> dict[str, Any]:
    """
    Convenience: retrain, then hit /reload (or restart uvicorn) to pick up new artifacts.
    """
    global _MODEL
    _MODEL = None
    return {"ok": True}


def _bearer_token(headers: dict[str, str]) -> str | None:
    auth = headers.get("authorization") or headers.get("Authorization")
    if not auth:
        return None
    if not auth.lower().startswith("bearer "):
        return None
    return auth.split(" ", 1)[1].strip() or None


@app.post("/auth/register")
def auth_register(payload: dict[str, Any]) -> dict[str, Any]:
    identifier = str(payload.get("identifier") or "").strip()
    password = str(payload.get("password") or "").strip()
    display_name = str(payload.get("display_name") or "").strip()
    if not identifier or not password:
        raise HTTPException(status_code=400, detail="identifier and password are required.")
    try:
        user = create_user(identifier=identifier, password=password, display_name=display_name, role="user")
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    token = create_session(user_id=user.id)
    return {"token": token, "user": {"id": user.id, "identifier": user.identifier, "display_name": user.display_name, "role": user.role}}


@app.post("/auth/login")
def auth_login(payload: dict[str, Any]) -> dict[str, Any]:
    identifier = str(payload.get("identifier") or "").strip()
    password = str(payload.get("password") or "").strip()
    if not identifier or not password:
        raise HTTPException(status_code=400, detail="identifier and password are required.")

    # Constant developer login (hackathon demo): identifier "dev" and password "123".
    # This is intentionally simple for judging. Swap with real auth for production.
    dev_id = "dev"
    dev_pin = "123"
    if identifier.strip().lower() == dev_id:
        if password != dev_pin:
            raise HTTPException(status_code=401, detail="Invalid developer credentials.")
        # Create (or ensure) a developer user row, then session.
        # DEV_PIN may change between runs; we intentionally reset the stored password to match.
        row_user = verify_user_password(dev_id, dev_pin)
        if row_user is None:
            try:
                create_user(identifier=dev_id, password=dev_pin, display_name="Developer", role="developer")
            except Exception:
                # User already exists: reset to match DEV_PIN and enforce role.
                set_user_password(identifier=dev_id, password=dev_pin)
            row_user = verify_user_password(dev_id, dev_pin)
        if row_user is None:
            raise HTTPException(status_code=500, detail="Developer user setup failed.")
        token = create_session(user_id=row_user.id)
        return {"token": token, "user": {"id": row_user.id, "identifier": row_user.identifier, "display_name": row_user.display_name, "role": row_user.role}}

    user = verify_user_password(identifier, password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials.")
    token = create_session(user_id=user.id)
    return {"token": token, "user": {"id": user.id, "identifier": user.identifier, "display_name": user.display_name, "role": user.role}}


@app.get("/auth/me")
def auth_me(request: Request) -> dict[str, Any]:
    token = _bearer_token(dict(request.headers))
    if not token:
        raise HTTPException(status_code=401, detail="Missing bearer token.")
    user = get_user_for_token(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token.")
    return {"user": {"id": user.id, "identifier": user.identifier, "display_name": user.display_name, "role": user.role}}


@app.post("/auth/logout")
def auth_logout(request: Request) -> dict[str, Any]:
    token = _bearer_token(dict(request.headers))
    if token:
        delete_session(token)
    return {"ok": True}


@app.post("/predict")
async def predict(files: list[UploadFile] = File(...)) -> dict[str, Any]:
    if not files:
        raise HTTPException(status_code=400, detail="No files provided.")
    if len(files) > 4:
        files = files[:4]

    model, tfm, class_names, device = _get_model()
    preds: list[Prediction] = []
    for f in files:
        raw = await f.read()
        try:
            img = Image.open(BytesIO(raw)).convert("RGB")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid image: {f.filename}") from e
        preds.append(predict_pil(model, tfm, class_names, device, img))

    final = _aggregate(preds, list(class_names))
    avg_conf = float(mean([p.confidence for p in preds])) if preds else 0.0
    score = _health_score(final.label, avg_conf)

    rich = build_rich_diagnosis(final.label, float(final.confidence))
    # Top-K for debugging "everything predicts tomato" issues.
    probs = np.array(final.probs, dtype=np.float32)
    top_idx = probs.argsort()[-5:][::-1].tolist()
    top_k = [{"label": class_names[i], "confidence": float(probs[i])} for i in top_idx]
    return {
        "crop_type": rich["crop_type"],
        "disease_name": rich["disease_name"],
        "confidence": rich["confidence"],
        "severity": rich["severity"],
        "symptoms": rich["symptoms"],
        "causes": rich["causes"],
        "treatment_recommendations": rich["treatment_recommendations"],
        "prevention_methods": rich["prevention_methods"],
        "final": {"label": final.label, "confidence": float(final.confidence)},
        "per_image": [{"label": p.label, "confidence": float(p.confidence)} for p in preds],
        "health_score": int(score),
        "treatment_hint": treatment_hint(final.label),
        "top_k": top_k,
    }


@app.post("/multi_diagnose")
async def multi_diagnose(
    leaf: UploadFile | None = File(default=None),
    stem: UploadFile | None = File(default=None),
    fruit: UploadFile | None = File(default=None),
    whole: UploadFile | None = File(default=None),
) -> dict[str, Any]:
    """
    Multi-image plant health diagnosis:
    - Run CNN on each provided plant part image.
    - Extract pooled embeddings and fuse via mean feature fusion.
    - Classify the fused embedding using the trained classifier head.
    """

    model, tfm, class_names, device = _get_model()

    parts: list[tuple[str, UploadFile]] = []
    for name, f in [("leaf", leaf), ("stem", stem), ("fruit", fruit), ("whole", whole)]:
        if f is not None:
            parts.append((name, f))
    if not parts:
        raise HTTPException(status_code=400, detail="Provide at least one image among leaf/stem/fruit/whole.")

    per_part: dict[str, Any] = {}
    embeddings: list[list[float]] = []
    preds: list[Prediction] = []

    async def _read_image(f: UploadFile) -> Image.Image:
        raw = await f.read()
        try:
            return Image.open(BytesIO(raw)).convert("RGB")
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid image: {f.filename}") from e

    for part_name, f in parts:
        img = await _read_image(f)
        p = predict_pil(model, tfm, class_names, device, img)
        e = extract_embedding_pil(model, tfm, device, img)
        embeddings.append(e.vector)
        preds.append(p)
        per_part[part_name] = {
            "label": p.label,
            "confidence": float(p.confidence),
            "rich": build_rich_diagnosis(p.label, float(p.confidence)),
        }

    fused_vec = np.mean(np.array(embeddings, dtype=np.float32), axis=0).tolist()
    fused_pred = predict_from_embedding(model, class_names, Embedding(vector=fused_vec))

    rich = build_rich_diagnosis(fused_pred.label, float(fused_pred.confidence))
    avg_conf = float(mean([p.confidence for p in preds])) if preds else 0.0
    score = _health_score(fused_pred.label, avg_conf)

    # Stage heuristic from severity.
    sev_level = str(rich["severity"]["level"])
    stage = "Early"
    if sev_level == "MEDIUM":
        stage = "Mid"
    elif sev_level == "HIGH":
        stage = "Late"

    return {
        "per_part": per_part,
        "overall": {
            "label": fused_pred.label,
            "confidence": float(fused_pred.confidence),
            "health_score": int(score),
            "disease_stage": stage,
            "rich": rich,
        },
        "fusion": {"method": "mean_feature_fusion", "parts_used": [p[0] for p in parts]},
    }


@app.get("/reports")
def reports(limit: int = 300, label: str | None = None) -> list[dict[str, Any]]:
    out = list_reports(limit=int(limit), label=label)
    return [
        {
            "id": r.id,
            "created_at": r.created_at,
            "lat": r.lat,
            "lon": r.lon,
            "region": r.region,
            "crop": r.crop,
            "label": r.label,
            "confidence": r.confidence,
        }
        for r in out
    ]


@app.post("/reports")
def create_report(payload: dict[str, Any]) -> dict[str, Any]:
    try:
        lat = float(payload["lat"])
        lon = float(payload["lon"])
        region = payload.get("region")
        region = str(region) if region else None
        crop = str(payload.get("crop") or "unknown")
        label = str(payload["label"])
        confidence = float(payload["confidence"])
    except Exception as e:
        raise HTTPException(status_code=400, detail="Invalid report payload.") from e

    rid = add_report(lat=lat, lon=lon, region=region, crop=crop, label=label, confidence=confidence)
    return {"id": int(rid)}


@app.get("/spread")
def spread(
    eps_km: float = 15.0,
    min_samples: int = 3,
    within_days: int = 14,
    label: str | None = None,
) -> dict[str, Any]:
    """
    Disease spread prediction map (hackathon demo):
    - Cluster nearby reports with DBSCAN (geo distance).
    - Return hotspots with risk level, predicted spread radius, and expected spread time.
    """
    reports = list_reports(limit=5000, label=None)
    return cluster_reports_dbscan(
        reports=reports,
        eps_km=float(eps_km),
        min_samples=int(min_samples),
        only_label=label,
        within_days=int(within_days),
    )


@app.post("/recovery")
def recovery(payload: dict[str, Any]) -> dict[str, Any]:
    """
    AI Crop Recovery Simulator (demo):
    input: crop_type, disease_name, severity_level, optional weather_risk_pct
    """
    crop_type = str(payload.get("crop_type") or "Unknown")
    disease_name = str(payload.get("disease_name") or "Unknown")
    severity_level = str(payload.get("severity_level") or "LOW")
    weather_risk = payload.get("weather_risk_pct")
    weather_risk_pct = int(weather_risk) if weather_risk is not None else None
    return recovery_simulate(
        crop_type=crop_type,
        disease_name=disease_name,
        severity_level=severity_level,
        weather_risk_pct=weather_risk_pct,
    )


@app.post("/chat")
def chat(payload: dict[str, Any]) -> dict[str, Any]:
    """
    AI Crop Doctor Chat Assistant:
    - Uses an LLM provider if configured (OPENAI_API_KEY).
    - Otherwise uses an offline fallback based on the local knowledge base.
    """
    message = str(payload.get("message") or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="message is required.")
    diagnosis = payload.get("diagnosis")
    language = payload.get("language")
    language = str(language).strip() if language else None
    region = payload.get("region")
    region = str(region).strip() if region else None

    weather = payload.get("weather")
    include_weather = bool(payload.get("include_weather") or False)
    lat = payload.get("lat")
    lon = payload.get("lon")

    # Optional live weather integration. Requires OPENWEATHER_API_KEY on server.
    if include_weather and weather is None and lat is not None and lon is not None:
        api_key = os.environ.get("OPENWEATHER_API_KEY")
        if api_key:
            try:
                w = fetch_openweather_now(api_key=api_key, lat=float(lat), lon=float(lon))
                leaf_wetness_hours = payload.get("leaf_wetness_hours")
                if leaf_wetness_hours is None:
                    # crude heuristic: high humidity tends to create longer wetness
                    leaf_wetness_hours = 8.0 if w.humidity_pct >= 85 else 4.0
                rr = micro_climate_risk(
                    MicroClimateInputs(
                        temperature_c=w.temperature_c,
                        humidity_pct=w.humidity_pct,
                        rainfall_mm=w.rainfall_mm_1h,
                        leaf_wetness_hours=float(leaf_wetness_hours),
                    )
                )
                weather = {
                    "temperature_c": w.temperature_c,
                    "humidity_pct": w.humidity_pct,
                    "rainfall_mm_1h": w.rainfall_mm_1h,
                    "risk_pct": rr.risk_pct,
                    "rationale": rr.rationale,
                }
            except Exception:
                # Don't block chat if weather fails.
                weather = None

    return crop_doctor_chat(message=message, diagnosis=diagnosis, weather=weather, language=language, region=region)
