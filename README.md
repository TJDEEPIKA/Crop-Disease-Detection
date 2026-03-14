# Crop Disease Detection

Fast, demo-friendly crop disease detection using PlantVillage-style leaf images.

## What You Get

- Leaf image disease classification (CNN transfer learning).
- Multi-image diagnosis (leaf/stem/fruit/whole-plant) with aggregated prediction.
- AI "Crop Health Score" (simple confidence-based score for demo).
- Community disease reports heatmap (local SQLite) to show "spread risk".
- React Native (Expo) mobile UI that calls a FastAPI backend.

## Quickstart

1) Create venv and install deps:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2) Put dataset on disk (folder-per-class). Example:

`data/plantvillage/<class_name>/*.jpg`

Example class names (PlantVillage style):

- `Tomato___Late_blight`
- `Potato___Early_blight`
- `Grape___healthy`

3) Train a model (saves to `artifacts/`):

```powershell
python -m src.train --data_dir data/plantvillage --epochs 3 --img_size 224
```

If you have no internet (or weights download is blocked), use:

```powershell
python -m src.train --data_dir data/plantvillage --epochs 3 --img_size 224 --no_pretrained
```

4) Run the app:

```powershell
streamlit run app.py
```

## React Native (Expo) UI + API (Recommended For Hackathon Demo)

This repo includes an Expo mobile app in `mobile/` and a FastAPI backend in `api/`.

1) Start the API (from repo root):

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

2) Start the mobile app:

```powershell
cd mobile
npm.cmd run start
```

3) Connect:

- Android emulator: keep default API URL `http://10.0.2.2:8000`
- Real phone (Expo Go): set API URL in the app Profile tab to your PC IP, e.g. `http://192.168.1.10:8000`

Notes:
- The mobile app is pinned to **Expo SDK 54** to match your Expo Go compatibility.
- If Expo Go shows “something went wrong” when opening the dev server, try tunnel mode:

```powershell
cd mobile
npm.cmd run start:tunnel
```

If bundling fails with `Cannot find module 'babel-preset-expo'`, run:
```powershell
cd mobile
npm.cmd install -D babel-preset-expo@54.0.10
```

If the error still repeats, clear the Metro cache:
```powershell
cd mobile
npm.cmd run start:clear
```

If you see Reanimated worklets errors like "runtime not ready" or "mismatch between javascript part and native part":
- Ensure your Expo Go version supports **SDK 54** (this project uses SDK 54).
- Close Expo Go completely and reopen it.
- Start Metro with cache clear: `npm.cmd run start:clear`
- In Expo Go, disable "Remote debugging" (Reanimated worklets do not work with Chrome remote debug).

If Expo Go shows "something went wrong" after scanning the QR code:
- Make sure only one Metro is running (close old terminals) and start tunnel mode:
  - `npm.cmd run start:clear:tunnel`
- If port 8081 is busy, use:
  - `npm.cmd run start:8082:clear:tunnel`
- If Expo Go shows "failed to download update", prefer forcing Expo Go + LAN (same Wi-Fi):
  - `npm.cmd run start:go:lan:clear`
- If you're on restricted Wi-Fi, use tunnel:
  - `npm.cmd run start:go:tunnel:clear`

## Web UI (React + Tailwind)

This repo includes a React web app in `web/` that uses the FastAPI backend.

1) Start the backend API:

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

2) Start the web app:

```powershell
cd web
npm.cmd run dev
```

Optional: point the web UI to a different API base URL:
- set `VITE_API_BASE_URL` before running `npm.cmd run dev` (default is `http://localhost:8000`)

## AI Crop Doctor Chat (Optional LLM)

If you set `OPENAI_API_KEY` on the backend machine, `POST /chat` will use OpenAI; otherwise it uses a local knowledge-base fallback.

```powershell
$env:OPENAI_API_KEY="YOUR_KEY"
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

## Mobile Demo Flow (Judge-Friendly)

1) Open the mobile app, go to `Diagnose`, pick 2 to 4 images, run diagnosis.
2) Show rich output: crop type, disease name, confidence, severity, symptoms, causes, treatment, prevention.
3) Tap `Report To Community` (uses GPS if allowed).
4) Open `Community` and show your report on the map (optionally filter by last diagnosis).
5) Open `Tools`:
   - `Similar Cases` to pull matching community reports
   - `Recovery Simulator` (uses last diagnosis)
   - `Micro-Climate Risk` and `Nutrient Analyzer`
   - `History` to show repeated usage over time

## Notes For 8-Hour Hackathon

- If training is slow on CPU, use fewer epochs (`--epochs 1`) and smaller images (`--img_size 160`).
- If your machine can use GPU, training will be much faster (no flags needed).

## Demo Script (3 Minutes)

1) Upload 2 to 4 images of the same plant (leaf + whole plant works great).
2) Point out:
   - per-image predictions
   - aggregated final prediction
   - health score trend (healthy vs diseased)
3) Click "Submit report" with a location.
4) Switch to "Community Map" and show the heatmap point appearing.

## Troubleshooting

- "Model artifact not found": run training once so `artifacts/model.pt` exists.
- Torch weight download: if pretrained weights cannot be downloaded, train with `--no_pretrained` (accuracy will usually be lower).
- Mobile app shows empty map or predict fails: confirm the API is running and the base URL is set correctly in Profile.
- Everything predicts the same crop (e.g. Tomato): open `http://<your_ip>:8000/meta` and check `unique_crops`. If it is `1`, your `--data_dir` likely points to a folder that only contains one crop's classes.
- After retraining: restart `uvicorn` or call `POST http://<your_ip>:8000/reload` to reload the latest `artifacts/model.pt`.

## Disease Spread Prediction Map (Hotspots)

The backend clusters nearby reports using **DBSCAN** (a density-based clustering algorithm) on GPS coordinates to detect outbreak hotspots.

- API: `GET /spread?eps_km=15&min_samples=3&within_days=14&label=<optional>`
- Mobile: Community tab -> "Show Spread Hotspots" overlays:
  - hotspot circles (predicted spread radius)
  - risk level (LOW/MEDIUM/HIGH)
  - expected spread time (days)
