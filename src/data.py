from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

import torch
from torchvision import datasets, transforms
from torch.utils.data import DataLoader, Subset


@dataclass(frozen=True)
class DataConfig:
    img_size: int = 224
    batch_size: int = 32
    num_workers: int = 0
    val_split: float = 0.15
    seed: int = 42
    max_train_samples: int | None = None
    max_val_samples: int | None = None


def build_transforms(img_size: int) -> Tuple[transforms.Compose, transforms.Compose]:
    train_tfms = transforms.Compose(
        [
            transforms.Resize((img_size, img_size)),
            transforms.RandomHorizontalFlip(),
            transforms.RandomRotation(10),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )
    val_tfms = transforms.Compose(
        [
            transforms.Resize((img_size, img_size)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )
    return train_tfms, val_tfms


def build_loaders(data_dir: str | Path, cfg: DataConfig) -> tuple[DataLoader, DataLoader, list[str]]:
    data_dir = Path(data_dir)
    if not data_dir.exists():
        raise FileNotFoundError(f"Dataset folder not found: {data_dir}")

    train_tfms, val_tfms = build_transforms(cfg.img_size)

    # Two datasets pointing at the same files, but with different transforms.
    # We split by indices so train keeps augmentation while val stays deterministic.
    train_full = datasets.ImageFolder(root=str(data_dir), transform=train_tfms)
    val_full = datasets.ImageFolder(root=str(data_dir), transform=val_tfms)
    class_names = list(train_full.classes)

    n = len(train_full)
    val_len = max(1, int(n * cfg.val_split))
    generator = torch.Generator().manual_seed(cfg.seed)
    indices = torch.randperm(n, generator=generator).tolist()
    val_idx = indices[:val_len]
    train_idx = indices[val_len:]

    # Hackathon-friendly quick training/validation on a subset (optional).
    if cfg.max_val_samples is not None:
        val_idx = val_idx[: max(1, int(cfg.max_val_samples))]
    if cfg.max_train_samples is not None:
        train_idx = train_idx[: max(1, int(cfg.max_train_samples))]

    train_ds = Subset(train_full, train_idx)
    val_ds = Subset(val_full, val_idx)

    train_loader = DataLoader(
        train_ds, batch_size=cfg.batch_size, shuffle=True, num_workers=cfg.num_workers
    )
    val_loader = DataLoader(val_ds, batch_size=cfg.batch_size, shuffle=False, num_workers=cfg.num_workers)
    return train_loader, val_loader, class_names
