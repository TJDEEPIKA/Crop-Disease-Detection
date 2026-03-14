from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
import torch.nn as nn
from sklearn.metrics import accuracy_score
from tqdm import tqdm

from .config import PATHS
from .data import DataConfig, build_loaders
from .diagnosis import parse_plantvillage_label
from .model import build_model, freeze_backbone


def train_one_epoch(model: nn.Module, loader, optimizer, device: torch.device, criterion) -> float:
    model.train()
    running = 0.0
    for x, y in tqdm(loader, desc="train", leave=False):
        x, y = x.to(device), y.to(device)
        optimizer.zero_grad(set_to_none=True)
        logits = model(x)
        loss = criterion(logits, y)
        loss.backward()
        optimizer.step()
        running += loss.item() * x.size(0)
    return running / max(1, len(loader.dataset))


@torch.no_grad()
def eval_epoch(model: nn.Module, loader, device: torch.device) -> tuple[float, float]:
    model.eval()
    preds, trues = [], []
    losses = []
    criterion = nn.CrossEntropyLoss()
    for x, y in tqdm(loader, desc="val", leave=False):
        x, y = x.to(device), y.to(device)
        logits = model(x)
        losses.append(criterion(logits, y).item())
        preds.extend(torch.argmax(logits, dim=1).cpu().tolist())
        trues.extend(y.cpu().tolist())
    acc = accuracy_score(trues, preds) if trues else 0.0
    loss = float(sum(losses) / max(1, len(losses)))
    return loss, float(acc)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data_dir", required=True, help="Folder with class subfolders (ImageFolder style).")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--img_size", type=int, default=224)
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--val_split", type=float, default=0.15)
    parser.add_argument("--max_train", type=int, default=None, help="Optional cap for quick training (number of samples).")
    parser.add_argument("--max_val", type=int, default=None, help="Optional cap for quick validation (number of samples).")
    parser.add_argument("--freeze", action="store_true", help="Freeze backbone for faster training.")
    parser.add_argument("--no_pretrained", action="store_true", help="Do not download ImageNet weights.")
    parser.add_argument("--cpu", action="store_true", help="Force CPU.")
    parser.add_argument("--artifact_name", default="model.pt", help="Filename under artifacts/ to save the best model.")
    parser.add_argument("--labels_name", default="labels.json", help="Filename under artifacts/ to save the class labels.")
    args = parser.parse_args()

    PATHS.artifacts.mkdir(parents=True, exist_ok=True)

    device = torch.device("cpu" if args.cpu or not torch.cuda.is_available() else "cuda")

    cfg = DataConfig(
        img_size=args.img_size,
        batch_size=args.batch_size,
        val_split=float(args.val_split),
        max_train_samples=args.max_train,
        max_val_samples=args.max_val,
    )
    train_loader, val_loader, class_names = build_loaders(args.data_dir, cfg)
    if args.max_train or args.max_val:
        print(
            f"subset_train={len(train_loader.dataset)} subset_val={len(val_loader.dataset)} "
            "(use --max_train/--max_val only for quick experiments)"
        )

    crops = sorted({parse_plantvillage_label(c).crop for c in class_names})
    print(f"classes={len(class_names)} unique_crops={len(crops)}")
    if len(crops) <= 1:
        print(
            "WARNING: Only one crop detected in class folders. "
            "If every prediction becomes the same crop, double-check --data_dir points to the folder that contains class subfolders."
        )

    model = build_model(num_classes=len(class_names), pretrained=not args.no_pretrained)
    if args.freeze:
        freeze_backbone(model)
    model.to(device)

    optimizer = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=args.lr)
    criterion = nn.CrossEntropyLoss()

    best_acc = -1.0
    for epoch in range(1, args.epochs + 1):
        train_loss = train_one_epoch(model, train_loader, optimizer, device, criterion)
        val_loss, val_acc = eval_epoch(model, val_loader, device)
        print(f"epoch={epoch} train_loss={train_loss:.4f} val_loss={val_loss:.4f} val_acc={val_acc:.4f}")

        if val_acc > best_acc:
            best_acc = val_acc
            torch.save(
                {
                    "model_state": model.state_dict(),
                    "class_names": class_names,
                    "img_size": args.img_size,
                },
                PATHS.artifacts / str(args.artifact_name),
            )

    (PATHS.artifacts / str(args.labels_name)).write_text(json.dumps(class_names, indent=2))
    print(f"Saved best model to {PATHS.artifacts / str(args.artifact_name)} (best_acc={best_acc:.4f})")


if __name__ == "__main__":
    main()
