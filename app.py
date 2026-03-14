from __future__ import annotations

from statistics import mean
from typing import List, Optional

import folium
import numpy as np
import streamlit as st
from folium.plugins import HeatMap
from PIL import Image
from streamlit_folium import st_folium

from src.infer import Prediction, load_artifact, predict_pil
from src.knowledge import short_label, treatment_hint
from src.storage import add_report, list_reports


st.set_page_config(page_title="Crop Disease Detection", page_icon="C", layout="wide")


@st.cache_resource
def _load():
    return load_artifact()


def aggregate_predictions(preds: List[Prediction], class_names: List[str]) -> Prediction:
    probs = np.array([p.probs for p in preds], dtype=np.float32)
    avg = probs.mean(axis=0)
    idx = int(np.argmax(avg))
    label = class_names[idx]
    conf = float(avg[idx])
    return Prediction(label=label, confidence=conf, probs=avg.tolist())


def health_score(final_label: str, avg_conf: float) -> int:
    score = int(round(100 * float(avg_conf)))
    if "healthy" not in final_label.lower():
        score = max(0, score - 40)
    return int(np.clip(score, 0, 100))


st.title("Crop Disease Detection")
st.caption("Multi-image diagnosis, health score, and community disease map.")

tab1, tab2 = st.tabs(["Diagnose", "Community Map"])

with tab1:
    st.subheader("Multi-Image Diagnosis")
    st.write("Upload up to 4 images (leaf, stem, fruit, whole plant). The model aggregates predictions.")

    try:
        model, tfm, class_names, device = _load()
        artifact_ok = True
    except Exception as e:
        artifact_ok = False
        st.error(str(e))
        st.info("Train a model first: `python -m src.train --data_dir data/plantvillage`")

    files = st.file_uploader(
        "Upload images",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True,
        disabled=not artifact_ok,
    )

    if files and len(files) > 4:
        st.warning("Using only the first 4 images for aggregation.")
        files = files[:4]

    preds: List[Prediction] = []
    images: List[Image.Image] = []
    if files and artifact_ok:
        cols = st.columns(len(files))
        for i, f in enumerate(files):
            img = Image.open(f).convert("RGB")
            images.append(img)
            with cols[i]:
                st.image(img, caption=f.name, use_container_width=True)
            preds.append(predict_pil(model, tfm, class_names, device, img))

        final = aggregate_predictions(preds, class_names)
        avg_conf = float(mean([p.confidence for p in preds])) if preds else 0.0
        score = health_score(final.label, avg_conf)

        left, right = st.columns([2, 1])
        with left:
            st.markdown(f"### Prediction: `{short_label(final.label)}`")
            st.write(f"Aggregated confidence: **{final.confidence:.2f}**")
            st.write(f"Crop Health Score: **{score}/100**")
            st.write("Treatment hint:")
            st.info(treatment_hint(final.label))

            st.markdown("### Per-image breakdown")
            for i, p in enumerate(preds, start=1):
                st.write(f"{i}. `{short_label(p.label)}` (conf {p.confidence:.2f})")

        with right:
            st.markdown("### Report This Case")
            st.write("Adds an anonymized point to the Community Map (stored locally).")
            crop = st.text_input("Crop name (optional)", value="")
            lat = st.number_input("Latitude", value=12.9716, format="%.6f")
            lon = st.number_input("Longitude", value=77.5946, format="%.6f")
            if st.button("Submit report", type="primary"):
                rid = add_report(
                    lat=lat,
                    lon=lon,
                    crop=crop.strip() or "unknown",
                    label=final.label,
                    confidence=float(final.confidence),
                )
                st.success(f"Report submitted (id={rid}). Open Community Map tab to view.")

with tab2:
    st.subheader("Community Disease Map")
    st.write("Demo heatmap based on submitted reports. In a full system, this would be real-time and geo-fenced.")

    reports = list_reports(limit=500)
    if not reports:
        st.info("No reports yet. Use the Diagnose tab and submit a report to populate the map.")
    else:
        center_lat = float(mean([r.lat for r in reports]))
        center_lon = float(mean([r.lon for r in reports]))
        m = folium.Map(location=[center_lat, center_lon], zoom_start=5, tiles="OpenStreetMap")

        heat = [[r.lat, r.lon, max(0.1, min(1.0, r.confidence))] for r in reports]
        HeatMap(heat, radius=18, blur=12).add_to(m)

        for r in reports[:100]:
            folium.CircleMarker(
                location=[r.lat, r.lon],
                radius=6,
                color="#2b8a3e",
                fill=True,
                fill_opacity=0.8,
                popup=f"{short_label(r.label)} (conf {r.confidence:.2f})",
            ).add_to(m)

        st_folium(m, use_container_width=True, height=520)

        st.markdown("### Similar Case Finder")
        label = st.selectbox("Pick a disease label", options=sorted({r.label for r in reports}))
        similar = list_reports(limit=15, label=label)
        for r in similar:
            st.write(f"- {r.created_at}: `{short_label(r.label)}` at ({r.lat:.4f}, {r.lon:.4f}), conf={r.confidence:.2f}")

st.caption("Disclaimer: This is a demo tool. Always consult local agricultural experts before applying treatments.")
