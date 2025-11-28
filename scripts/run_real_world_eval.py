#!/usr/bin/env python3
"""
Entry point for running real-world stacking experiments on physical robots.
"""

import argparse
import yaml

from real_world.experiment_runner import RealWorldExperimentRunner


def main(config_path: str):
    with open(config_path, "r") as f:
        cfg = yaml.safe_load(f)

    runner = RealWorldExperimentRunner(
        checkpoint_path=cfg["model"]["checkpoint"],
        robot_cfg=cfg["robot"],
        camera_cfg=cfg["camera"],
        tasks_cfg=cfg["tasks"],
        log_dir=cfg.get("logging", {}).get("dir", "real_world/logs"),
        device=cfg.get("model", {}).get("device", "cuda"),
    )
    runner.run()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run real-world stacking experiments.")
    parser.add_argument(
        "--config",
        type=str,
        default="configs/real_world_eval.yaml",
        help="Path to real-world evaluation config.",
    )
    args = parser.parse_args()
    main(args.config)

