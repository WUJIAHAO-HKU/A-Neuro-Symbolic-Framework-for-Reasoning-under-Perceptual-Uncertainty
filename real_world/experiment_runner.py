"""
High-level orchestration for running real-world stacking experiments.
"""

from __future__ import annotations

import csv
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import torch

from models.neuro_symbolic_translator import (
    NeuroSymbolicTranslator,
    RELATION_NAMES,
)
from real_world.camera_interface import build_camera_interface
from real_world.robot_controller import BaseRobotController, GraspPose, build_robot_controller


@dataclass
class RealWorldTaskConfig:
    name: str
    source_object: str
    target_object: str
    trials: int


class RealWorldExperimentRunner:
    """
    Executes stacking tasks on a real robot using the neural-symbolic translator.
    """

    def __init__(
        self,
        checkpoint_path: str,
        robot_cfg: Dict,
        camera_cfg: Dict,
        tasks_cfg: List[Dict],
        log_dir: str = "real_world/logs",
        device: str = "cuda",
    ):
        self.device = torch.device(device if torch.cuda.is_available() else "cpu")
        self.translator = self._load_translator(checkpoint_path)
        self.translator.to(self.device)
        self.translator.eval()

        self.robot: BaseRobotController = build_robot_controller(robot_cfg)
        self.camera = build_camera_interface(**camera_cfg)
        self.tasks = [
            RealWorldTaskConfig(
                name=cfg["name"],
                source_object=cfg["source_object"],
                target_object=cfg["target_object"],
                trials=int(cfg.get("trials", 20)),
            )
            for cfg in tasks_cfg
        ]

        Path(log_dir).mkdir(parents=True, exist_ok=True)
        self.log_path = Path(log_dir) / f"real_world_results_{int(time.time())}.csv"

    def _load_translator(self, checkpoint_path: str) -> NeuroSymbolicTranslator:
        checkpoint = torch.load(checkpoint_path, map_location="cpu")
        cfg = checkpoint.get("config", {})
        translator = NeuroSymbolicTranslator(
            num_objects=cfg.get("model", {}).get("num_objects", 5),
            num_relations=cfg.get("model", {}).get("num_relations", len(RELATION_NAMES)),
            hidden_dim=cfg.get("model", {}).get("hidden_dim", 256),
            backbone=cfg.get("model", {}).get("backbone", "resnet18"),
        )
        translator.load_state_dict(checkpoint["model_state_dict"])
        translator.eval()
        return translator

    @torch.no_grad()
    def perceive(self):
        rgb, depth = self.camera.capture_frame()
        image = torch.from_numpy(rgb).permute(2, 0, 1).float()[None] / 255.0
        obj_pred, relations = self.translator(image.to(self.device))
        symbols = self.translator.predict_symbols(
            image=rgb,
            object_names=[f"obj_{i}" for i in range(self.translator.num_objects)],
            relation_names=RELATION_NAMES,
        )
        return rgb, depth, obj_pred[0].cpu().numpy(), relations[0].cpu().numpy(), symbols

    def _estimate_grasp_pose(self, obj_idx: int, obj_pred: np.ndarray) -> GraspPose:
        """Converts normalized detector output into workspace coordinates (simple heuristic)."""
        x_norm, y_norm, w_norm, h_norm = obj_pred[obj_idx, :4]
        # Map normalized image coordinates to workspace using camera intrinsics
        x = (x_norm - 0.5) * 0.4  # 40 cm span
        y = (y_norm - 0.5) * 0.4
        z = 0.015 + h_norm * 0.05
        quat = np.array([0, 1, 0, 0], dtype=np.float32)
        return GraspPose(position=np.array([x, y, z], dtype=np.float32), orientation=quat)

    def _plan_stack(self, task: RealWorldTaskConfig) -> Dict[str, GraspPose]:
        _, _, obj_pred, _, _ = self.perceive()
        source_idx = int(task.source_object.split("_")[-1])
        target_idx = int(task.target_object.split("_")[-1])
        source_grasp = self._estimate_grasp_pose(source_idx, obj_pred)
        target_grasp = self._estimate_grasp_pose(target_idx, obj_pred)
        target_grasp.position[2] += 0.05  # place slightly above
        return {"source": source_grasp, "target": target_grasp}

    def run(self):
        with self.log_path.open("w", newline="") as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(["task", "trial", "success", "duration_s"])

            for task in self.tasks:
                successes = 0
                for trial in range(1, task.trials + 1):
                    start = time.time()
                    plan = self._plan_stack(task)
                    success = self._execute_plan(plan)
                    duration = time.time() - start
                    writer.writerow([task.name, trial, int(success), f"{duration:.2f}"])
                    successes += int(success)
                    print(
                        f"[{task.name}] Trial {trial}/{task.trials} - "
                        f"{'SUCCESS' if success else 'FAIL'} ({successes}/{trial})"
                    )
                print(
                    f"[{task.name}] Success rate: {successes}/{task.trials} "
                    f"({100 * successes / task.trials:.1f}%)"
                )
        self.camera.stop()

    def _execute_plan(self, plan: Dict[str, GraspPose]) -> bool:
        try:
            if not self.robot.pick(plan["source"]):
                return False
            return self.robot.place(plan["target"])
        except Exception as exc:  # pragma: no cover - hardware runtime errors
            print(f"[RealWorldExperimentRunner] Execution failed: {exc}")
            return False

