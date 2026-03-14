from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from math import asin, cos, radians, sin, sqrt
from typing import Any, Iterable

import numpy as np
from sklearn.cluster import DBSCAN

from .storage import Report


EARTH_RADIUS_KM = 6371.0088


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1r, lon1r, lat2r, lon2r = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2r - lat1r
    dlon = lon2r - lon1r
    a = sin(dlat / 2) ** 2 + cos(lat1r) * cos(lat2r) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(a))


def _parse_iso(ts: str) -> datetime | None:
    try:
        # Stored in UTC isoformat.
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        return None


@dataclass(frozen=True)
class Cluster:
    id: int
    label: str
    count: int
    center_lat: float
    center_lon: float
    spread_radius_km: float
    risk_level: str
    expected_spread_days: int


def _risk_level(count: int, recent_ratio: float) -> str:
    # Simple hackathon thresholds.
    if count >= 15 or (count >= 10 and recent_ratio >= 0.6):
        return "HIGH"
    if count >= 6 or (count >= 4 and recent_ratio >= 0.5):
        return "MEDIUM"
    return "LOW"


def _expected_days(count: int, recent_ratio: float) -> int:
    # Heuristic: more cases and more recent -> faster expected spread.
    base = 6
    base -= min(3, count // 6)
    if recent_ratio >= 0.6:
        base -= 1
    return max(1, int(base))


def cluster_reports_dbscan(
    reports: list[Report],
    eps_km: float = 15.0,
    min_samples: int = 3,
    only_label: str | None = None,
    within_days: int = 14,
) -> dict[str, Any]:
    """
    Returns clusters + unclustered points for hotspot visualization.
    Uses DBSCAN with haversine distance on lat/lon.
    """
    if within_days > 0:
        cutoff = datetime.now(timezone.utc) - timedelta(days=int(within_days))
        filtered = []
        for r in reports:
            dt = _parse_iso(r.created_at)
            if dt is None or dt >= cutoff:
                filtered.append(r)
        reports = filtered

    if only_label:
        reports = [r for r in reports if r.label == only_label]

    if len(reports) < min_samples:
        return {"clusters": [], "noise": [r.__dict__ for r in reports], "params": {"eps_km": eps_km, "min_samples": min_samples}}

    coords = np.array([[r.lat, r.lon] for r in reports], dtype=np.float64)
    coords_rad = np.radians(coords)
    eps = float(eps_km) / EARTH_RADIUS_KM  # radians

    labels = DBSCAN(eps=eps, min_samples=int(min_samples), metric="haversine").fit_predict(coords_rad)

    clusters: list[Cluster] = []
    noise: list[Report] = []

    # Group by cluster id; -1 is noise.
    uniq = sorted(set(int(x) for x in labels.tolist()))
    for cid in uniq:
        idx = [i for i, x in enumerate(labels.tolist()) if int(x) == cid]
        if cid == -1:
            noise.extend([reports[i] for i in idx])
            continue

        group = [reports[i] for i in idx]
        count = len(group)

        # For a single disease label query, label is fixed; otherwise, use majority label.
        if only_label:
            cluster_label = only_label
        else:
            by = {}
            for r in group:
                by[r.label] = by.get(r.label, 0) + 1
            cluster_label = max(by.items(), key=lambda kv: kv[1])[0]

        # Center = mean lat/lon (ok for small radii).
        center_lat = float(sum(r.lat for r in group) / count)
        center_lon = float(sum(r.lon for r in group) / count)

        # Radius = max distance to center + 10% buffer.
        dists = [_haversine_km(center_lat, center_lon, r.lat, r.lon) for r in group]
        radius = float(max(dists) if dists else 0.0)
        radius = float(max(0.5, radius * 1.1))

        # Recent ratio (last 4 days).
        recent_cut = datetime.now(timezone.utc) - timedelta(days=4)
        recent = 0
        total_ts = 0
        for r in group:
            dt = _parse_iso(r.created_at)
            if dt is None:
                continue
            total_ts += 1
            if dt >= recent_cut:
                recent += 1
        recent_ratio = (recent / total_ts) if total_ts else 0.0

        risk = _risk_level(count, recent_ratio)
        days = _expected_days(count, recent_ratio)

        clusters.append(
            Cluster(
                id=int(cid),
                label=str(cluster_label),
                count=int(count),
                center_lat=center_lat,
                center_lon=center_lon,
                spread_radius_km=radius,
                risk_level=risk,
                expected_spread_days=int(days),
            )
        )

    return {
        "clusters": [c.__dict__ for c in clusters],
        "noise": [r.__dict__ for r in noise],
        "params": {"eps_km": float(eps_km), "min_samples": int(min_samples), "within_days": int(within_days), "only_label": only_label},
    }

