#!/usr/bin/env python3
"""
Script to capture screenshots during real-world robot experiments.
Captures key frames at different stages of the manipulation task and
saves them in a format suitable for paper figures.

Usage:
    python scripts/capture_robot_experiment_screenshots.py --robot panda --task simple_stack --output figures/
"""

import argparse
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple, TYPE_CHECKING

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Handle PIL/Pillow version compatibility
try:
    # Pillow >= 9.0.0
    RESAMPLE = Image.Resampling.LANCZOS
except AttributeError:
    # Pillow < 9.0.0
    RESAMPLE = Image.LANCZOS

# Import project modules
try:
    import torch
    from models.neuro_symbolic_translator import NeuroSymbolicTranslator, RELATION_NAMES
    from real_world.camera_interface import build_camera_interface
    from real_world.robot_controller import BaseRobotController, build_robot_controller
    IMPORTS_AVAILABLE = True
except ImportError as e:
    print(f"Error: Failed to import required modules: {e}")
    print("Please ensure you are running from the project root directory.")
    print("And that all dependencies are installed:")
    print("  pip install torch torchvision opencv-python pillow numpy")
    IMPORTS_AVAILABLE = False
    # Create dummy types for type checking
    if TYPE_CHECKING:
        from typing import Any
        NeuroSymbolicTranslator = Any
        BaseRobotController = Any
        RELATION_NAMES = []


