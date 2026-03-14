from __future__ import annotations

import secrets
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from api.main import app


def _make_dummy_image() -> bytes:
    # Deterministic-ish dummy image. The model will still output some class.
    img = Image.new("RGB", (256, 256), (50, 160, 90))
    bio = BytesIO()
    img.save(bio, format="JPEG", quality=90)
    return bio.getvalue()


def main() -> None:
    c = TestClient(app)

    print("== Health ==")
    r = c.get("/health")
    print(r.status_code, r.json())

    print("== Meta ==")
    r = c.get("/meta")
    print(r.status_code, {k: r.json().get(k) for k in ["num_classes", "unique_crops"]})

    print("== Auth (register/login/me) ==")
    ident = f"test_{secrets.token_hex(4)}@example.com"
    pw = "secret12"
    r = c.post("/auth/register", json={"identifier": ident, "password": pw, "display_name": "Test User"})
    print("register", r.status_code)
    token = r.json()["token"]
    r = c.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    print("me", r.status_code, r.json().get("user", {}).get("identifier"))
    r = c.post("/auth/login", json={"identifier": ident, "password": pw})
    print("login", r.status_code)

    print("== Auth (developer) ==")
    r = c.post("/auth/login", json={"identifier": "developer", "password": "1234"})
    print("developer", r.status_code, r.json().get("user", {}).get("role"))

    print("== Predict ==")
    img = _make_dummy_image()
    files = [("files", ("leaf.jpg", img, "image/jpeg"))]
    r = c.post("/predict", files=files)
    print("predict", r.status_code, r.json().get("crop_type"), r.json().get("disease_name"))

    print("== Multi Diagnose ==")
    files = {
        "leaf": ("leaf.jpg", img, "image/jpeg"),
        "stem": ("stem.jpg", img, "image/jpeg"),
    }
    r = c.post("/multi_diagnose", files=files)
    js = r.json()
    print("multi", r.status_code, js.get("overall", {}).get("rich", {}).get("crop_type"))

    print("== Recovery ==")
    r = c.post(
        "/recovery",
        json={"crop_type": "Tomato", "disease_name": "Early Blight", "severity_level": "LOW"},
    )
    print("recovery", r.status_code, r.json().get("options", [{}])[0].get("recovery_probability"))

    print("== Chat (fallback) ==")
    r = c.post("/chat", json={"message": "How to prevent fungal disease in tomato?"})
    print("chat", r.status_code, r.json().get("provider"))

    print("== Reports/Spread ==")
    r = c.get("/reports?limit=5")
    print("reports", r.status_code, len(r.json()))
    r = c.get("/spread?within_days=30")
    print("spread", r.status_code, "hotspots", len(r.json().get("hotspots", [])))

    print("\nSmoke OK")


if __name__ == "__main__":
    main()

