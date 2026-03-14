from __future__ import annotations

import os
from typing import Any

import requests

from .app_help import app_help_reply
from .kb import lookup_kb


def _openai_enabled() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY"))


def _extract_response_text(resp_json: dict[str, Any]) -> str:
    # Responses API returns an "output" list; we collect output_text chunks.
    out = []
    for item in resp_json.get("output", []) or []:
        if item.get("type") != "message":
            continue
        for c in item.get("content", []) or []:
            if c.get("type") == "output_text" and isinstance(c.get("text"), str):
                out.append(c["text"])
    text = "\n".join([t.strip() for t in out if t.strip()]).strip()
    return text


def _openai_chat(system: str, user: str) -> str:
    api_key = os.environ["OPENAI_API_KEY"]
    model = os.environ.get("OPENAI_MODEL", "gpt-4.1")

    payload = {
        "model": model,
        "input": [
            {"role": "system", "content": [{"type": "input_text", "text": system}]},
            {"role": "user", "content": [{"type": "input_text", "text": user}]},
        ],
    }
    r = requests.post(
        "https://api.openai.com/v1/responses",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json=payload,
        timeout=20,
    )
    r.raise_for_status()
    txt = _extract_response_text(r.json())
    return txt or "I could not generate a response right now."


def _fallback_reply(question: str, diagnosis: dict[str, Any] | None, weather: dict[str, Any] | None) -> str:
    help_ans = app_help_reply(question)
    if help_ans:
        return help_ans

    q = (question or "").strip().lower()
    if diagnosis:
        crop = str(diagnosis.get("crop_type") or "Unknown")
        disease = str(diagnosis.get("disease_name") or "Unknown")
        kb = lookup_kb(crop, disease)
        if kb:
            weather_line = ""
            if weather and isinstance(weather.get("risk_pct"), int):
                weather_line = f"\nWeather alert: risk {weather.get('risk_pct')}% ({weather.get('rationale','')})"
            return (
                f"Based on the last diagnosis ({crop} - {disease}):\n"
                f"Symptoms: {kb.symptoms[0] if kb.symptoms else 'Varies'}\n"
                f"Causes: {kb.causes[0] if kb.causes else 'Varies'}\n"
                f"Treatment (steps):\n"
                f"- {kb.treatment[0] if kb.treatment else 'Consult local guidance'}\n"
                f"- Improve airflow and avoid wet foliage\n"
                f"Prevention:\n"
                f"- {kb.prevention[0] if kb.prevention else 'Avoid wet foliage and keep sanitation'}\n"
                f"- Crop rotation and tool sanitation"
                f"{weather_line}\n"
                "Disclaimer: consult local agricultural experts before applying treatments."
            )

    if "yellow" in q or "chlorosis" in q:
        return (
            "Yellowing can be caused by nitrogen deficiency, iron uptake issues (high pH), overwatering, or disease.\n"
            "Try: compare new vs old leaves, check irrigation, and if spots/lesions exist run image diagnosis.\n"
            "Disclaimer: for exact fertilizer dosage, consult local extension guidance."
        )

    return (
        "Share a clear photo (top and underside of leaf) and tell me the crop, growth stage, and recent weather.\n"
        "I can help narrow down disease vs nutrient vs pest patterns.\n"
        "Disclaimer: consult local agricultural experts before applying treatments."
    )


def crop_doctor_chat(
    message: str,
    diagnosis: dict[str, Any] | None = None,
    weather: dict[str, Any] | None = None,
    language: str | None = None,
    region: str | None = None,
) -> dict[str, Any]:
    system = (
        "You are an agricultural assistant helping farmers. "
        "Be concise, practical, and cautious. "
        "Do not provide unsafe pesticide or fertilizer dosages; avoid exact kg/acre or ml/L unless user provides local label details. "
        "Always provide actionable steps.\n"
        "Capabilities you must cover when relevant:\n"
        "- explain the detected disease in simple language (causes + symptoms)\n"
        "- step-by-step treatment guidance (organic options, chemical category suggestions, and prevention)\n"
        "- preventive farming practices (irrigation timing, rotation, spacing)\n"
        "- general crop care questions (watering, fertilizer principles, plant care)\n"
        "- weather-based disease alerts when weather data is present\n"
        "- app help (how to upload images, health score, spread map, reports)\n"
        "Keep responses short and farmer-friendly. End with a 1-line disclaimer."
    )
    if language:
        system += f"\nRespond in {language} using simple words."

    context_lines = []
    if diagnosis:
        context_lines.append(f"Last diagnosis: {diagnosis}")
    if weather:
        context_lines.append(f"Weather: {weather}")
    if region:
        context_lines.append(f"Region: {region}")
    context = "\n".join(context_lines).strip()

    user = message.strip()
    if context:
        user = f"{user}\n\nContext:\n{context}"

    if _openai_enabled():
        try:
            reply = _openai_chat(system=system, user=user)
            return {"provider": "openai", "reply": reply}
        except Exception as e:
            # Fall back gracefully if key/model/network fails.
            reply = _fallback_reply(message, diagnosis, weather)
            return {"provider": "fallback", "reply": reply, "error": str(e)}

    reply = _fallback_reply(message, diagnosis, weather)
    return {"provider": "fallback", "reply": reply}