class ExperimentScreenshotCapture:
    """Captures and annotates screenshots during robot experiments."""

    def __init__(
        self,
        checkpoint_path: str,
        robot_cfg: Dict,
        camera_cfg: Dict,
        output_dir: str = "paper/figures/robot_screenshots",
        device: str = "cuda",
    ):
        if not IMPORTS_AVAILABLE:
            raise ImportError("Required modules are not available. Please check dependencies.")
        
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.device = torch.device(device if torch.cuda.is_available() else "cpu")
        self.translator = self._load_translator(checkpoint_path)
        self.translator.to(self.device)
        self.translator.eval()

        self.robot: BaseRobotController = build_robot_controller(robot_cfg)
        self.camera = build_camera_interface(**camera_cfg)
        
        self.captured_frames: List[Dict] = []

    def _load_translator(self, checkpoint_path: str):
        """Load the neural-symbolic translator from checkpoint."""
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
    def perceive(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, Dict]:
        """Capture frame and run perception."""
        rgb, depth = self.camera.capture_frame()
        image = torch.from_numpy(rgb).permute(2, 0, 1).float()[None] / 255.0
        obj_pred, relations = self.translator(image.to(self.device))
        symbols = self.translator.predict_symbols(
            image=rgb,
            object_names=[f"obj_{i}" for i in range(self.translator.num_objects)],
            relation_names=RELATION_NAMES,
        )
        return rgb, depth, obj_pred[0].cpu().numpy(), relations[0].cpu().numpy(), symbols

    def capture_initial_scene(self, stage_name: str = "initial") -> str:
        """Capture the initial scene before manipulation."""
        rgb, depth, obj_pred, relations, symbols = self.perceive()
        
        annotated = self._annotate_image(rgb, obj_pred, symbols, stage_name)
        filename = self._save_image(annotated, f"{stage_name}_scene.png")
        
        self.captured_frames.append({
            "stage": stage_name,
            "rgb": rgb,
            "depth": depth,
            "obj_pred": obj_pred,
            "symbols": symbols,
            "filename": filename,
        })
        
        return filename

    def capture_detection_results(self, stage_name: str = "detection") -> str:
        """Capture scene with object detection and symbol prediction results."""
        rgb, depth, obj_pred, relations, symbols = self.perceive()
        
        annotated = self._annotate_image(
            rgb, obj_pred, symbols, stage_name, 
            show_detections=True, show_symbols=True
        )
        filename = self._save_image(annotated, f"{stage_name}_results.png")
        
        self.captured_frames.append({
            "stage": stage_name,
            "rgb": rgb,
            "depth": depth,
            "obj_pred": obj_pred,
            "symbols": symbols,
            "filename": filename,
        })
        
        return filename

    def capture_pick_action(self, obj_idx: int, stage_name: str = "pick") -> str:
        """Capture the robot picking an object."""
        rgb, depth, obj_pred, relations, symbols = self.perceive()
        
        annotated = self._annotate_image(
            rgb, obj_pred, symbols, f"{stage_name}_obj_{obj_idx}",
            highlight_object=obj_idx
        )
        filename = self._save_image(annotated, f"{stage_name}_action.png")
        
        self.captured_frames.append({
            "stage": stage_name,
            "rgb": rgb,
            "depth": depth,
            "obj_pred": obj_pred,
            "symbols": symbols,
            "filename": filename,
        })
        
        return filename

    def capture_place_action(self, target_idx: int, stage_name: str = "place") -> str:
        """Capture the robot placing an object."""
        rgb, depth, obj_pred, relations, symbols = self.perceive()
        
        annotated = self._annotate_image(
            rgb, obj_pred, symbols, f"{stage_name}_target_{target_idx}",
            highlight_object=target_idx
        )
        filename = self._save_image(annotated, f"{stage_name}_action.png")
        
        self.captured_frames.append({
            "stage": stage_name,
            "rgb": rgb,
            "depth": depth,
            "obj_pred": obj_pred,
            "symbols": symbols,
            "filename": filename,
        })
        
        return filename

    def capture_final_state(self, stage_name: str = "final") -> str:
        """Capture the final state after task completion."""
        rgb, depth, obj_pred, relations, symbols = self.perceive()
        
        annotated = self._annotate_image(
            rgb, obj_pred, symbols, stage_name,
            show_detections=True, show_symbols=True, show_success=True
        )
        filename = self._save_image(annotated, f"{stage_name}_state.png")
        
        self.captured_frames.append({
            "stage": stage_name,
            "rgb": rgb,
            "depth": depth,
            "obj_pred": obj_pred,
            "symbols": symbols,
            "filename": filename,
        })
        
        return filename

    def _annotate_image(
        self,
        rgb: np.ndarray,
        obj_pred: np.ndarray,
        symbols: Dict,
        stage_name: str,
        show_detections: bool = False,
        show_symbols: bool = False,
        highlight_object: Optional[int] = None,
        show_success: bool = False,
    ) -> np.ndarray:
        """Annotate image with detection boxes, labels, and symbols."""
        # Convert BGR to RGB for PIL
        img_rgb = cv2.cvtColor(rgb, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(img_rgb)
        draw = ImageDraw.Draw(pil_img)
        
        h, w = rgb.shape[:2]
        
        # Try to load a font, fallback to default if not available
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
            font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
        except:
            font = ImageFont.load_default()
            font_small = ImageFont.load_default()
        
        # Draw object detection boxes
        if show_detections:
            for i, pred in enumerate(obj_pred):
                if pred[4] > 0.3:  # confidence threshold
                    x_norm, y_norm, w_norm, h_norm = pred[:4]
                    x1 = int((x_norm - w_norm/2) * w)
                    y1 = int((y_norm - h_norm/2) * h)
                    x2 = int((x_norm + w_norm/2) * w)
                    y2 = int((y_norm + h_norm/2) * h)
                    
                    # Highlight specific object
                    color = (255, 0, 0) if highlight_object == i else (0, 255, 0)
                    width = 3 if highlight_object == i else 2
                    
                    draw.rectangle([x1, y1, x2, y2], outline=color, width=width)
                    label = f"obj_{i}"
                    draw.text((x1, y1 - 25), label, fill=color, font=font_small)
        
        # Draw symbol predictions
        if show_symbols and symbols:
            y_offset = 30
            # Group symbols by relation name
            # symbols format: {"On(obj_0,obj_1)": 0.8, "LeftOf(obj_0,obj_2)": 0.6, ...}
            relation_counts = {}
            relation_confidences = {}
            for predicate, confidence in symbols.items():
                # Extract relation name from predicate string (e.g., "On(obj_0,obj_1)" -> "On")
                if '(' in predicate:
                    rel_name = predicate.split('(')[0]
                    if rel_name not in relation_counts:
                        relation_counts[rel_name] = 0
                        relation_confidences[rel_name] = []
                    if confidence > 0.5:  # Only count high-confidence predictions
                        relation_counts[rel_name] += 1
                    relation_confidences[rel_name].append(confidence)
            
            # Display relation statistics
            for rel_name in sorted(relation_counts.keys()):
                count = relation_counts[rel_name]
                if relation_confidences[rel_name]:
                    avg_conf = sum(relation_confidences[rel_name]) / len(relation_confidences[rel_name])
                    text = f"{rel_name}: {count} detected (avg: {avg_conf:.2f})"
                else:
                    text = f"{rel_name}: {count} detected"
                draw.text((10, y_offset), text, fill=(255, 255, 0), font=font_small)
                y_offset += 20
        
        # Add stage label
        stage_label = stage_name.replace("_", " ").title()
        draw.text((10, 10), stage_label, fill=(255, 255, 255), font=font)
        
        # Add success indicator
        if show_success:
            draw.text((w - 150, 10), "SUCCESS", fill=(0, 255, 0), font=font)
        
        return np.array(pil_img)

    def _save_image(self, image: np.ndarray, filename: str) -> str:
        """Save image as high-quality PNG."""
        filepath = self.output_dir / filename
        # Convert RGB to BGR for cv2
        img_bgr = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
        cv2.imwrite(str(filepath), img_bgr, [cv2.IMWRITE_PNG_COMPRESSION, 0])
        print(f"Saved: {filepath}")
        return str(filepath)

    def create_composite_figure(
        self,
        robot_name: str,
        task_name: str,
        output_filename: str = "real_world_robots.png",
    ) -> str:
        """Create a composite figure from captured frames."""
        if len(self.captured_frames) < 3:
            print("Warning: Not enough frames captured. Need at least 3 frames.")
            return ""
        
        # Select key frames: initial, detection, pick, place, final
        key_stages = ["initial", "detection", "pick", "place", "final"]
        selected_frames = []
        
        for stage in key_stages:
            for frame in self.captured_frames:
                if stage in frame["stage"]:
                    selected_frames.append(frame)
                    break
        
        if len(selected_frames) < 3:
            # Fallback: use first 5 frames
            selected_frames = self.captured_frames[:5]
        
        # Create grid layout (2 rows x 3 cols or 1 row x 5 cols)
        n_frames = len(selected_frames)
        if n_frames <= 3:
            cols = n_frames
            rows = 1
        else:
            cols = 3
            rows = 2
        
        frame_size = (640, 480)  # Standard size for each frame
        composite_width = frame_size[0] * cols
        composite_height = frame_size[1] * rows
        
        composite = Image.new("RGB", (composite_width, composite_height), (255, 255, 255))
        
        for idx, frame_data in enumerate(selected_frames[:rows * cols]):
            row = idx // cols
            col = idx % cols
            
            # Load the saved image
            img_path = frame_data["filename"]
            img = Image.open(img_path)
            img = img.resize(frame_size, RESAMPLE)
            
            x_offset = col * frame_size[0]
            y_offset = row * frame_size[1]
            composite.paste(img, (x_offset, y_offset))
        
        # Save composite
        output_path = self.output_dir.parent / output_filename
        composite.save(output_path, "PNG", dpi=(300, 300))
        print(f"Created composite figure: {output_path}")
        return str(output_path)

    def run_capture_sequence(self, task_name: str, source_obj: int, target_obj: int):
        """Run a complete capture sequence for a stacking task."""
        print(f"\n=== Capturing experiment sequence: {task_name} ===")
        
        # 1. Initial scene
        print("1. Capturing initial scene...")
        self.capture_initial_scene("initial")
        time.sleep(1)
        
        # 2. Detection results
        print("2. Capturing detection results...")
        self.capture_detection_results("detection")
        time.sleep(1)
        
        # 3. Pick action
        print(f"3. Capturing pick action (obj_{source_obj})...")
        self.capture_pick_action(source_obj, "pick")
        time.sleep(1)
        
        # 4. Place action
        print(f"4. Capturing place action (target: obj_{target_obj})...")
        self.capture_place_action(target_obj, "place")
        time.sleep(1)
        
        # 5. Final state
        print("5. Capturing final state...")
        self.capture_final_state("final")
        
        print(f"\n=== Capture sequence complete ===")
        print(f"Captured {len(self.captured_frames)} frames")
        
        return self.captured_frames

    def cleanup(self):
        """Clean up resources."""
        self.camera.stop()


def main():
    parser = argparse.ArgumentParser(
        description="Capture screenshots during robot experiments"
    )
    parser.add_argument(
        "--checkpoint",
        type=str,
        default="checkpoints/best_model_20250718.pth",
        help="Path to model checkpoint",
    )
    parser.add_argument(
        "--robot",
        type=str,
        choices=["panda", "ur5"],
        default="panda",
        help="Robot type",
    )
    parser.add_argument(
        "--task",
        type=str,
        choices=["simple_stack", "complex_stack"],
        default="simple_stack",
        help="Task type",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="paper/figures/robot_screenshots",
        help="Output directory for screenshots",
    )
    parser.add_argument(
        "--composite",
        action="store_true",
        help="Create composite figure after capture",
    )
    parser.add_argument(
        "--source-obj",
        type=int,
        default=0,
        help="Source object index for stacking",
    )
    parser.add_argument(
        "--target-obj",
        type=int,
        default=1,
        help="Target object index for stacking",
    )
    
    args = parser.parse_args()
    
    # Configure robot
    robot_cfg = {"type": args.robot}
    
    # Configure camera
    if args.robot == "panda":
        camera_cfg = {
            "camera_type": "realsense",
            "serial": None,  # Auto-detect
            "width": 640,
            "height": 480,
        }
    else:  # UR5
        camera_cfg = {
            "camera_type": "azure_kinect",
        }
    
    # Create capture instance
    capture = ExperimentScreenshotCapture(
        checkpoint_path=args.checkpoint,
        robot_cfg=robot_cfg,
        camera_cfg=camera_cfg,
        output_dir=args.output,
    )
    
    try:
        # Run capture sequence
        frames = capture.run_capture_sequence(
            task_name=args.task,
            source_obj=args.source_obj,
            target_obj=args.target_obj,
        )
        
        # Create composite if requested
        if args.composite:
            robot_name = "panda" if args.robot == "panda" else "ur5"
            capture.create_composite_figure(
                robot_name=robot_name,
                task_name=args.task,
                output_filename=f"real_world_{robot_name}_{args.task}.png",
            )
        
    except KeyboardInterrupt:
        print("\nCapture interrupted by user")
    except Exception as e:
        print(f"Error during capture: {e}")
        import traceback
        traceback.print_exc()
    finally:
        capture.cleanup()


if __name__ == "__main__":
    main()

