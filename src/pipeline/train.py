"""Train HybridStackedForensicEnsemble and persist artifacts."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rich.console import Console

from src.algorithms.hybrid_ensemble import train_with_holdout
from src.core.config import load_config
from src.pipeline.dataset import build_dataset, load_dataset

console = Console()


def main() -> None:
    cfg = load_config()
    samples_dir = Path(cfg["paths"]["samples_dir"])
    models_dir = Path(cfg["paths"]["models_dir"])
    models_dir.mkdir(parents=True, exist_ok=True)

    csv_path = build_dataset(samples_dir / "crime_forensic_train.csv")
    texts, labels = load_dataset(csv_path)
    console.print(f"[bold]Training on {len(texts)} samples across {len(set(labels))} classes[/bold]")

    model, metrics = train_with_holdout(texts, labels, test_size=0.25)
    model_path = models_dir / "hybrid_stacked_forensic.joblib"
    model.save(model_path)

    metrics_path = models_dir / "training_metrics.json"
    # classification_report is a string; keep as-is
    payload = {
        "train_accuracy": metrics["train"]["accuracy"],
        "train_macro_f1": metrics["train"]["macro_f1"],
        "test_accuracy": metrics["test"]["accuracy"],
        "test_macro_f1": metrics["test"]["macro_f1"],
        "classes": metrics["train"]["classes"],
        "train_report": metrics["train"]["report"],
        "test_report": metrics["test"]["report"],
        "model_path": str(model_path),
        "algorithm": "HybridStackedForensicEnsemble",
        "integrated_learners": [
            "LogisticRegression",
            "RandomForest",
            "GradientBoosting",
            "CalibratedLinearSVM",
            "MultinomialNB",
            "IsolationForest",
            "StackingMetaLogisticRegression",
            "SoftVotingFusion",
        ],
    }
    metrics_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    console.print(f"[green]Saved model:[/green] {model_path}")
    console.print(f"[green]Test accuracy:[/green] {payload['test_accuracy']:.3f}")
    console.print(f"[green]Test macro-F1:[/green] {payload['test_macro_f1']:.3f}")
    console.print(payload["test_report"])


if __name__ == "__main__":
    main()
