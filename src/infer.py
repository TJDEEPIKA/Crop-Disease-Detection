from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import torch
from PIL import Image
from torchvision import transforms

from .config import PATHS
from .model import build_model


@dataclass(frozen=True)
class Prediction:
    label: str
    confidence: float
    probs: list[float]


@dataclass(frozen=True)
class Embedding:
    vector: list[float]


def _build_infer_transform(img_size: int) -> transforms.Compose:
    return transforms.Compose(
        [
            transforms.Resize((img_size, img_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )


def load_artifact(artifact_path: str | Path | None = None, device: str | None = None):
    artifact_path = Path(artifact_path) if artifact_path else (PATHS.artifacts / "model.pt")
    if not artifact_path.exists():
        raise FileNotFoundError(
            f"Model artifact not found: {artifact_path}. Train first: python -m src.train --data_dir data/plantvillage"
        )

    ckpt = torch.load(str(artifact_path), map_location="cpu")
    class_names: list[str] = ckpt["class_names"]
    img_size: int = int(ckpt.get("img_size", 224))

    # Inference should never need to download pretrained weights.
    model = build_model(num_classes=len(class_names), pretrained=False)
    model.load_state_dict(ckpt["model_state"], strict=True)
    model.eval()

    dev = torch.device(device) if device else torch.device("cpu")
    model.to(dev)
    tfm = _build_infer_transform(img_size)
    return model, tfm, class_names, dev


@torch.no_grad()
def predict_pil(model, tfm, class_names: Iterable[str], device: torch.device, image: Image.Image) -> Prediction:
    x = tfm(image.convert("RGB")).unsqueeze(0).to(device)
    logits = model(x)
    probs_t = torch.softmax(logits, dim=1)[0].detach().cpu()
    probs = probs_t.tolist()
    idx = int(torch.argmax(probs_t).item())
    label = list(class_names)[idx]
    conf = float(probs[idx])
    return Prediction(label=label, confidence=conf, probs=probs)


@torch.no_grad()
def extract_embedding_pil(model, tfm, device: torch.device, image: Image.Image) -> Embedding:
    """
    Feature extraction from EfficientNet backbone.
    Produces a pooled feature vector suitable for simple fusion.
    """
    x = tfm(image.convert("RGB")).unsqueeze(0).to(device)

    if not hasattr(model, "features"):
        raise RuntimeError("Model does not expose .features; cannot extract embeddings.")

    feat = model.features(x)
    if hasattr(model, "avgpool"):
        feat = model.avgpool(feat)
    else:
        feat = feat.mean(dim=(2, 3), keepdim=True)

    vec = feat.flatten(start_dim=1)[0].detach().cpu().tolist()
    return Embedding(vector=vec)


@torch.no_grad()
def predict_from_embedding(model, class_names: Iterable[str], embedding: Embedding) -> Prediction:
    """
    Classify from a pooled embedding using the model's classifier head.
    Works for EfficientNet-style models where classifier is a Linear layer.
    """
    if not hasattr(model, "classifier"):
        raise RuntimeError("Model does not expose .classifier; cannot classify from embeddings.")

    vec = torch.tensor(embedding.vector, dtype=torch.float32).unsqueeze(0)
    # Move to same device as classifier parameters.
    dev = next(model.parameters()).device
    vec = vec.to(dev)

    # EfficientNet classifier is usually Sequential(Dropout, Linear)
    logits = model.classifier(vec)
    probs_t = torch.softmax(logits, dim=1)[0].detach().cpu()
    probs = probs_t.tolist()
    idx = int(torch.argmax(probs_t).item())
    label = list(class_names)[idx]
    conf = float(probs[idx])
    return Prediction(label=label, confidence=conf, probs=probs)
