from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Paths:
    root: Path = Path(__file__).resolve().parent.parent
    artifacts: Path = root / "artifacts"
    default_db: Path = root / "reports.db"


PATHS = Paths()

