"""Evaluate a saved character Transformer on test and holdout independently."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import torch
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from torch.utils.data import DataLoader

from backend.src.data.domain_dataset import (
    DomainCsvDataset,
    ID_TO_LABEL,
    make_domain_collate,
)
from backend.src.embeddings.char_tokenizer import CharacterDomainTokenizer
from backend.src.embeddings.char_transformer import (
    CharTransformerConfig,
    CharacterDomainTransformer,
)


def calculate_metrics(
    labels: list[int],
    predictions: list[int],
    dga_scores: list[float],
) -> dict[str, Any]:
    """Calculate baseline-compatible metrics in `legit, dga` order."""
    matrix = confusion_matrix(labels, predictions, labels=[0, 1])
    false_positives = int(matrix[0, 1])
    legitimate_count = int(matrix[0].sum())
    if legitimate_count == 0:
        raise ValueError("Cannot calculate legitimate-domain false-positive rate")
    if len(set(labels)) != 2:
        raise ValueError("ROC-AUC requires both legitimate and DGA labels")

    return {
        "accuracy": float(accuracy_score(labels, predictions)),
        "precision": float(
            precision_score(labels, predictions, pos_label=1, zero_division=0)
        ),
        "recall": float(recall_score(labels, predictions, pos_label=1, zero_division=0)),
        "precision_macro": float(
            precision_score(labels, predictions, average="macro", zero_division=0)
        ),
        "recall_macro": float(
            recall_score(labels, predictions, average="macro", zero_division=0)
        ),
        "macro_f1": float(
            f1_score(labels, predictions, average="macro", zero_division=0)
        ),
        "roc_auc": float(roc_auc_score(labels, dga_scores)),
        "confusion_matrix": {
            "labels": list(ID_TO_LABEL),
            "matrix": matrix.tolist(),
        },
        "false_positive_count": false_positives,
        "legitimate_false_positive_rate": false_positives / legitimate_count,
        "score_note": "Softmax DGA scores are model scores, not calibrated probabilities.",
    }


def evaluate_model(
    model: CharacterDomainTransformer,
    data_loader: DataLoader,
    device: torch.device,
) -> dict[str, Any]:
    labels: list[int] = []
    predictions: list[int] = []
    dga_scores: list[float] = []
    model.eval()

    with torch.inference_mode():
        for batch in data_loader:
            logits = model(
                batch["input_ids"].to(device),
                batch["attention_mask"].to(device),
                batch["character_mask"].to(device),
            )
            scores = torch.softmax(logits, dim=1)[:, 1]
            labels.extend(batch["labels"].tolist())
            predictions.extend(logits.argmax(dim=1).cpu().tolist())
            dga_scores.extend(scores.cpu().tolist())

    return calculate_metrics(labels, predictions, dga_scores)


def load_model(model_dir: Path) -> tuple[CharacterDomainTransformer, CharacterDomainTokenizer]:
    tokenizer = CharacterDomainTokenizer.from_file(model_dir / "vocab.json")
    payload = json.loads((model_dir / "model_config.json").read_text(encoding="utf-8"))
    if payload.get("label_to_id") != {"legit": 0, "dga": 1}:
        raise ValueError("Checkpoint label mapping must be legit=0, dga=1")

    config = CharTransformerConfig(
        vocab_size=int(payload["vocab_size"]),
        pad_id=int(payload["pad_id"]),
        cls_id=int(payload["cls_id"]),
        sep_id=int(payload["sep_id"]),
        max_length=int(payload["max_length"]),
        embedding_dim=int(payload["embedding_dim"]),
        num_layers=int(payload["num_layers"]),
        num_heads=int(payload["num_heads"]),
        feedforward_dim=int(payload["feedforward_dim"]),
        dropout=float(payload["dropout"]),
        num_classes=int(payload["num_classes"]),
    )
    model = CharacterDomainTransformer(config)
    checkpoint = torch.load(
        model_dir / "best_model.pt",
        map_location="cpu",
        weights_only=True,
    )
    if checkpoint.get("label_to_id") != {"legit": 0, "dga": 1}:
        raise ValueError("Checkpoint label mapping must be legit=0, dga=1")
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()
    return model, tokenizer


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    workspace = Path(__file__).resolve().parents[3]
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=workspace / "backend" / "data" / "processed",
    )
    parser.add_argument(
        "--model-dir",
        type=Path,
        default=workspace / "backend" / "models" / "transformer",
    )
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--cpu-threads", type=int, default=4)
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional JSON output path; defaults to model-dir/evaluation.json",
    )
    return parser


def main() -> None:
    args = build_argument_parser().parse_args()
    if args.batch_size < 1 or args.cpu_threads < 1:
        raise ValueError("batch-size and cpu-threads must be positive")

    torch.set_num_threads(args.cpu_threads)
    model, tokenizer = load_model(args.model_dir)
    model.to(torch.device("cpu"))
    collate = make_domain_collate(tokenizer)
    output: dict[str, Any] = {
        "label_order": list(ID_TO_LABEL),
        "model_type": "compact character-level Transformer",
        "score_note": "Softmax DGA scores are model scores, not calibrated probabilities.",
    }

    for split_name in ("test", "holdout"):
        dataset = DomainCsvDataset(args.data_dir / f"{split_name}.csv")
        loader = DataLoader(
            dataset,
            batch_size=args.batch_size,
            shuffle=False,
            num_workers=0,
            pin_memory=False,
            collate_fn=collate,
        )
        output[split_name] = evaluate_model(model, loader, torch.device("cpu"))
        dataset.close()

    output_path = args.output or args.model_dir / "evaluation.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
