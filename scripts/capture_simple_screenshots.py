#!/usr/bin/env python3
"""
Simplified script to capture robot experiment screenshots.
This version can work with existing video recordings or live experiments.
"""

import argparse
import cv2
import numpy as np
from pathlib import Path
from datetime import datetime


def capture_from_video(video_path: str, output_dir: str, timestamps: list):
    """
    Extract frames from a video at specific timestamps.
    
    Args:
        video_path: Path to video file
        output_dir: Output directory for screenshots
        timestamps: List of timestamps in seconds to capture
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    frame_names = ["initial", "detection", "pick", "place", "final"]
    
    for i, timestamp in enumerate(timestamps):
        frame_number = int(timestamp * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        
        ret, frame = cap.read()
        if ret:
            filename = output_dir / f"{frame_names[i] if i < len(frame_names) else f'frame_{i}'}.png"
            cv2.imwrite(str(filename), frame)
            print(f"Captured frame at {timestamp}s: {filename}")
        else:
            print(f"Failed to capture frame at {timestamp}s")
    
    cap.release()


def capture_from_camera(output_dir: str, num_frames: int = 5, interval: float = 2.0):
    """
    Capture frames directly from camera.
    
    Args:
        output_dir: Output directory for screenshots
        num_frames: Number of frames to capture
        interval: Time interval between captures (seconds)
    """
    import time
    
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Try to open camera (adjust index if needed)
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("Error: Could not open camera")
        return
    
    frame_names = ["initial", "detection", "pick", "place", "final"]
    
    print("Starting capture sequence...")
    print("Press SPACE to capture, ESC to skip, Q to quit")
    
    for i in range(num_frames):
        print(f"\nFrame {i+1}/{num_frames}: {frame_names[i] if i < len(frame_names) else 'frame'}")
        print("Position the scene and press SPACE to capture...")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Failed to read frame")
                break
            
            # Display frame
            cv2.imshow('Camera - Press SPACE to capture, ESC to skip, Q to quit', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):  # Space to capture
                filename = output_dir / f"{frame_names[i] if i < len(frame_names) else f'frame_{i}'}.png"
                cv2.imwrite(str(filename), frame)
                print(f"Captured: {filename}")
                time.sleep(0.5)  # Brief pause
                break
            elif key == ord('q'):  # Q to quit
                print("Capture cancelled")
                cap.release()
                cv2.destroyAllWindows()
                return
            elif key == 27:  # ESC to skip
                print("Skipped")
                break
        
        if i < num_frames - 1:
            time.sleep(interval)
    
    cap.release()
    cv2.destroyAllWindows()
    print(f"\nCapture complete! Saved {num_frames} frames to {output_dir}")


def create_composite(images_dir: str, output_path: str, layout: str = "horizontal"):
    """
    Create a composite image from multiple screenshots.
    
    Args:
        images_dir: Directory containing input images
        output_path: Output path for composite image
        layout: "horizontal", "vertical", or "grid"
    """
    from PIL import Image
    
    images_dir = Path(images_dir)
    image_files = sorted(images_dir.glob("*.png"))
    
    if not image_files:
        print(f"No PNG images found in {images_dir}")
        return
    
    # Load images
    images = [Image.open(img) for img in image_files[:5]]  # Max 5 images
    
    if layout == "horizontal":
        total_width = sum(img.width for img in images)
        max_height = max(img.height for img in images)
        composite = Image.new("RGB", (total_width, max_height), (255, 255, 255))
        
        x_offset = 0
        for img in images:
            composite.paste(img, (x_offset, 0))
            x_offset += img.width
    
    elif layout == "vertical":
        max_width = max(img.width for img in images)
        total_height = sum(img.height for img in images)
        composite = Image.new("RGB", (max_width, total_height), (255, 255, 255))
        
        y_offset = 0
        for img in images:
            composite.paste(img, (0, y_offset))
            y_offset += img.height
    
    else:  # grid
        cols = 3
        rows = (len(images) + cols - 1) // cols
        img_width = images[0].width
        img_height = images[0].height
        
        composite = Image.new("RGB", (img_width * cols, img_height * rows), (255, 255, 255))
        
        for idx, img in enumerate(images):
            row = idx // cols
            col = idx % cols
            composite.paste(img, (col * img_width, row * img_height))
    
    composite.save(output_path, "PNG", dpi=(300, 300))
    print(f"Created composite image: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Capture robot experiment screenshots")
    parser.add_argument(
        "--mode",
        choices=["video", "camera", "composite"],
        default="camera",
        help="Capture mode"
    )
    parser.add_argument(
        "--video",
        type=str,
        help="Video file path (for video mode)"
    )
    parser.add_argument(
        "--timestamps",
        type=float,
        nargs="+",
        default=[0, 5, 10, 15, 20],
        help="Timestamps in seconds (for video mode)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="paper/figures/robot_screenshots",
        help="Output directory"
    )
    parser.add_argument(
        "--num-frames",
        type=int,
        default=5,
        help="Number of frames to capture (for camera mode)"
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=2.0,
        help="Interval between captures in seconds (for camera mode)"
    )
    parser.add_argument(
        "--composite-output",
        type=str,
        help="Output path for composite image (for composite mode)"
    )
    parser.add_argument(
        "--layout",
        choices=["horizontal", "vertical", "grid"],
        default="grid",
        help="Layout for composite image"
    )
    
    args = parser.parse_args()
    
    if args.mode == "video":
        if not args.video:
            print("Error: --video required for video mode")
            return
        capture_from_video(args.video, args.output, args.timestamps)
    
    elif args.mode == "camera":
        capture_from_camera(args.output, args.num_frames, args.interval)
    
    elif args.mode == "composite":
        if not args.composite_output:
            args.composite_output = Path(args.output).parent / "real_world_robots.png"
        create_composite(args.output, args.composite_output, args.layout)


if __name__ == "__main__":
    main()

