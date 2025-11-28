#!/usr/bin/env python3
"""
Evaluate a trained NeuroSymbolicTranslator on the held-out test set.
Reports precision/recall/F1 per relation type using adaptive thresholds.
"""

import argparse
import os
import sys
from collections import defaultdict

import torch
import yaml
from tqdm import tqdm

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.neuro_symbolic_translator import NeuroSymbolicTranslator, RELATION_NAMES
from utils.dataset import create_dataloaders


RELATION_THRESHOLDS = {
    "On": 0.5,
    "LeftOf": 0.3,
    "CloseTo": 0.3,
    "Clear": 0.3,
    "Touching": 0.3,
}


def load_checkpoint(model, checkpoint_path, device):
    checkpoint = torch.load(checkpoint_path, map_location=device)
    model.load_state_dict(checkpoint["model_state_dict"])
    return checkpoint


def flatten_predictions(model, obj_pred, relations):
    """
    Mirror the flattening logic used during training so that predictions align with dataset labels.
    """
    num_objects = model.num_objects
    num_relations = model.num_relations

    preds = []
    # Binary relations (exclude Clear)
    for rel_idx in range(num_relations - 1):
        for i in range(num_objects):
            for j in range(num_objects):
                if i == j:
                    continue
                preds.append(relations[:, rel_idx, i, j])
    # Clear relation uses object detection confidence
    for obj_idx in range(num_objects):
        preds.append(obj_pred[:, obj_idx, 4])

    return torch.stack(preds, dim=1)


def get_base_dataset(subset):
    dataset = subset
    while hasattr(dataset, "dataset"):
        dataset = dataset.dataset
    return dataset


def evaluate(model, data_loader, device):
    model.eval()
    totals = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})
    bce = torch.nn.BCELoss(reduction="sum")
    total_loss = 0.0
    total_samples = 0

    base_dataset = get_base_dataset(data_loader.dataset)
    idx_to_symbol = {idx: symbol for symbol, idx in base_dataset.symbol_to_idx.items()}

    with torch.no_grad():
        for images, symbols, positions in tqdm(data_loader, desc="Evaluating"):
            images = images.to(device)
            symbols = symbols.to(device)
            positions = positions.to(device)

            obj_pred, relations = model(images, obj_positions_3d=positions)
            preds = flatten_predictions(model, obj_pred, relations)
            preds = torch.clamp(preds, 1e-6, 1 - 1e-6)

            batch_loss = bce(preds, symbols)
            total_loss += batch_loss.item()
            total_samples += symbols.size(0)

            for idx in range(preds.size(1)):
                symbol = idx_to_symbol[idx]
                relation = symbol.split("(")[0]
                threshold = RELATION_THRESHOLDS.get(relation, 0.5)

                pred_label = (preds[:, idx] >= threshold).float()
                true_label = symbols[:, idx]

                tp = ((pred_label == 1) & (true_label == 1)).sum().item()
                fp = ((pred_label == 1) & (true_label == 0)).sum().item()
                fn = ((pred_label == 0) & (true_label == 1)).sum().item()

                totals[relation]["tp"] += tp
                totals[relation]["fp"] += fp
                totals[relation]["fn"] += fn

    avg_loss = total_loss / total_samples
    metrics = {}
    for relation, counts in totals.items():
        tp = counts["tp"]
        fp = counts["fp"]
        fn = counts["fn"]
        precision = tp / (tp + fp + 1e-6)
        recall = tp / (tp + fn + 1e-6)
        f1 = 2 * precision * recall / (precision + recall + 1e-6)
        metrics[relation] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "tp": tp,
            "fp": fp,
            "fn": fn,
        }
    return avg_loss, metrics


def main():
    parser = argparse.ArgumentParser(description="Evaluate trained translator on test set.")
    parser.add_argument("--config", type=str, default="configs/train_config.yaml", help="Path to train config.")
    parser.add_argument("--checkpoint", type=str, default="checkpoints/best_model.pth", help="Model checkpoint path.")
    parser.add_argument("--dataset_path", type=str, default="data/raw/dataset_10000.pkl", help="Dataset pickle path.")
    args = parser.parse_args()

    with open(args.config, "r") as f:
        config = yaml.safe_load(f)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    object_names = [f"obj_{i}" for i in range(config["model"]["num_objects"])]
    if not os.path.exists(args.dataset_path):
        raise FileNotFoundError(f"Dataset not found: {args.dataset_path}")

    _, _, test_loader = create_dataloaders(
        dataset_path=args.dataset_path,
        object_names=object_names,
        relation_names=RELATION_NAMES,
        batch_size=config["training"]["batch_size"],
        train_split=config["data"]["train_split"],
        val_split=config["data"]["val_split"],
        test_split=config["data"]["test_split"],
    )

    model = NeuroSymbolicTranslator(
        num_objects=config["model"]["num_objects"],
        num_relations=config["model"]["num_relations"],
        hidden_dim=config["model"]["hidden_dim"],
        backbone=config["model"]["backbone"],
    ).to(device)

    load_checkpoint(model, args.checkpoint, device)

    avg_loss, metrics = evaluate(model, test_loader, device)

    print("\n=== Evaluation Summary ===")
    print(f"Average BCE Loss: {avg_loss:.4f}")
    for relation in sorted(metrics.keys()):
        m = metrics[relation]
        print(
            f"{relation:>8}: "
            f"Precision={m['precision']:.3f}, Recall={m['recall']:.3f}, F1={m['f1']:.3f} "
            f"(TP={m['tp']}, FP={m['fp']}, FN={m['fn']})"
        )


if __name__ == "__main__":
    main()

