"""
Real-world camera interface utilities for sim-to-real experiments.
Supports Intel RealSense (D435/D455) by default and provides hooks for Azure Kinect.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

import numpy as np

try:
    import pyrealsense2 as rs  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    rs = None


@dataclass
class CameraCalibration:
    """Stores intrinsic and extrinsic calibration for an RGB-D camera."""

    intrinsics: np.ndarray  # 3x3
    distortion: np.ndarray  # 1x5 or 1x8
    extrinsics: np.ndarray  # 4x4 transformation from camera to base

    @classmethod
    def from_json(cls, path: str | Path) -> "CameraCalibration":
        path = Path(path)
        data = json.loads(path.read_text())
        return cls(
            intrinsics=np.asarray(data["intrinsics"], dtype=np.float32),
            distortion=np.asarray(data["distortion"], dtype=np.float32),
            extrinsics=np.asarray(data["extrinsics"], dtype=np.float32),
        )


class MockCameraInterface:
    """Mock camera interface for use when pyrealsense2 is not available.
    Generates synthetic RGB-D images or loads from file if provided.
    """
    
    def __init__(
        self,
        serial: Optional[str] = None,
        calibration: Optional[CameraCalibration] = None,
        width: int = 640,
        height: int = 480,
        fps: int = 30,
        image_path: Optional[str] = None,
    ):
        self.width = width
        self.height = height
        self.fps = fps
        self.calibration = calibration
        self.image_path = image_path
        print("Warning: Using mock camera interface (pyrealsense2 not available)")
        
        # Try to load image if path provided
        if image_path and Path(image_path).exists():
            try:
                import cv2
                self._test_image = cv2.imread(image_path)
                if self._test_image is not None:
                    self._test_image = cv2.resize(self._test_image, (width, height))
                    print(f"Loaded test image from: {image_path}")
                else:
                    self._test_image = None
            except Exception as e:
                print(f"Warning: Could not load image from {image_path}: {e}")
                self._test_image = None
        else:
            self._test_image = None
    
    def capture_frame(self) -> Tuple[np.ndarray, np.ndarray]:
        """Returns (rgb, depth) arrays - synthetic or from loaded image."""
        if self._test_image is not None:
            # Use loaded image
            rgb = self._test_image.copy()
        else:
            # Generate synthetic RGB image (tabletop scene with colored objects)
            rgb = np.zeros((self.height, self.width, 3), dtype=np.uint8)
            # Background (table)
            rgb[:, :] = [50, 50, 50]  # Dark gray table
            
            # Add some colored rectangles as "objects"
            # Use a fixed seed for consistent object placement across frames
            rng = np.random.RandomState(42)
            for i in range(3):
                x = rng.randint(100, self.width - 100)
                y = rng.randint(100, self.height - 100)
                w = rng.randint(50, 150)
                h = rng.randint(50, 150)
                color = rng.randint(100, 255, 3).tolist()
                rgb[y:y+h, x:x+w] = color
        
        # Generate synthetic depth (simple gradient + noise)
        depth = np.ones((self.height, self.width), dtype=np.float32) * 0.5  # 0.5m default
        # Add some variation (use different seed for depth to avoid correlation)
        rng_depth = np.random.RandomState(123)
        depth += rng_depth.randn(self.height, self.width).astype(np.float32) * 0.05
        depth = np.clip(depth, 0.1, 2.0)  # Clamp to reasonable range
        
        return rgb, depth
    
    def stop(self):
        """Mock stop - does nothing."""
        pass


class RealSenseInterface:
    """Wrapper around pyrealsense2 for RGB-D streaming."""

    def __init__(
        self,
        serial: Optional[str] = None,
        calibration: Optional[CameraCalibration] = None,
        width: int = 640,
        height: int = 480,
        fps: int = 30,
    ):
        if rs is None:
            raise ImportError("pyrealsense2 is required for RealSenseInterface")

        self.width = width
        self.height = height
        self.fps = fps
        self.calibration = calibration

        self.pipeline = rs.pipeline()
        self.config = rs.config()
        if serial:
            self.config.enable_device(serial)
        self.config.enable_stream(rs.stream.color, width, height, rs.format.bgr8, fps)
        self.config.enable_stream(rs.stream.depth, width, height, rs.format.z16, fps)

        self.align = rs.align(rs.stream.color)
        self.pipeline.start(self.config)
        time.sleep(1.0)  # allow auto-exposure to settle

    def capture_frame(self) -> Tuple[np.ndarray, np.ndarray]:
        """Returns (rgb, depth) arrays."""
        frames = self.pipeline.wait_for_frames()
        aligned = self.align.process(frames)
        color_frame = aligned.get_color_frame()
        depth_frame = aligned.get_depth_frame()

        if not color_frame or not depth_frame:
            raise RuntimeError("Incomplete RealSense frame")

        color = np.asanyarray(color_frame.get_data()).copy()
        depth = np.asanyarray(depth_frame.get_data()).astype(np.float32) / 1000.0
        return color, depth

    def stop(self):
        self.pipeline.stop()


class AzureKinectInterface:
    """
    Placeholder for Azure Kinect DK integration.
    Implemented as a stub to keep the API consistent; actual integration can use pyk4a.
    """

    def __init__(self, calibration: Optional[CameraCalibration] = None):
        self.calibration = calibration
        self._warn_once()

    def _warn_once(self):
        print(
            "[AzureKinectInterface] Azure Kinect support is not fully implemented in this repository.\n"
            "Please integrate pyk4a or the official SDK and ensure capture_frame returns (rgb, depth)."
        )

    def capture_frame(self) -> Tuple[np.ndarray, np.ndarray]:  # pragma: no cover - placeholder
        raise NotImplementedError("Azure Kinect support not implemented. See _warn_once message.")

    def stop(self):
        pass


def build_camera_interface(
    camera_type: str,
    calibration_path: Optional[str] = None,
    use_mock: bool = False,
    **kwargs,
):
    """
    Factory that instantiates the requested camera interface.
    
    Args:
        camera_type: Type of camera ("realsense", "azure_kinect", etc.)
        calibration_path: Path to calibration JSON file
        use_mock: If True, use mock interface even if real camera is available.
                  If False and real camera library is not available, automatically use mock.
        **kwargs: Additional arguments passed to camera interface
    
    Returns:
        Camera interface instance
    """
    calibration = (
        CameraCalibration.from_json(calibration_path) if calibration_path else None
    )

    camera_type = camera_type.lower()
    if camera_type in {"realsense", "intel_realsense"}:
        # If pyrealsense2 is not available, automatically use mock
        if rs is None:
            use_mock = True
        
        if use_mock:
            return MockCameraInterface(calibration=calibration, **kwargs)
        return RealSenseInterface(calibration=calibration, **kwargs)
    if camera_type in {"azure", "azure_kinect"}:
        return AzureKinectInterface(calibration=calibration)
    raise ValueError(f"Unsupported camera type: {camera_type}")

