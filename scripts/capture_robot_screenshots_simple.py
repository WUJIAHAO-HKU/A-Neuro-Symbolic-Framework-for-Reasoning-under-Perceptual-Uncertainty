#!/usr/bin/env python3
"""
Simplified robot experiment screenshot capture script.
This version works without requiring the full project dependencies.
You can use it to capture screenshots from:
1. Video recordings of experiments
2. Live camera feed
3. Existing image files

Usage:
    # From video
    python scripts/capture_robot_screenshots_simple.py --mode video --video experiment.mp4
    
    # From camera
    python scripts/capture_robot_screenshots_simple.py --mode camera
    
    # Create composite
    python scripts/capture_robot_screenshots_simple.py --mode composite --input paper/figures/robot_screenshots
"""

import argparse
import cv2
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def capture_from_video(video_path: str, output_dir: str, timestamps: list):
    """Extract frames from video at specific timestamps."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Error: Could not open video {video_path}")
        return
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps if fps > 0 else 0
    
    print(f"Video info: {total_frames} frames, {fps:.2f} fps, {duration:.2f}s duration")
    
    frame_names = ["initial_scene", "detection_results", "pick_action", "place_action", "final_state"]
    
    for i, timestamp in enumerate(timestamps):
        if timestamp > duration:
            print(f"Warning: Timestamp {timestamp}s exceeds video duration {duration:.2f}s")
            continue
            
        frame_number = int(timestamp * fps)
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
        
        ret, frame = cap.read()
        if ret:
            filename = output_dir / f"{frame_names[i] if i < len(frame_names) else f'frame_{i}'}.png"
            cv2.imwrite(str(filename), frame)
            print(f"✓ Captured frame at {timestamp:.1f}s ({frame_number}/{total_frames}): {filename.name}")
        else:
            print(f"✗ Failed to capture frame at {timestamp:.1f}s")
    
    cap.release()
    print(f"\nSaved {len([f for f in output_dir.glob('*.png')])} frames to {output_dir}")


def capture_from_camera(output_dir: str, num_frames: int = 5):
    """Capture frames directly from camera with manual trigger."""
    import time
    
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Try to open camera (adjust index if needed: 0, 1, 2, etc.)
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("Error: Could not open camera. Trying camera index 1...")
        cap = cv2.VideoCapture(1)
        if not cap.isOpened():
            print("Error: Could not open any camera")
            return
    
    # Set camera resolution
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    frame_names = ["initial_scene", "detection_results", "pick_action", "place_action", "final_state"]
    
    print("\n" + "="*60)
    print("Camera Capture Mode")
    print("="*60)
    print("Instructions:")
    print("  - SPACE: Capture current frame")
    print("  - ESC: Skip this frame")
    print("  - Q: Quit")
    print("="*60)
    
    captured_count = 0
    
    for i in range(num_frames):
        frame_name = frame_names[i] if i < len(frame_names) else f"frame_{i}"
        print(f"\n[{i+1}/{num_frames}] {frame_name.replace('_', ' ').title()}")
        print("Position the scene and press SPACE to capture...")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Failed to read frame from camera")
                break
            
            # Display instructions on frame
            display_frame = frame.copy()
            cv2.putText(display_frame, f"Frame {i+1}/{num_frames}: {frame_name}", 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(display_frame, "SPACE=Capture, ESC=Skip, Q=Quit", 
                       (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            cv2.imshow('Robot Experiment Capture - Press SPACE to capture', display_frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):  # Space to capture
                filename = output_dir / f"{frame_name}.png"
                cv2.imwrite(str(filename), frame)
                print(f"  ✓ Captured: {filename.name}")
                captured_count += 1
                time.sleep(0.3)  # Brief pause
                break
            elif key == ord('q'):  # Q to quit
                print("\nCapture cancelled by user")
                cap.release()
                cv2.destroyAllWindows()
                return
            elif key == 27:  # ESC to skip
                print(f"  ⊘ Skipped {frame_name}")
                break
        
        if i < num_frames - 1:
            time.sleep(0.5)
    
    cap.release()
    cv2.destroyAllWindows()
    print(f"\n{'='*60}")
    print(f"Capture complete! Saved {captured_count} frames to {output_dir}")
    print(f"{'='*60}")


def create_composite(images_dir: str, output_path: str, layout: str = "grid", labels: list = None):
    """Create a composite image from multiple screenshots."""
    images_dir = Path(images_dir)
    image_files = sorted(images_dir.glob("*.png"))
    
    if not image_files:
        print(f"Error: No PNG images found in {images_dir}")
        return
    
    # Filter for key frames if they exist
    key_frames = ["initial_scene", "detection_results", "pick_action", "place_action", "final_state"]
    selected_files = []
    
    for key in key_frames:
        matching = [f for f in image_files if key in f.name]
        if matching:
            selected_files.append(matching[0])
    
    # If no key frames found, use all images
    if not selected_files:
        selected_files = image_files[:5]
    
    print(f"Creating composite from {len(selected_files)} images...")
    
    # Load and resize images
    images = []
    for img_file in selected_files:
        img = Image.open(img_file)
        # Resize to standard size
        img = img.resize((640, 480), Image.Resampling.LANCZOS)
        images.append(img)
        print(f"  - {img_file.name}")
    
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
    
    else:  # grid (2x3 or 3x2)
        cols = 3
        rows = (len(images) + cols - 1) // cols
        img_width = images[0].width
        img_height = images[0].height
        
        composite = Image.new("RGB", (img_width * cols, img_height * rows), (255, 255, 255))
        
        # Try to load font for labels
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        except:
            font = ImageFont.load_default()
        
        draw = ImageDraw.Draw(composite)
        
        for idx, img in enumerate(images):
            row = idx // cols
            col = idx % cols
            x_offset = col * img_width
            y_offset = row * img_height
            
            composite.paste(img, (x_offset, y_offset))
            
            # Add label if provided
            if labels and idx < len(labels):
                label = labels[idx]
                # Draw semi-transparent background for label
                text_bbox = draw.textbbox((0, 0), label, font=font)
                text_width = text_bbox[2] - text_bbox[0]
                text_height = text_bbox[3] - text_bbox[1]
                
                label_x = x_offset + (img_width - text_width) // 2
                label_y = y_offset + 10
                
                # Background rectangle
                padding = 5
                draw.rectangle(
                    [label_x - padding, label_y - padding, 
                     label_x + text_width + padding, label_y + text_height + padding],
                    fill=(0, 0, 0, 180)
                )
                draw.text((label_x, label_y), label, fill=(255, 255, 255), font=font)
    
    # Save with high DPI
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    composite.save(output_path, "PNG", dpi=(300, 300))
    print(f"\n✓ Created composite image: {output_path}")
    print(f"  Size: {composite.width}x{composite.height} pixels")
    return str(output_path)


def main():
    parser = argparse.ArgumentParser(
        description="Capture robot experiment screenshots (simplified version)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Extract frames from video
  python scripts/capture_robot_screenshots_simple.py --mode video \\
      --video experiment_recording.mp4 \\
      --timestamps 0 10 20 30 40

  # Capture from live camera
  python scripts/capture_robot_screenshots_simple.py --mode camera \\
      --output paper/figures/robot_screenshots

  # Create composite figure
  python scripts/capture_robot_screenshots_simple.py --mode composite \\
      --input paper/figures/robot_screenshots \\
      --output paper/figures/real_world_robots.png
        """
    )
    
    parser.add_argument(
        "--mode",
        choices=["video", "camera", "composite"],
        required=True,
        help="Capture mode: video (extract from video), camera (live capture), or composite (combine images)"
    )
    parser.add_argument(
        "--video",
        type=str,
        help="Video file path (required for video mode)"
    )
    parser.add_argument(
        "--timestamps",
        type=float,
        nargs="+",
        default=[0, 5, 10, 15, 20],
        help="Timestamps in seconds to extract (for video mode). Default: 0 5 10 15 20"
    )
    parser.add_argument(
        "--input",
        type=str,
        default="paper/figures/robot_screenshots",
        help="Input directory (for composite mode) or output directory (for other modes)"
    )
    parser.add_argument(
        "--output",
        type=str,
        help="Output directory (for video/camera mode) or output file (for composite mode)"
    )
    parser.add_argument(
        "--num-frames",
        type=int,
        default=5,
        help="Number of frames to capture (for camera mode). Default: 5"
    )
    parser.add_argument(
        "--layout",
        choices=["horizontal", "vertical", "grid"],
        default="grid",
        help="Layout for composite image. Default: grid"
    )
    parser.add_argument(
        "--labels",
        type=str,
        nargs="+",
        help="Labels for composite image (e.g., 'Initial' 'Detection' 'Pick' 'Place' 'Final')"
    )
    
    args = parser.parse_args()
    
    if args.mode == "video":
        if not args.video:
            parser.error("--video is required for video mode")
        output_dir = args.output or args.input
        capture_from_video(args.video, output_dir, args.timestamps)
        
        # Auto-create composite if output specified
        if args.output and Path(output_dir).exists():
            composite_path = Path(output_dir).parent / "real_world_robots.png"
            create_composite(output_dir, str(composite_path), args.layout, args.labels)
    
    elif args.mode == "camera":
        output_dir = args.output or args.input
        capture_from_camera(output_dir, args.num_frames)
        
        # Auto-create composite
        if Path(output_dir).exists():
            composite_path = Path(output_dir).parent / "real_world_robots.png"
            create_composite(output_dir, str(composite_path), args.layout, args.labels)
    
    elif args.mode == "composite":
        if not args.output:
            parser.error("--output is required for composite mode (specify output file path)")
        create_composite(args.input, args.output, args.layout, args.labels)


if __name__ == "__main__":
    main()

