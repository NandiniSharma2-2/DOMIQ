"""Prepare supervised CPU training for DOMIQ's character Transformer.

Run as `python -m backend.src.training.train_transformer` from the workspace
root. This module does not train when imported.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import time
from pathlib import Path

import psutil
import torch
from torch import nn
from torch.utils.data import DataLoader

from backend.src.data.domain_dataset import DomainCsvDataset, make_domain_collate
from backend.src.embeddings.char_tokenizer import CharacterDomainTokenizer
from backend.src.embeddings.char_transformer import (
    CharTransformerConfig,
    CharacterDomainTransformer,
)
from backend.src.evaluation.evaluate_transformer import evaluate_model


DEFAULT_SEED = 42
DEFAULT_BATCH_SIZE = 16
DEFAULT_CPU_THREADS = 4
DEFAULT_EPOCHS = 15
DEFAULT_PATIENCE = 3
DEFAULT_LEARNING_RATE = 3e-4
MIN_AVAILABLE_RAM_GIB = 3.0
CRITICAL_AVAILABLE_RAM_GIB = 1.5


def available_ram_gib() -> float:
    return psutil.virtual_memory().available / (1024**3)


def seed_everything(seed: int) -> None:
    random.seed(seed)
    torch.manual_seed(seed)


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    workspace = Path(__file__).resolve().parents[3]
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=workspace / "backend" / "data" / "processed",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=workspace / "backend" / "models" / "transformer",
    )
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--cpu-threads", type=int, default=DEFAULT_CPU_THREADS)
    parser.add_argument("--epochs", type=int, default=DEFAULT_EPOCHS)
    parser.add_argument("--patience", type=int, default=DEFAULT_PATIENCE)
    parser.add_argument("--learning-rate", type=float, default=DEFAULT_LEARNING_RATE)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    return parser


def _validate_args(args: argparse.Namespace) -> None:
    for name in ("batch_size", "cpu_threads", "epochs", "patience"):
        if getattr(args, name) < 1:
            raise ValueError(f"{name} must be a positive integer")
    if args.learning_rate <= 0:
        raise ValueError("learning_rate must be positive")


def train(args: argparse.Namespace) -> None:
    """Train using train/validation only; test and holdout are never loaded."""
    _validate_args(args)
    initial_available_ram_gib = available_ram_gib()
    if initial_available_ram_gib < MIN_AVAILABLE_RAM_GIB:
        raise RuntimeError(
            f"Pre-training RAM gate failed: {initial_available_ram_gib:.3f} GiB "
            f"available; required at least {MIN_AVAILABLE_RAM_GIB:.1f} GiB"
        )
    if initial_available_ram_gib < CRITICAL_AVAILABLE_RAM_GIB:
        raise RuntimeError(
            f"Available RAM is critically low: {initial_available_ram_gib:.3f} GiB"
        )
    seed_everything(args.seed)
    torch.set_num_threads(args.cpu_threads)
    device = torch.device("cpu")

    train_dataset = DomainCsvDataset(args.data_dir / "train.csv")
    validation_dataset = DomainCsvDataset(args.data_dir / "validation.csv")
    tokenizer = CharacterDomainTokenizer(max_length=256)
    collate = make_domain_collate(tokenizer)

    generator = torch.Generator()
    generator.manual_seed(args.seed)
    train_loader = DataLoader(
        train_dataset,
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=0,
        pin_memory=False,
        collate_fn=collate,
        generator=generator,
    )
    validation_loader = DataLoader(
        validation_dataset,
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=0,
        pin_memory=False,
        collate_fn=collate,
    )

    config = CharTransformerConfig(
        vocab_size=len(tokenizer.id_to_token),
        pad_id=tokenizer.pad_id,
        cls_id=tokenizer.cls_id,
        sep_id=tokenizer.sep_id,
        max_length=tokenizer.max_length,
    )
    model = CharacterDomainTransformer(config).to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=args.learning_rate,
        weight_decay=0.01,
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    tokenizer.save(args.output_dir / "vocab.json")
    config_payload = {
        **model.config_dict(),
        "label_to_id": {"legit": 0, "dga": 1},
        "id_to_label": ["legit", "dga"],
        "pooling": "masked mean over hostname character positions only",
        "normalization_policy": "see vocab.json; existing helper plus ASCII IDNA canonicalization",
        "seed": args.seed,
        "batch_size": args.batch_size,
        "cpu_threads": args.cpu_threads,
        "optimizer": "AdamW",
        "learning_rate": args.learning_rate,
        "weight_decay": 0.01,
        "early_stopping_metric": "validation macro_f1",
    }
    (args.output_dir / "model_config.json").write_text(
        json.dumps(config_payload, indent=2),
        encoding="utf-8",
    )

    checkpoint_path = args.output_dir / "best_model.pt"
    log_path = args.output_dir / "training_log.csv"
    best_macro_f1 = float("-inf")
    best_epoch = 0
    epochs_without_improvement = 0
    process = psutil.Process(os.getpid())
    started_at = time.monotonic()
    peak_rss_mib = process.memory_info().rss / (1024 * 1024)
    cpu_utilization_samples: list[float] = []

    with log_path.open("w", encoding="utf-8", newline="") as log_file:
        fieldnames = [
            "epoch",
            "training_loss",
            "validation_loss",
            "validation_accuracy",
            "validation_precision_macro",
            "validation_recall_macro",
            "validation_macro_f1",
            "validation_roc_auc",
            "validation_false_positives",
            "validation_legit_false_positive_rate",
            "rss_mib",
            "elapsed_seconds",
        ]
        logger = csv.DictWriter(log_file, fieldnames=fieldnames)
        logger.writeheader()

        for epoch in range(1, args.epochs + 1):
            model.train()
            total_loss = 0.0
            examples_seen = 0
            epoch_started = time.monotonic()

            for batch in train_loader:
                current_available_ram_gib = available_ram_gib()
                if current_available_ram_gib < MIN_AVAILABLE_RAM_GIB:
                    raise RuntimeError(
                        "Training stopped: available RAM fell below "
                        f"{MIN_AVAILABLE_RAM_GIB:.1f} GiB "
                        f"({current_available_ram_gib:.3f} GiB remaining)"
                    )
                if current_available_ram_gib < CRITICAL_AVAILABLE_RAM_GIB:
                    raise RuntimeError(
                        "Training stopped immediately: available RAM is critically low "
                        f"({current_available_ram_gib:.3f} GiB remaining)"
                    )
                labels = batch["labels"].to(device)
                optimizer.zero_grad(set_to_none=True)
                logits = model(
                    batch["input_ids"].to(device),
                    batch["attention_mask"].to(device),
                    batch["character_mask"].to(device),
                )
                loss = criterion(logits, labels)
                loss.backward()
                optimizer.step()

                batch_size = labels.size(0)
                total_loss += float(loss.item()) * batch_size
                examples_seen += batch_size

            training_loss = total_loss / examples_seen
            validation_metrics = evaluate_model(model, validation_loader, device)
            model.eval()
            validation_loss = 0.0
            validation_examples = 0
            with torch.inference_mode():
                for batch in validation_loader:
                    labels = batch["labels"].to(device)
                    logits = model(
                        batch["input_ids"].to(device),
                        batch["attention_mask"].to(device),
                        batch["character_mask"].to(device),
                    )
                    loss = criterion(logits, labels)
                    batch_size = labels.size(0)
                    validation_loss += float(loss.item()) * batch_size
                    validation_examples += batch_size
            validation_loss /= validation_examples
            macro_f1 = float(validation_metrics["macro_f1"])
            rss_mib = process.memory_info().rss / (1024 * 1024)
            peak_rss_mib = max(peak_rss_mib, rss_mib)
            cpu_utilization = psutil.cpu_percent(interval=0.1)
            cpu_utilization_samples.append(cpu_utilization)
            available_after_epoch_gib = available_ram_gib()
            if available_after_epoch_gib < CRITICAL_AVAILABLE_RAM_GIB:
                raise RuntimeError(
                    "Training stopped immediately: available RAM became critically low "
                    f"({available_after_epoch_gib:.3f} GiB remaining)"
                )
            elapsed = time.monotonic() - started_at
            row = {
                "epoch": epoch,
                "training_loss": training_loss,
                "validation_loss": validation_loss,
                "validation_accuracy": validation_metrics["accuracy"],
                "validation_precision_macro": validation_metrics["precision_macro"],
                "validation_recall_macro": validation_metrics["recall_macro"],
                "validation_macro_f1": macro_f1,
                "validation_roc_auc": validation_metrics["roc_auc"],
                "validation_false_positives": validation_metrics["false_positive_count"],
                "validation_legit_false_positive_rate": validation_metrics[
                    "legitimate_false_positive_rate"
                ],
                "rss_mib": rss_mib,
                "elapsed_seconds": elapsed,
            }
            logger.writerow(row)
            log_file.flush()
            print(
                f"epoch={epoch} loss={training_loss:.6f} "
                f"val_macro_f1={macro_f1:.6f} rss_mib={rss_mib:.1f} "
                f"epoch_seconds={time.monotonic() - epoch_started:.1f}"
            )

            if macro_f1 > best_macro_f1:
                best_macro_f1 = macro_f1
                best_epoch = epoch
                epochs_without_improvement = 0
                torch.save(
                    {
                        "model_state_dict": model.state_dict(),
                        "best_epoch": best_epoch,
                        "best_validation_macro_f1": best_macro_f1,
                        "label_to_id": {"legit": 0, "dga": 1},
                    },
                    checkpoint_path,
                )
            else:
                epochs_without_improvement += 1
                if epochs_without_improvement >= args.patience:
                    print(f"early stopping after epoch {epoch}")
                    break

    train_dataset.close()
    validation_dataset.close()
    if best_epoch == 0:
        raise RuntimeError("Training completed without saving a best checkpoint")
    print(
        f"best_epoch={best_epoch} best_validation_macro_f1={best_macro_f1:.6f} "
        f"checkpoint={checkpoint_path}"
    )
    summary = {
        "device": "cpu",
        "seed": args.seed,
        "batch_size": args.batch_size,
        "epochs": args.epochs,
        "training_duration_seconds": time.monotonic() - started_at,
        "peak_process_rss_mib": peak_rss_mib,
        "available_ram_gib_initial": initial_available_ram_gib,
        "available_ram_gib_final": available_ram_gib(),
        "cpu_utilization_percent_samples": cpu_utilization_samples,
        "cpu_utilization_percent_average": (
            sum(cpu_utilization_samples) / len(cpu_utilization_samples)
            if cpu_utilization_samples
            else 0.0
        ),
        "training_loss": training_loss,
        "validation_loss": validation_loss,
        "validation_accuracy": validation_metrics["accuracy"],
        "validation_macro_f1": validation_metrics["macro_f1"],
        "datasets_used": ["train.csv", "validation.csv"],
        "test_or_holdout_loaded": False,
    }
    (args.output_dir / "training_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )


def main() -> None:
    args = build_argument_parser().parse_args()
    train(args)


if __name__ == "__main__":
    main()
